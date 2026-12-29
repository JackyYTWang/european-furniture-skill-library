#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weekly GitHub skill change scanner.

Reads sources.json and state.json, queries the GitHub REST API for each tracked
repository, and reports ONLY what changed since the last snapshot:
  - new / modified / removed SKILL.md files
  - repository-level changes (stars, pushed_at, archived, license)

Usage:
  python scripts/scan_github_skills.py                 # dry-run: print + write report, keep state
  python scripts/scan_github_skills.py --update-state  # also overwrite state.json
  python scripts/scan_github_skills.py --json          # print machine-readable changes JSON

Optional env:
  GITHUB_TOKEN   raises the rate limit from 60 to 5000 requests/hour
"""

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "european-furniture-skill-library/1.0",
    "X-GitHub-Api-Version": "2022-11-28",
}
if os.environ.get("GITHUB_TOKEN"):
    HEADERS["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]


def get_json(url, retries=3):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "ignore")[:300]
            except Exception:
                pass
            last_err = f"HTTP {e.code} for {url}: {body}"
            if e.code in (403, 429) and attempt < retries - 1:
                time.sleep(10 * (attempt + 1))
                continue
            raise RuntimeError(last_err)
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__} for {url}: {e}"
            if attempt < retries - 1:
                time.sleep(3)
                continue
            raise RuntimeError(last_err)
    raise RuntimeError(last_err or "unknown error")


def fetch_repo(entry):
    repo = entry["repo"]
    meta = get_json(f"{API}/repos/{repo}")
    branch = meta.get("default_branch") or "main"
    tree = get_json(f"{API}/repos/{repo}/git/trees/{branch}?recursive=1")
    skills = {}
    for node in tree.get("tree", []):
        p = node.get("path", "")
        if node.get("type") == "blob" and (p.endswith("/SKILL.md") or p == "SKILL.md"):
            skills[p] = node.get("sha", "")
    return {
        "repo": repo,
        "note": entry.get("note", ""),
        "default_branch": branch,
        "pushed_at": meta.get("pushed_at"),
        "stargazers_count": meta.get("stargazers_count"),
        "license": (meta.get("license") or {}).get("spdx_id"),
        "archived": meta.get("archived", False),
        "skills": skills,
        "skill_count": len(skills),
    }


def is_focus(path, keywords):
    low = path.lower()
    return any(k.lower() in low for k in keywords)


def scan(sources, state):
    keywords = sources.get("focus_keywords", [])
    old_repos = state.get("repos", {})
    new_state = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "repos": {},
    }
    changes = {
        "generated_at": new_state["generated_at"],
        "repos_changed": [],
        "repos_unchanged": [],
        "new_skills": [],
        "modified_skills": [],
        "removed_skills": [],
        "new_repos": [],
        "repo_meta_changes": [],
        "errors": [],
    }

    for entry in sources.get("repos", []):
        repo = entry["repo"]
        try:
            cur = fetch_repo(entry)
        except Exception as e:  # noqa: BLE001
            changes["errors"].append({"repo": repo, "error": str(e)})
            if repo in old_repos:
                new_state["repos"][repo] = old_repos[repo]
            continue

        new_state["repos"][repo] = cur
        prev = old_repos.get(repo)

        if prev is None:
            changes["new_repos"].append({"repo": repo, "skills": cur["skill_count"], "note": cur["note"]})
            changes["repos_changed"].append(repo)
            continue

        prev_skills = prev.get("skills", {})
        cur_skills = cur["skills"]
        added = sorted(set(cur_skills) - set(prev_skills))
        removed = sorted(set(prev_skills) - set(cur_skills))
        modified = sorted(p for p in set(cur_skills) & set(prev_skills) if cur_skills[p] != prev_skills[p])

        for p in added:
            changes["new_skills"].append({
                "repo": repo, "path": p, "focus": is_focus(p, keywords),
                "url": f"https://github.com/{repo}/blob/{cur['default_branch']}/{p}",
            })
        for p in modified:
            changes["modified_skills"].append({
                "repo": repo, "path": p, "focus": is_focus(p, keywords),
                "url": f"https://github.com/{repo}/blob/{cur['default_branch']}/{p}",
            })
        for p in removed:
            changes["removed_skills"].append({"repo": repo, "path": p})

        meta_changed = False
        for key in ("pushed_at", "stargazers_count", "license", "archived"):
            if prev.get(key) != cur.get(key):
                meta_changed = True
        if meta_changed:
            changes["repo_meta_changes"].append({
                "repo": repo,
                "pushed_at": [prev.get("pushed_at"), cur.get("pushed_at")],
                "stars": [prev.get("stargazers_count"), cur.get("stargazers_count")],
                "license": [prev.get("license"), cur.get("license")],
                "archived": [prev.get("archived"), cur.get("archived")],
                "skill_count": [prev.get("skill_count"), cur.get("skill_count")],
            })

        if added or removed or modified or meta_changed:
            changes["repos_changed"].append(repo)
        else:
            changes["repos_unchanged"].append(repo)

    return new_state, changes


def render_markdown(changes, today):
    lines = []
    lines.append(f"# 技能库周报 · {today}")
    lines.append("")
    lines.append("> 数据源：GitHub REST API；对比上次快照，只列变化。")
    lines.append("")

    if changes["errors"]:
        lines.append("## 扫描异常")
        for e in changes["errors"]:
            lines.append(f"- `{e['repo']}`：{e['error']}")
        lines.append("")

    total = (len(changes["new_skills"]) + len(changes["modified_skills"]) +
             len(changes["removed_skills"]) + len(changes["new_repos"]) +
             len(changes["repo_meta_changes"]))
    if total == 0:
        lines.append("## 本周无变化")
        lines.append("")
        lines.append(f"已检查 {len(changes['repos_unchanged'])} 个跟踪仓库，均无新增或更新的 SKILL.md。")
        return "\n".join(lines) + "\n"

    lines.append("## 摘要")
    lines.append("")
    lines.append(f"- 新增仓库：{len(changes['new_repos'])}")
    lines.append(f"- 新增技能：{len(changes['new_skills'])}")
    lines.append(f"- 更新技能：{len(changes['modified_skills'])}")
    lines.append(f"- 删除技能：{len(changes['removed_skills'])}")
    lines.append(f"- 仓库级变化：{len(changes['repo_meta_changes'])}")
    lines.append("")

    if changes["new_repos"]:
        lines.append("## 新增跟踪仓库")
        for r in changes["new_repos"]:
            lines.append(f"- `{r['repo']}`（{r['skills']} 个 SKILL.md）— {r['note']}")
        lines.append("")

    if changes["new_skills"]:
        lines.append("## 新增技能")
        focus = [s for s in changes["new_skills"] if s["focus"]]
        other = [s for s in changes["new_skills"] if not s["focus"]]
        if focus:
            lines.append("### 与业务相关（命中关键词）")
            for s in focus:
                lines.append(f"- `{s['path']}` — [{s['repo']}]({s['url']})")
            lines.append("")
        if other:
            lines.append("### 其他新增")
            for s in other:
                lines.append(f"- `{s['path']}` — {s['repo']}")
            lines.append("")

    if changes["modified_skills"]:
        lines.append("## 更新技能")
        focus = [s for s in changes["modified_skills"] if s["focus"]]
        other = [s for s in changes["modified_skills"] if not s["focus"]]
        for s in focus:
            lines.append(f"- 【相关】`{s['path']}` — [{s['repo']}]({s['url']})")
        for s in other[:50]:
            lines.append(f"- `{s['path']}` — {s['repo']}")
        if len(other) > 50:
            lines.append(f"- ……另有 {len(other) - 50} 个其他更新，见 changes.json")
        lines.append("")

    if changes["removed_skills"]:
        lines.append("## 删除技能")
        for s in changes["removed_skills"]:
            lines.append(f"- `{s['path']}` — {s['repo']}")
        lines.append("")

    if changes["repo_meta_changes"]:
        lines.append("## 仓库级变化")
        lines.append("")
        lines.append("| 仓库 | stars | pushed_at | 技能数 | license |")
        lines.append("| --- | --- | --- | --- | --- |")
        for m in changes["repo_meta_changes"]:
            lines.append(f"| {m['repo']} | {m['stars'][0]}→{m['stars'][1]} | {m['pushed_at'][0]}→{m['pushed_at'][1]} | "
                         f"{m['skill_count'][0]}→{m['skill_count'][1]} | {m['license'][0]}→{m['license'][1]} |")
        lines.append("")

    return "\n".join(lines) + "\n"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default=os.path.join(root, "sources.json"))
    ap.add_argument("--state", default=os.path.join(root, "state.json"))
    ap.add_argument("--report-dir", default=os.path.join(root, "reports"))
    ap.add_argument("--update-state", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    with open(args.sources, "r", encoding="utf-8") as f:
        sources = json.load(f)
    state = {"repos": {}}
    if os.path.exists(args.state):
        with open(args.state, "r", encoding="utf-8") as f:
            state = json.load(f)

    new_state, changes = scan(sources, state)

    if args.json:
        print(json.dumps(changes, ensure_ascii=False, indent=2))
    else:
        today = dt.date.today().isoformat()
        md = render_markdown(changes, today)
        os.makedirs(args.report_dir, exist_ok=True)
        report_path = os.path.join(args.report_dir, f"{today}.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(md)
        with open(os.path.join(root, "changes.json"), "w", encoding="utf-8") as f:
            json.dump(changes, f, ensure_ascii=False, indent=2)
        print(md)
        print(f"[report] {report_path}")

    if args.update_state and not changes["errors"]:
        with open(args.state, "w", encoding="utf-8") as f:
            json.dump(new_state, f, ensure_ascii=False, indent=2)
        print("[state] updated")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"[error] {exc}", file=sys.stderr)
        sys.exit(1)