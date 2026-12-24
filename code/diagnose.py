# -*- coding: utf-8 -*-
"""
核心程序：错题 -> 关键词匹配 -> 错误次数统计 -> 薄弱知识树
只用 Python 标准库，PyCharm 里直接运行即可。

用法：
  python code/diagnose.py                      # 用示例数据跑一遍，打印薄弱知识树
  python code/diagnose.py --threshold 2       # 把薄弱阈值改成 2 次
  python code/diagnose.py --only-weak         # 只显示薄弱分支
  python code/diagnose.py --emit-js           # 同步生成网站用的 tree-data.js
  python code/diagnose.py --csv 我的错题.csv  # 换成自己的错题记录

CSV 格式：id,date,text,gold（gold 为人工标注的知识点 id，可留空）
"""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREE_PATH = ROOT / "docs" / "data" / "knowledge_tree.json"
CSV_PATH = ROOT / "docs" / "data" / "wrong_questions.csv"
JS_PATH = ROOT / "docs" / "javascripts" / "tree-data.js"
OUT_PATH = ROOT / "docs" / "data" / "weak_tree.json"


def load_tree(path=TREE_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_questions(path=CSV_PATH):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def all_keywords(tree):
    """展平为 [(关键词, 知识点id, 知识点名称, 章节id)]，按树中顺序。"""
    out = []
    for ch in tree["chapters"]:
        for p in ch["points"]:
            for kw in p["keywords"]:
                out.append((kw, p["id"], p["name"], ch["id"]))
    return out


def match_point(text, keywords):
    """
    最长关键词优先匹配：找出文本中出现的所有关键词，取最长的那个。
    长度相同时取知识树里靠前的节点（结果稳定、可复现）。
    没有命中返回 None。
    """
    best = None
    for kw, pid, pname, cid in keywords:
        if kw in text:
            if best is None or len(kw) > len(best[0]):
                best = (kw, pid, pname, cid)
    return None if best is None else {"keyword": best[0], "point": best[1],
                                      "point_name": best[2], "chapter": best[3]}


def count_errors(questions, keywords):
    counts, matched, unmatched = {}, [], []
    for q in questions:
        hit = match_point(q["text"], keywords)
        if hit is None:
            unmatched.append(q)
        else:
            counts[hit["point"]] = counts.get(hit["point"], 0) + 1
            matched.append({**q, **hit})
    return counts, matched, unmatched


def status_of(n, threshold):
    """红=薄弱（错误次数 >= 阈值），橙=需巩固（0 < 次数 < 阈值），绿=已掌握（0 次）。"""
    if n == 0:
        return "green"
    return "red" if n >= threshold else "orange"


def build_weak_tree(tree, counts, threshold=3, only_weak=False):
    result = {"subject": tree["subject"], "threshold": threshold,
              "total_errors": sum(counts.values()), "chapters": []}
    for ch in tree["chapters"]:
        pts, total = [], 0
        for p in ch["points"]:
            n = counts.get(p["id"], 0)
            total += n
            st = status_of(n, threshold)
            if only_weak and st == "green":
                continue
            pts.append({"id": p["id"], "name": p["name"],
                        "errors": n, "status": st, "keywords": p["keywords"]})
        if only_weak and total == 0:
            continue
        result["chapters"].append({"id": ch["id"], "name": ch["name"],
                                   "total": total, "points": pts})
    return result


def print_tree(weak):
    label = {"red": "[红-薄弱]", "orange": "[橙-需巩固]", "green": "[绿-已掌握]"}
    print(f"\n{weak['subject']}  薄弱知识树（阈值={weak['threshold']} 次，"
          f"总错题 {weak['total_errors']} 道）")
    for ch in weak["chapters"]:
        print(f"  {ch['name']}  （下属错误合计 {ch['total']} 次）")
        for p in ch["points"]:
            print(f"      {label[p['status']]} {p['name']}  错 {p['errors']} 次")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=int, default=3, help="薄弱阈值（默认 3 次）")
    ap.add_argument("--only-weak", action="store_true", help="只输出薄弱分支")
    ap.add_argument("--csv", default=str(CSV_PATH), help="错题 CSV 路径")
    ap.add_argument("--emit-js", action="store_true", help="同步生成网站用的 tree-data.js")
    args = ap.parse_args()

    tree = load_tree()
    questions = load_questions(args.csv)
    kws = all_keywords(tree)
    counts, matched, unmatched = count_errors(questions, kws)

    print(f"读入错题 {len(questions)} 道，自动识别 {len(matched)} 道，未识别 {len(unmatched)} 道")
    if questions and all(q.get("gold") for q in questions):
        right = sum(1 for m in matched if m["gold"] == m["point"])
        print(f"匹配正确率：{right}/{len(questions)} = {right / len(questions):.0%}")
    if unmatched:
        print("未识别的题（应把这些说法补进知识树的 keywords）：")
        for q in unmatched[:10]:
            print(f"   {q['id']}: {q['text']}")

    weak = build_weak_tree(tree, counts, args.threshold, args.only_weak)
    print_tree(weak)
    OUT_PATH.write_text(json.dumps(weak, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已写出 {OUT_PATH}")

    if args.emit_js:
        JS_PATH.parent.mkdir(parents=True, exist_ok=True)
        JS_PATH.write_text(
            "/* 由 code/diagnose.py --emit-js 自动生成，请勿手工编辑。\n"
            "   数据源：docs/data/knowledge_tree.json 与 docs/data/wrong_questions.csv */\n"
            "window.WKT_TREE = " + json.dumps(tree, ensure_ascii=False, indent=2) + ";\n"
            "window.WKT_SAMPLES = " + json.dumps(questions, ensure_ascii=False, indent=2) + ";\n",
            encoding="utf-8")
        print(f"已写出 {JS_PATH}")


if __name__ == "__main__":
    main()
