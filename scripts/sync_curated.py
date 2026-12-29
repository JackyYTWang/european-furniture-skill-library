#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download only the curated (MIT-licensed) skills from upstream repos into ./curated.

For each repo the script downloads one tarball (via the GitHub API), then extracts
only the directories listed in curated.json. Attribution is written to
curated/ATTRIBUTION.md.
"""
import io
import json
import os
import shutil
import sys
import tarfile
import time
import urllib.request

API = "https://api.github.com"
HEADERS = {"User-Agent": "european-furniture-skill-library/1.0", "Accept": "application/vnd.github+json"}
if os.environ.get("GITHUB_TOKEN"):
    HEADERS["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]


def download(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read()
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(4 * (attempt + 1))


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "curated.json"), "r", encoding="utf-8") as f:
        cfg = json.load(f)

    groups = {}
    for item in cfg["items"]:
        groups.setdefault((item["repo"], item.get("branch", "main")), []).append(item)

    out_root = os.path.join(root, "curated")
    os.makedirs(out_root, exist_ok=True)
    attribution = ["# 收录来源与许可", "",
                   "以下技能来自公开 GitHub 仓库，均为 MIT 许可；版权归原作者所有，仅做本地整理与索引。", ""]

    for (repo, branch), items in groups.items():
        short = repo.split("/")[-1]
        print(f"[repo] {repo} ({len(items)} curated)")
        meta = json.loads(download(f"{API}/repos/{repo}").decode("utf-8"))
        lic = (meta.get("license") or {}).get("spdx_id")
        commit = json.loads(download(f"{API}/repos/{repo}/commits/{branch}").decode("utf-8")).get("sha", "")[:12]
        url = f"{API}/repos/{repo}/tarball/{branch}"
        blob = download(url)
        tf = tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz")
        names = tf.getnames()
        prefix = names[0].split("/")[0] + "/"
        for item in items:
            src_prefix = prefix + item["dir"].strip("/") + "/"
            target = os.path.join(out_root, short, item["name"])
            if os.path.exists(target):
                shutil.rmtree(target)
            os.makedirs(target, exist_ok=True)
            got = 0
            for m in tf.getmembers():
                if m.isfile() and m.name.startswith(src_prefix):
                    rel = m.name[len(src_prefix):]
                    dest = os.path.join(target, rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with tf.extractfile(m) as src, open(dest, "wb") as dst:
                        dst.write(src.read())
                    got += 1
            print(f"  - {item['name']}: {got} files")
            attribution.append(f"- `{item['name']}` — 来自 [{repo}](https://github.com/{repo}/tree/{branch}/{item['dir']})，license: {lic}，commit: {commit}，用途：{item['topic']}")
        attribution.append("")

    with open(os.path.join(out_root, "ATTRIBUTION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(attribution) + "\n")
    print("[done] curated skills downloaded")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"[error] {exc}", file=sys.stderr)
        sys.exit(1)