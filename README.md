# 欧洲大件家具跨境 · 个人 Skill 库

面向欧洲大件家具跨境电商（Amazon EU 搜索场 × TikTok Shop 欧洲 内容场，Wayfair / Temu / ManoMano 为扩展渠道）的个人 Agent Skill 收集与跟踪库。

仓库地址：https://github.com/JackyYTWang/european-furniture-skill-library

## 这个库做什么

1. **精选收录**：把与业务直接相关的 MIT 许可技能下载到 `curated/`，可直接阅读、复制使用或让 AI 助手引用。
2. **上游跟踪**：`sources.json` 维护 15 个 GitHub 仓库；`state.json` 记录每个仓库最近一次快照（`pushed_at`、stars、全部 `SKILL.md` 路径及 sha）。
3. **每周扫变化**：每周一 09:00（Asia/Shanghai）自动运行扫描脚本，调用 GitHub REST API，只报告新增 / 更新 / 删除的技能与仓库级变化；无变化只报「本周无变化」。
4. **入库推送**：周报出现亮点技能后，确认许可 → 加入 `curated.json` → 运行 `sync_curated.py` 与 `build_catalog.py` → `git commit && git push`，GitHub 上的库随之更新。

## 目录结构

```
european-furniture-skill-library/
├─ README.md                    本文件
├─ catalog.md                   技能目录（精选 + 上游仓库）
├─ curated/                     18 个 MIT 精选技能（完整目录，含 references / scripts）
│  └─ ATTRIBUTION.md            来源、许可与 commit 记录
├─ curated.json                 精选清单（可编辑）
├─ sources.json                 跟踪仓库 + 业务关键词
├─ state.json                   最近一次扫描快照
├─ changes.json                 最近一次变化明细
├─ reports/
│  └─ YYYY-MM-DD.md             每周变化报告
└─ scripts/
   ├─ scan_github_skills.py     每周扫描（GitHub API，只输出变化）
   ├─ sync_curated.py           按 curated.json 重新下载精选技能
   └─ build_catalog.py          由快照 + 精选清单生成 catalog.md
```

## 常用命令

```powershell
# 手动跑一次扫描（会更新 state.json、写 reports/<日期>.md）
cd C:\Users\admin\Desktop\系统学习\european-furniture-skill-library
python scripts\scan_github_skills.py --update-state

# 只看变化 JSON
python scripts\scan_github_skills.py --json

# 重新拉取精选技能并重建目录
python scripts\sync_curated.py
python scripts\build_catalog.py
```

可选：设置环境变量 `GITHUB_TOKEN` 可把 GitHub API 限额从 60 次/小时提升到 5000 次/小时（当前 15 个仓库约 30 次请求，不设也够用）。

## 每周一定时扫描

- 时间：每周一 09:00（Asia/Shanghai），在本地电脑运行。
- 脚本：`scripts/scan_github_skills.py --update-state`
- 逻辑：读取 `state.json` 中上次快照 → 对每个仓库请求 `/repos/{repo}` 与 git tree → 对比 `SKILL.md` 路径与 blob sha → 输出 `reports/<日期>.md` 与 `changes.json`。
- 汇报：只报变化，未变化的仓库不复述。
- 新增跟踪仓库：编辑 `sources.json` 的 `repos` 数组即可（`repo` 为 `owner/name`）。

## 收录原则

- **只复制明确声明 MIT 许可的技能正文**（sealeap、nexscope、kostja94 等）。
- 未声明许可或 NOASSERTION 的仓库（JayGPTPro/amazon-pro-skills、qwqess121/ecommerce-ai-skills、zhuoxinsi/wayfair-newbie-guide、CoderAndyLee/amz-review-analysis-skill）仅在 `catalog.md` 做链接索引，不复制正文。
- 每个被复制技能在 `curated/ATTRIBUTION.md` 记录来源仓库、目录、license 与 commit。
- 技能只是工作方法提示，不替代合规顾问、税务代表、报关行、物流商与工厂的书面确认；涉及法规、费率、时效的结论需当期核实。

## 与工作内容的对应

`../欧洲大件家具跨境工作内容-v2.md` 的第 2 节（市场分析洞察）与第 3 节（产品推新）逐项标注了挂载技能；`catalog.md` 可查每个技能的本地路径与用途。