# -*- coding: utf-8 -*-
"""comfy_config —— 统一读配置，让脚本不再写死本机路径。

优先级（从高到低）：
  1. 环境变量 MOSS_SETTINGS 指向的 json 文件
  2. 脚本同目录的 settings.json
  3. 脚本上一级的 settings.json
  4. 内置默认值（本机原路径）

settings.json 长这样（键都可省略）：
{
  "comfy_host":   "http://127.0.0.1:8188",
  "comfy_input":  "C:/ComfyUI/input",
  "comfy_output": "C:/ComfyUI/output",
  "output_subdir":"custom",
  "font_dir":     "../fonts"
}

路径里的正斜杠反斜杠都行；相对路径按 settings.json 所在目录解析。
"""
import json
import os
import pathlib

_DEFAULTS = {
    "comfy_host": "http://127.0.0.1:8188",
    "comfy_input": r"C:\ComfyUI\input",
    "comfy_output": r"C:\ComfyUI\output",
    "output_subdir": "custom",
    "font_dir": "_fonts",
}

_CACHE = {}


def _find_settings(start: pathlib.Path):
    """从 start 往上找 settings.json，最多走到盘符根。"""
    p = start
    for _ in range(6):
        f = p / "settings.json"
        if f.exists():
            return f
        if p.parent == p:
            break
        p = p.parent
    return None


def load(script_dir=None):
    """返回合并后的配置 dict（已把相对路径解析成绝对路径）。"""
    if _CACHE:
        return _CACHE

    base = pathlib.Path(script_dir or __file__).resolve().parent
    cfg = dict(_DEFAULTS)
    cfg_dir = base

    env = os.environ.get("MOSS_SETTINGS")
    cand = pathlib.Path(env) if env else _find_settings(base)
    if cand and cand.exists():
        try:
            cfg.update({k: v for k, v in json.loads(cand.read_text(encoding="utf-8-sig")).items() if v not in (None, "")})
            cfg_dir = cand.parent
        except Exception as e:
            print("注意：settings.json 解析失败（%s），用默认值" % e)

    for k in ("comfy_input", "comfy_output", "font_dir"):
        v = pathlib.Path(str(cfg[k]))
        cfg[k] = v if v.is_absolute() else (cfg_dir / v)

    _CACHE.update(cfg)
    return _CACHE


def get(key, default=None):
    return load().get(key, default)


def out_dir(script_dir=None):
    """ComfyUI 的 output/<subdir>，脚本直接把图写这里。"""
    c = load(script_dir)
    return pathlib.Path(c["comfy_output"]) / c["output_subdir"]


def out_root(script_dir=None):
    """ComfyUI 的 output 根目录（读 history 里的 subfolder 时要用）。"""
    return pathlib.Path(load(script_dir)["comfy_output"])


if __name__ == "__main__":
    import sys
    c = load()
    for k, v in c.items():
        print("%-14s %s" % (k, v))
    print("output 子目录 ->", out_dir())
