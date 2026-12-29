#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate catalog.md from curated.json + downloaded skills + state.json."""
import json
import os
import re

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(root, "curated.json"), encoding="utf-8"))
state = json.load(open(os.path.join(root, "state.json"), encoding="utf-8"))
src = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))

lines = ["# 技能目录", ""]
lines.append("## 一、精选收录（MIT，正文已下载到 `curated/`）")
lines.append("")
lines.append("| 工作主题 | 技能 | 本地路径 | 说明 |")
lines.append("| --- | --- | --- | --- |")
for it in cfg["items"]:
    short = it["repo"].split("/")[-1]
    sk = os.path.join(root, "curated", short, it["name"], "SKILL.md")
    desc = ""
    if os.path.exists(sk):
        txt = open(sk, encoding="utf-8").read()[:1200]
        m = re.search(r'^description:\s*"?(.*?)"?\s*$', txt, re.M)
        if m:
            desc = m.group(1).strip().strip('"')
    desc = desc.replace("|", "／")
    if len(desc) > 90:
        desc = desc[:88] + "…"
    rel = f"curated/{short}/{it['name']}/"
    lines.append(f"| {it['topic']} | `{it['name']}` | `{rel}` | {desc} |")
lines.append("")
lines.append("## 二、跟踪的上游仓库（不复制正文的仅做索引）")
lines.append("")
lines.append("| 仓库 | 技能数 | stars | 许可 | 说明 |")
lines.append("| --- | --- | --- | --- | --- |")
for r, d in state["repos"].items():
    lines.append(f"| [{r}](https://github.com/{r}) | {d.get('skill_count')} | {d.get('stargazers_count')} | {d.get('license')} | {d.get('note','')} |")
lines.append("")
lines.append("> 未声明许可或 NOASSERTION 的仓库只保留链接索引，不复制 SKILL.md 正文。")
lines.append("")
open(os.path.join(root, "catalog.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("catalog.md written")