# -*- coding: utf-8 -*-
"""
生成示例数据（可重复运行，结果固定）：
  docs/data/knowledge_tree.json   —— 两层知识树（章节 -> 知识点），每个知识点 3~4 个关键词
  docs/data/wrong_questions.csv   —— 40 道示例错题，含人工标注的金标准知识点 id

用法： python code/make_data.py
说明： 正式参赛时把这两份文件换成孩子自己整理的真实知识树与真实错题记录即可，
       Python 脚本和网站代码都不需要改。
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
DATA.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 知识树
# 结构：chapters -> points，每个 point 的 keywords 为 3~4 个「同义说法/关键词」
TREE = {
    "subject": "初一数学（上册）",
    "note": "两层知识树示例：章节 → 知识点。keywords 可随时补充，这就是本项目的核心改进动作。",
    "chapters": [
        {
            "id": "ch1", "name": "第一章 有理数", "points": [
                {"id": "k101", "name": "正数与负数", "keywords": ["正数", "负数", "相反意义的量", "零下"]},
                {"id": "k102", "name": "数轴", "keywords": ["数轴", "原点", "正方向", "单位长度"]},
                {"id": "k103", "name": "相反数", "keywords": ["相反数", "互为相反数", "数轴上对称", "符号相反"]},
                {"id": "k104", "name": "绝对值", "keywords": ["绝对值", "|a|", "到原点的距离", "非负性"]},
                {"id": "k105", "name": "有理数大小比较", "keywords": ["比较大小", "大小比较", "数轴上比较", "有理数排序"]},
                {"id": "k106", "name": "有理数加减法", "keywords": ["有理数加法", "有理数减法", "加减混合运算", "加法法则"]},
                {"id": "k107", "name": "有理数乘除法", "keywords": ["有理数乘法", "有理数除法", "倒数", "乘除混合"]},
                {"id": "k108", "name": "乘方与科学记数法", "keywords": ["乘方", "科学记数法", "幂", "底数与指数"]},
                {"id": "k109", "name": "近似数", "keywords": ["近似数", "有效数字", "精确到", "四舍五入"]},
            ],
        },
        {
            "id": "ch2", "name": "第二章 整式的加减", "points": [
                {"id": "k201", "name": "单项式", "keywords": ["单项式", "系数", "单项式的次数", "字母因数"]},
                {"id": "k202", "name": "多项式", "keywords": ["多项式", "常数项", "多项式的项", "多项式的次数"]},
                {"id": "k203", "name": "同类项", "keywords": ["同类项", "所含字母相同", "相同字母的指数", "同类项判断"]},
                {"id": "k204", "name": "合并同类项", "keywords": ["合并同类项", "系数相加", "字母部分不变", "合并"]},
                {"id": "k205", "name": "去括号", "keywords": ["去括号", "括号前是负号", "添括号", "括号法则"]},
                {"id": "k206", "name": "整式加减", "keywords": ["整式加减", "化简求值", "先化简再代入", "去括号合并"]},
            ],
        },
        {
            "id": "ch3", "name": "第三章 一元一次方程", "points": [
                {"id": "k301", "name": "方程与一元一次方程", "keywords": ["一元一次方程", "方程的解", "未知数", "只含一个未知数"]},
                {"id": "k302", "name": "等式的性质", "keywords": ["等式的性质", "等式两边", "同时加上", "等式变形"]},
                {"id": "k303", "name": "移项与合并", "keywords": ["移项", "移项变号", "合并同类项解方程", "ax=b"]},
                {"id": "k304", "name": "去括号与去分母", "keywords": ["去分母", "去括号解方程", "最小公倍数", "分母含未知数"]},
                {"id": "k305", "name": "实际问题与一元一次方程", "keywords": ["列方程解应用题", "行程问题", "工程问题", "利润与折扣"]},
            ],
        },
        {
            "id": "ch4", "name": "第四章 几何图形初步", "points": [
                {"id": "k401", "name": "立体图形与平面图形", "keywords": ["立体图形", "平面图形", "棱柱", "三视图"]},
                {"id": "k402", "name": "展开图", "keywords": ["展开图", "表面展开", "折叠", "正方体展开"]},
                {"id": "k403", "name": "直线射线线段", "keywords": ["直线", "射线", "线段", "两点确定一条直线"]},
                {"id": "k404", "name": "角的度量", "keywords": ["角的度量", "度分秒", "量角器", "角度换算"]},
                {"id": "k405", "name": "角的比较与运算", "keywords": ["角平分线", "角的和差", "角的比较", "角的运算"]},
                {"id": "k406", "name": "余角与补角", "keywords": ["余角", "补角", "互余", "互补"]},
                {"id": "k407", "name": "方位角", "keywords": ["方位角", "方向角", "北偏东", "南偏西"]},
            ],
        },
    ],
}

# ------------------------------------------------------- 40 道示例错题的「真实」分布
# (知识点 id, 出错次数)：刻意做出红色/橙色/绿色都有，便于演示薄弱知识树
PLAN = [
    ("k104", 4), ("k205", 4), ("k304", 3), ("k305", 3), ("k106", 3),
    ("k404", 2), ("k203", 2), ("k108", 2), ("k401", 2), ("k303", 2),
    ("k102", 2), ("k406", 2),
    ("k101", 1), ("k103", 1), ("k105", 1), ("k107", 1), ("k109", 1),
    ("k201", 1), ("k202", 1), ("k204", 1), ("k206", 1),
]
REASONS = ["概念记混", "符号看错", "步骤漏写", "计算粗心", "题意理解错", "公式用反"]

POINTS = {p["id"]: p for c in TREE["chapters"] for p in c["points"]}
ORDER = list(POINTS)

rows = []
qid = 0
for pid, n in PLAN:
    p = POINTS[pid]
    for k in range(n):
        qid += 1
        # 关键词轮换：部分题目只出现第 3/4 个同义说法，
        # 用于模拟「第一版关键词表漏收录」的真实情况
        idx = (qid + ORDER.index(pid)) % len(p["keywords"])
        kw = p["keywords"][idx]
        day = 2 + ((qid * 7) % 28)
        rows.append({
            "id": f"Q{qid:03d}",
            "date": f"2026-11-{day:02d}",
            "text": f"第{qid}题做错了：关于「{kw}」的题目，错因是{REASONS[qid % len(REASONS)]}。",
            "gold": pid,
        })

(DATA / "knowledge_tree.json").write_text(
    json.dumps(TREE, ensure_ascii=False, indent=2), encoding="utf-8")
with (DATA / "wrong_questions.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "date", "text", "gold"])
    w.writeheader()
    w.writerows(rows)

print(f"知识树：{len(TREE['chapters'])} 个章节，{len(POINTS)} 个知识点")
print(f"示例错题：{len(rows)} 道")
print(f"输出：{DATA / 'knowledge_tree.json'}")
print(f"输出：{DATA / 'wrong_questions.csv'}")
