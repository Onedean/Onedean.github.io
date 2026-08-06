# -*- coding: utf-8 -*-
"""统一重建所有页面的左侧三级目录（完全仿照 RL for LLM 参考站结构）。"""
import re, pathlib

ROOT = pathlib.Path("/Users/wei/WorkBuddy/2026-08-04-13-58-40/scaling-law-intro")

# (章号, 文件, 短标题, [(节号, anchor, 节标题)])
PARTS = [
    ("1 · 基础篇", [
        ("1.1", "ch1-basics.html", "什么是 Scaling Law", [
            ("1.1.1", "def", "一句话定义"),
            ("1.1.2", "three", "三个基本量：N、D、C"),
            ("1.1.3", "history", "历史脉络"),
            ("1.1.4", "why", "为什么 Scaling Law 值钱"),
            ("1.1.5", "form", "幂律的三种常见形式"),
        ]),
        ("1.2", "ch2-classics.html", "两大经典：Kaplan 与 Chinchilla", [
            ("1.2.1", "kaplan", "Kaplan 2020：确立范式"),
            ("1.2.2", "chinchilla", "Chinchilla 2022：推翻结论"),
            ("1.2.3", "after", "行业配方被改写"),
            ("1.2.4", "limits", "适用边界"),
        ]),
        ("1.3", "ch3-hands-on.html", "实战：亲手拟合一条 Scaling Law", [
            ("1.3.1", "data", "生成模拟实验数据"),
            ("1.3.2", "fit", "log 空间 + Huber 拟合"),
            ("1.3.3", "result", "拟合结果"),
            ("1.3.4", "isoflop", "IsoFLOP 模拟"),
            ("1.3.5", "pitfalls", "工程上的坑"),
        ]),
    ]),
    ("2 · 前沿篇", [
        ("2.1", "ch4-frontier.html", "现在：三条新战线总览", [
            ("2.1.1", "datawall", "数据墙与数据受限"),
            ("2.1.2", "inference", "推理时计算"),
            ("2.1.3", "rl", "RL 训练的 Scaling"),
            ("2.1.4", "mup", "μP 与超参迁移"),
            ("2.1.5", "map", "一图总览"),
        ]),
        ("2.2", "ch6-data.html", "深读 · 数据专题", [
            ("2.2.1", "wall", "数据墙时间表"),
            ("2.2.2", "repeat", "重复数据的折算公式"),
            ("2.2.3", "quality", "数据质量：去重与过滤"),
            ("2.2.4", "mixture", "数据配比：DoReMi 与 DataComp"),
            ("2.2.5", "synthetic", "合成数据与 model collapse"),
        ]),
        ("2.3", "ch7-inference.html", "深读 · 推理时计算", [
            ("2.3.1", "three-types", "三类 test-time compute"),
            ("2.3.2", "sampling", "采样 scaling：pass@k"),
            ("2.3.3", "snell", "按难度分配推理预算"),
            ("2.3.4", "verifier", "verifier 依赖"),
            ("2.3.5", "practice", "实践选型"),
        ]),
        ("2.4", "ch8-hyper.html", "深读 · 超参与架构专题", [
            ("2.4.1", "mup", "μP：学习率跨规模迁移"),
            ("2.4.2", "batch", "Batch size 与梯度噪声"),
            ("2.4.3", "lr", "学习率 schedule 的 scaling"),
            ("2.4.4", "moe", "MoE：C≈6ND 失效之后"),
            ("2.4.5", "precision", "低精度与 vocab scaling"),
        ]),
    ]),
    ("3 · 展望篇", [
        ("3.1", "ch5-future.html", "未来：争论、边界与总结", [
            ("3.1.1", "wall", "争论一：预训练撞墙了吗"),
            ("3.1.2", "emergence", "争论二：loss ≠ 能力"),
            ("3.1.3", "future", "值得关注的方向"),
            ("3.1.4", "summary", "总结：带走的四件事"),
        ]),
    ]),
]

def build_sidebar(current_file):
    out = ['<nav class="toc-sidebar">',
           '<h2>Scaling for LLM 系列</h2>',
           '<a class="nav-home" href="index.html">⌂ 系列总目录</a>']
    for part_title, chapters in PARTS:
        part_open = any(f == current_file for _, f, _, _ in chapters)
        out.append(f'<details class="l1"{" open" if part_open else ""}>')
        out.append(f'<summary>{part_title}</summary>')
        out.append('<div class="l1-body">')
        for num, fname, title, sections in chapters:
            cur = (fname == current_file)
            out.append(f'<div class="l2{" current" if cur else ""}"><a href="{fname}"><span class="num">{num}</span>{title}</a></div>')
            if cur:  # 只有当前章展开第三级
                out.append('<div class="l3">')
                for snum, anchor, stitle in sections:
                    out.append(f'<a href="#{anchor}"><span class="num">{snum}</span>{stitle}</a>')
                out.append('</div>')
        out.append('</div></details>')
    out.append('</nav>')
    return "\n".join(out)

pat = re.compile(r'<nav class="toc-sidebar">.*?</nav>', re.S)
for html in sorted(ROOT.glob("*.html")):
    text = html.read_text(encoding="utf-8")
    new = build_sidebar(html.name)
    text2, n = pat.subn(new, text)
    assert n == 1, f"{html.name}: found {n} sidebar blocks"
    html.write_text(text2, encoding="utf-8")
    print(f"updated {html.name}")
