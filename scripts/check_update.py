# -*- coding: utf-8 -*-
"""check_update —— 比对本地版本与 GitHub 最新 Release，告诉用户有没有新版。

用法：
    python check_update.py                 # 用文件里的默认仓库
    python check_update.py owner/repo      # 临时指定别的仓库
    python check_update.py --quiet         # 只在新版时输出（适合放进启动脚本）

设计取舍：
- 只用标准库（不引 requests，少一个依赖）
- 没网 / 仓库没发 Release 时不报错，只提示「检查失败」，不打断使用
- 仓库还是私有时，匿名 API 一律返回 404 —— 这不是脚本坏了，转公开后自然正常
- 不自动下载、不自动覆盖：只给「怎么更新」，由用户决定
"""
import json
import pathlib
import sys
import urllib.error
import urllib.request

# 换成你自己的仓库
DEFAULT_REPO = "bayunbayunming/moss-comic-pipeline"

HERE = pathlib.Path(__file__).resolve().parent
VERSION_FILE = HERE.parent / "VERSION"


def local_version():
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return "unknown"


def latest_release(repo):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers={"User-Agent": "moss-comic-pipeline-updater", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quiet = "--quiet" in sys.argv
    repo = args[0] if args else DEFAULT_REPO
    local = local_version()

    if quiet is False:
        print(f"本地版本：{local}")
        print(f"检查仓库：{repo}")

    try:
        data = latest_release(repo)
    except urllib.error.HTTPError as e:
        if not quiet:
            if e.code == 404:
                print("检查失败（404）：仓库还是私有的，或还没发 Release。")
                print("私有仓库匿名 API 读不到，转公开后这个脚本才有效。")
            else:
                print(f"检查失败：HTTP {e.code}")
        return 0
    except Exception as e:
        if not quiet:
            print(f"检查失败（可能没网）：{e}")
        return 0

    remote = str(data.get("tag_name", "")).lstrip("v")
    url = data.get("html_url", "")
    if not remote:
        if not quiet:
            print("这个仓库还没有 Release。")
        return 0

    if remote == local:
        if not quiet:
            print("已是最新。")
        return 0

    print(f"有新版本：{local} → {remote}")
    print(f"说明：{url}")
    print("更新方式（settings.json 不会被覆盖）：")
    print("  git pull                # 用 git 装的")
    print("  或下载 Release 里的 zip，覆盖除 scripts/settings.json 以外的文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
