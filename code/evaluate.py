# -*- coding: utf-8 -*-
"""
两个小实验（都不难，但能构成完整的研究闭环）：
  实验A：第一版关键词表 vs 补充后的关键词表，比较匹配正确率
  实验B：薄弱阈值取 2 / 3 / 4 次时，红/橙/绿节点数量如何变化

用法： python code/evaluate.py
"""
import json
from pathlib import Path
from diagnose import (load_tree, load_questions, all_keywords,
                      count_errors, build_weak_tree, status_of)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "evaluation.json"


def v1_keywords(tree):
    """第一版关键词表：每个知识点只收录最先想到的 2 个说法。"""
    out = []
    for ch in tree["chapters"]:
        for p in ch["points"]:
            for kw in p["keywords"][:2]:
                out.append((kw, p["id"], p["name"], ch["id"]))
    return out


def rate(matched, questions):
    right = sum(1 for m in matched if m["gold"] == m["point"])
    return right, right / len(questions)


def main():
    tree = load_tree()
    qs = load_questions()
    kws_v2 = all_keywords(tree)
    kws_v1 = v1_keywords(tree)

    print("实验A：关键词表补充前后的匹配正确率")
    print("-" * 56)
    v1 = {}
    for name, kws in [("第一版（每点 2 个关键词）", kws_v1),
                      ("补充后（每点 3~4 个关键词）", kws_v2)]:
        counts, matched, unmatched = count_errors(qs, kws)
        right, acc = rate(matched, qs)
        v1[name] = {"total": len(qs), "matched": len(matched),
                    "unmatched": len(unmatched), "right": right, "accuracy": acc}
        print(f"{name}：识别 {len(matched)}/{len(qs)}，未识别 {len(unmatched)}，"
              f"匹配正确 {right}，正确率 {acc:.0%}")
    print("结论：把没识别出来的说法补进 keywords，就能提高正确率——改进动作可复现、可解释。\n")

    print("实验B：薄弱阈值对结果的影响（基于补充后关键词表）")
    print("-" * 56)
    counts, _, _ = count_errors(qs, kws_v2)
    thresholds = {}
    for t in (2, 3, 4):
        weak = build_weak_tree(tree, counts, t)
        n = {"red": 0, "orange": 0, "green": 0}
        for ch in weak["chapters"]:
            for p in ch["points"]:
                n[p["status"]] += 1
        thresholds[str(t)] = n
        print(f"阈值 {t} 次：薄弱(红) {n['red']} 个，需巩固(橙) {n['orange']} 个，"
              f"已掌握(绿) {n['green']} 个")
    print("结论：阈值越松，标红越多。结合自己每天能复习的时间选一个合适的即可。")

    OUT.write_text(json.dumps(
        {"experiment_a": v1, "experiment_b": thresholds},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已写出 {OUT}")


if __name__ == "__main__":
    main()
