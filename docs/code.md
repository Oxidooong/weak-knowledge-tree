# 核心代码

全部代码在 `code/` 下，**只用 Python 标准库**，PyCharm 打开项目后直接运行即可。

| 文件 | 作用 |
|---|---|
| `make_data.py` | 生成示例知识树 `knowledge_tree.json` 与 40 道示例错题 `wrong_questions.csv` |
| `diagnose.py` | 核心：关键词匹配 → 错误计数 → 生成薄弱知识树；`--emit-js` 同步网站数据 |
| `evaluate.py` | 两个对比实验：关键词表补充前后正确率、阈值 2/3/4 的影响 |

## 运行方式

```bash
# 1) 生成示例数据（正式参赛时换成自己的真实数据即可）
python code/make_data.py

# 2) 跑核心程序，并把数据同步给网站
python code/diagnose.py --emit-js

# 3) 跑两个对比实验，结果写入 docs/data/evaluation.json
python code/evaluate.py

# 4) 生成静态网站
python -m zensical build -f zensical.toml
```

常用参数：`python code/diagnose.py --threshold 2`（改阈值）、`--only-weak`（只看薄弱分支）、`--csv 我的错题.csv`（换数据）。

## 最关键的一段：最长关键词优先匹配

```python
def all_keywords(tree):
    """展平为 [(关键词, 知识点id, 知识点名称, 章节id)]"""
    out = []
    for ch in tree["chapters"]:
        for p in ch["points"]:
            for kw in p["keywords"]:
                out.append((kw, p["id"], p["name"], ch["id"]))
    return out


def match_point(text, keywords):
    """找出文本中出现的所有关键词，取最长的那个；没有命中返回 None。"""
    best = None
    for kw, pid, pname, cid in keywords:
        if kw in text:
            if best is None or len(kw) > len(best[0]):
                best = (kw, pid, pname, cid)
    return None if best is None else {"keyword": best[0], "point": best[1],
                                      "point_name": best[2], "chapter": best[3]}
```

## 第二关键的一段：着色与薄弱树

```python
def status_of(n, threshold):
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
```

## 网站代码

- `zensical.toml`：站点配置（导航、中文主题、自定义 CSS/JS、Markdown 扩展）；
- `docs/*.md`：6 个内容页；
- `docs/stylesheets/extra.css`：树形结构与红橙绿标签样式；
- `docs/javascripts/tree-data.js`：**由 `diagnose.py --emit-js` 自动生成**，请勿手工编辑；
- `docs/javascripts/demo.js`：在线体验的匹配、统计与渲染逻辑，零第三方库。

!!! tip "想用上 C++ 信息学奥赛的知识？"
    可选加分项：用 C++ 的 `string::find` + `map` 写一个功能相同的小版本，比较两种语言的写法与运行速度。**不写也完全不影响参赛**，Python 版已经足够完整。
