#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Launchpad 星港发射台 · StarPort 本地服务统一入口（零 pip 依赖，仅 Python 标准库，要求 Python 3.8+）
一个 dashboard 首页统一收纳全部技能页面与用户自托管 HTML：
  · 静态类（锦囊 / 产物目录）→ 直接挂载；PUT 写回 data/*.json（写前自动备份）
  · 带后端类（船坞 / 谋定）→ dashboard 一键子进程拉起各自 serve.py
  · 收藏架 ~/forge-pages → 把任意 HTML 丢进去，dashboard 自动列出
用法：python3 launchpad.py [PORT] [HOST] [--open] [--init-local]
  PORT 默认 8765，占用顺延；HOST 默认 127.0.0.1 仅本机，局域网共享传 0.0.0.0
  鉴权：环境变量 DOCK_TOKEN=<令牌>（dashboard 内输入登录，与船坞/谋定共用同一令牌）
  --open         起服务后自动打开浏览器
  --init-local   探测技能部署目录并生成 launchpad.local.json（安装器调用）"""
from __future__ import annotations  # 类型注解惰性求值，兼容 Python 3.8+（macOS 自带 python3 3.9 也能跑）
import base64
import io
import json
import os
import re
import hashlib
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
import zipfile
from email.utils import formatdate
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

MIME = {
    ".html": "text/html; charset=utf-8", ".js": "application/javascript",
    ".css": "text/css", ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
    ".gif": "image/gif", ".ico": "image/x-icon", ".woff": "font/woff",
    ".woff2": "font/woff2", ".ttf": "font/ttf", ".md": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8", ".mp4": "video/mp4", ".webm": "video/webm",
}

HERE = Path(__file__).resolve().parent          # 服务代码所在目录（技能包 scripts/ 或落盘部署目录）
# 技能包目录（页面/资源模板源）：LP_SKILL_DIR 环境变量（启动器传入）→ 技能包内直接运行时 = HERE 上级
_ev = os.environ.get("LP_SKILL_DIR", "").strip()
SKILL_DIR = Path(os.path.expanduser(_ev)).resolve() if _ev else HERE.parent
# 部署目录（本地配置/备份的家）：LP_DEPLOY_DIR 环境变量 → 落盘判定（HERE 非技能包 scripts/）→ 技能包目录
# 锦囊式落盘：安装器把本文件复制到 SERVER_DIR（user-config.md，默认 ~/starport/），配置与备份随部署目录；
# 技能包只是默认模板——你改过的服务代码升级不覆盖（模板升级且未改动时自动同步），服务代码归用户所有
_ev2 = os.environ.get("LP_DEPLOY_DIR", "").strip()
DEPLOY_DIR = Path(os.path.expanduser(_ev2)).resolve() if _ev2 else (HERE if HERE.name != "scripts" else HERE.parent)
LOCAL_JSON = DEPLOY_DIR / "launchpad.local.json"  # 安装器生成 / 用户自维护（归用户所有）

def _dashboard() -> Path:
    # 发射台页面文件四级回退：环境变量 LAUNCHPAD_HTML（默认 ~/starport/launch.html 锦囊式落盘）
    # → 技能包 user-config.md 的 HTML_DIR（Windows 桌面启动器不传环境变量，服务自己读配置）
    # → 技能包 resources/launch.html。页面与 API 解耦：页面放哪个目录读都行，/api/* 始终由本服务
    # 提供（技能台/产物架/收藏架/自定义目录/委派启停等能力全在 API 层，与页面文件位置无关——
    # 多前端托管不受影响）。
    raw = os.environ.get("LAUNCHPAD_HTML", "").strip()
    if not raw:
        raw = _html_dir_from_skill_config()
    if raw:
        p = Path(_expand(raw))
        if p.is_file():
            _sync_template_page(p, quiet=True)   # @1.3.66 模板戳同步：官方未改自动升级，改过保留
            return p
        # 自愈落盘（锦囊式）：目标文件还不存在（首次使用/被删）→ 从技能包复制一份过去（目录自动创建）。
        # 复制成功后本服务改用落盘文件，之后页面归用户所有（升级技能包不再覆盖，用户/AI 随便改）。
        src = SKILL_DIR / "resources" / "launch.html"
        try:
            if src.is_file():
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, p)
                _write_template_stamp(p, _sha256_hex(src))
                print(f"[星港发射台] 页面已落盘（锦囊式）→ {p}", flush=True)
                return p
        except Exception:
            pass
    return SKILL_DIR / "resources" / "launch.html"


def _html_dir_from_skill_config() -> str:
    """读技能包 user-config.md 的 HTML_DIR（注释/引号剥离，~ 展开）；读不到返回空串。
    macOS 启动器已显式传 LAUNCHPAD_HTML；Windows 桌面启动器不传，由这里兜底读配置。"""
    cfg = SKILL_DIR / "user-config.md"
    try:
        for line in cfg.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line.startswith("HTML_DIR:"):
                v = line[9:].strip().strip('"').strip("'")
                return os.path.expanduser(v) if v else ""
    except Exception:
        pass
    return ""


def _sha256_hex(p: Path) -> str:
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()
    except Exception:
        return ""


def _page_ver(p: Path) -> int:
    """页面头部 sf-template 版本戳（launchpad@N → N；读不到/异常 → 0）"""
    try:
        head = p.read_text(encoding="utf-8", errors="ignore")[:4096]
        m = re.search(r'content=["\'"]launchpad@(\d+)["\'"]', head)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def _template_stamp_path(p: Path) -> Path:
    """页面模板戳文件（页面同目录，与 launchpad.py 的 .launchpad-template.sha256 并存）"""
    return p.parent / ".launch-template.sha256"


def _write_template_stamp(p: Path, h: str) -> None:
    try:
        _template_stamp_path(p).write_text(h, encoding="utf-8")
    except Exception:
        pass


def _skip_ver_path(p: Path) -> Path:
    """「不再提示」标记文件（页面同目录）：内容 = 用户跳过的模板版本号。
    按版本号记而不是「永不提醒」——模板出新版本时 latest 变化，检测自然恢复提示。"""
    return p.parent / ".launch-skip-ver"


def _read_skip_ver(p: Path) -> int:
    try:
        v = _skip_ver_path(p).read_text(encoding="utf-8").strip()
        return int(v) if v.isdigit() else 0
    except Exception:
        return 0


def _write_skip_ver(p: Path, v: int) -> None:
    try:
        _skip_ver_path(p).write_text(str(v), encoding="utf-8")
    except Exception:
        pass


def _clear_skip_ver(p: Path) -> None:
    try:
        _skip_ver_path(p).unlink(missing_ok=True)
    except Exception:
        pass


def _sync_template_page(p: Path, quiet: bool = False, force: bool = False) -> None:
    """页面模板戳同步（@1.3.66）：落盘页面与技能包模板比对，
    · force：直接备份旧页后升级（用户确认升级 / AI 收到「升级星港页面」时用）；
    · 戳与文件一致（官方未改）且模板更新 → 备份旧页后升级；
    · 戳与文件不一致（用户改过）→ 保留；
    · 历史部署无戳 → 版本戳判定（旧 < 新 → 视为官方旧版，备份后升级）。
    无论结果如何，戳最终更新为当前模板 hash（与安装器对 launchpad.py 的戳语义一致）。"""
    src = SKILL_DIR / "resources" / "launch.html"
    if not src.is_file():
        return
    new_hash = _sha256_hex(src)
    old_hash = _sha256_hex(p)
    if not new_hash or not old_hash:
        return
    if new_hash == old_hash:
        _write_template_stamp(p, new_hash)   # 已最新 → 补戳（幂等）
        return
    rec = ""
    try:
        rec = _template_stamp_path(p).read_text(encoding="utf-8").strip()
    except Exception:
        pass
    reason = ""
    if force:
        reason = "按确认升级"
    elif rec and old_hash == rec:
        reason = "同步新模板"
    elif not rec:
        ov, nv = _page_ver(p), _page_ver(src)
        if 0 < ov < nv:
            reason = f"自动升级（@{ov} → @{nv}）"
    if reason:
        try:
            bak = p.with_name(f"{p.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
            shutil.copy2(p, bak)
            shutil.copy2(src, p)
            # 升级动作只发生一次，始终打印（服务静默自愈也能在日志里看到）
            print(f"[星港发射台] 页面已{reason} → {p}（旧版已备份: {bak.name}）", flush=True)
            _clear_skip_ver(p)   # 已升级：旧版「不再提示」记忆作废
        except Exception as e:
            if not quiet:
                print(f"[星港发射台] 页面升级失败: {e}", flush=True)
    elif not quiet:
        print(f"[星港发射台] 检测到页面被你改过 → 保留你的版本（新模板在 {src}）", flush=True)
    _write_template_stamp(p, new_hash)


def cmd_sync_page() -> None:
    """--sync-page <页面文件路径> [--force]：页面落盘 + 模板戳同步（安装器调用）；
    --force：用户改过也升级（备份旧页后覆盖——AI 收到「升级星港页面」时用）"""
    p = None
    force = "--force" in sys.argv
    idx = sys.argv.index("--sync-page")
    if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith("--"):
        p = Path(_expand(sys.argv[idx + 1]))
    if p is None:
        print("[星港发射台] 用法：launchpad.py --sync-page <页面文件路径>", flush=True)
        sys.exit(2)
    if not p.is_file():
        src = SKILL_DIR / "resources" / "launch.html"
        try:
            if src.is_file():
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, p)
                _write_template_stamp(p, _sha256_hex(src))
                print(f"[星港发射台] 页面已落盘（锦囊式）→ {p}", flush=True)
                return
        except Exception as e:
            print(f"[星港发射台] 页面落盘失败: {e}", flush=True)
            sys.exit(1)
        print("[星港发射台] 模板缺失（技能包 resources/launch.html 不存在）", flush=True)
        sys.exit(1)
    _sync_template_page(p, quiet=False, force=force)

# ── 技能清单（目录解析顺序：launchpad.local.json 固化 → 已安装技能 user-config.md 的 DIR → 不显示） ──
# 设计原则：内置卡片 = 已安装技能的「镜像」。星港不硬编码猜目录，不做候选路径探测；
# 技能没装或 user-config.md 没配 DIR → 卡片显示「未安装」，用户想看别的目录用「自定义目录」添加。
# 静态类：(key, 名称, 入口文件, 描述, 图标)
STATIC = [
    ("pouch", "锦囊 · 提示词管理台",
     "prompt-pouch.html", "分组管理提示词、搜索、插值复用、一键复制", "🎒"),
]
# 委派类：(key, 名称, serve 脚本相对路径, 默认端口, 打开路径, 描述, 图标, 默认数据目录)
# 内置值只是 fallback：技能目录里的 service.json 优先（见 _scan_manifests/_delegates），
# 没写 service.json 的技能行为与以前完全一致。
# W2 脚本/数据目录分离：数据目录（serve.py 的 ROOT，页面产物与 data/ 的家）与
# 脚本目录（serve.py 代码所在）是两回事——数据目录按「固化配置 → user-config.md DIR
# → 默认数据目录（须存在 entry）」三级解析；脚本按「数据目录内（解压即跑）→
# service.json 所在技能包 → 已安装技能目录」三级解析，绝不再把技能代码目录当数据目录起服务。
DELEGATES = [
    ("dock", "船坞 · 个人工作台",
     "scripts/serve.py", 8777, "dock.html", "多工作台标签页 + 模块市场 + 数据备份", "⚓", "~/dock"),
    ("mentor", "谋定 · 投资罗盘",
     "scripts/serve.py", 8933, "mentor.html", "网格信号、持仓回填、回测报告", "🧭", "~/mentor"),
]
# 产物目录：@1.3.28 起不再硬编码，改为动态扫描已安装 skill 的 user-config.md
# 读取规则：LAUNCH: artifact → 每个 skill 独立挂到产物架（不再按 OUTPUT_TYPE 分组）

# ── 页面版本变更记录（@N → 变更要点；升级确认弹框 / 页面横幅展示「升级了什么」） ──
# 只记录模板自维护起的版本；更早版本升级时由 _page_upgrade_info 通用文案兜底
PAGE_CHANGELOG = {
    146: [
        "委派技能「▶ 启动服务」成功后自动打开页面：不用再点第二次「打开 ↗」",
    ],
    145: [
        "最近打开 chips 行移至页首（技能台上方）：高频回访入口首屏可见，不再沉在页底",
    ],
    141: [
        "启动弹框「不再提示」：按版本记住选择，横幅与弹框同步静默（新版本发布恢复提示）",
    ],
    140: [
        "页面升级横幅：发现新版时顶部提示（立即升级 / 复制提示词 / 暂不）",
        "双击启动器启动时的升级确认弹框（macOS / Windows）",
    ],
    139: [
        "标题栏火箭 logo 发射动画（11s 逐帧发射 + 光晕）",
        "产物架/收藏架弹框卡片高度修复、内容整体滚动",
        "推荐卡片截图随包发布（13 张，不再 404）",
        "页面模板戳同步（升级/重装自动换新版，改过保留）",
        "reduce-motion 下动画降级为慢呼吸",
    ],
}

# ── 推荐 skill 市场（@1.3.29）：未安装的好 skill 推荐给用户 ──
# 排序：必装核心 skill 靠前 → 报告类靠后 → 其他可选
# (key, 名称, 一句话说明, 安装命令, 使用指南, 截图路径相对 SKILL_DIR/docs/images/)
RECOMMENDED_SKILLS = [
    # ── 🔥 必装核心（最常用，优先推荐）──
    ("prompt-pouch", "锦囊 · 提示词管理台", "分组管理提示词、搜索、插值复用、一键复制",
     "skill-forge install prompt-pouch",
     "说「打开锦囊」→ 管理你的提示词库，可复制/搜索/分组",
     "prompt-pouch.png"),
    ("memory-recap", "记忆回顾 · 会话交接", "跨会话不丢上下文，会话收尾自动提炼快照",
     "skill-forge install memory-recap",
     "说「记忆回顾：交接」→ AI 提炼快照 → 落盘到 ~/MyWork/memory-recap/",
     None),
    ("magic-deck", "魔法幻灯片", "一键生成演示文稿 HTML，玻璃拟态 + 动效",
     "skill-forge install magic-deck",
     "说「做幻灯片」→ AI 生成 deck → 落盘 ~/Desktop/幻灯片名-日期/",
     "magic-deck.png"),
    ("meeting-minutes", "会议纪要", "自动提炼会议要点、行动项、责任人",
     "skill-forge install meeting-minutes",
     "把会议录音转文字丢给 AI → 自动生成纪要",
     "meeting-minutes.png"),
    ("one-pager", "一页纸海报", "把复杂信息浓缩成一张漂亮的海报",
     "skill-forge install one-pager",
     "说「做一页纸」→ AI 生成海报 → 落盘 posters/ 目录",
     "one-pager.png"),
    ("mentor", "谋定 · 投资罗盘", "网格信号、持仓回填、回测报告",
     "skill-forge install mentor",
     "说「谋定」→ 启动本地投资分析服务（默认端口 8933）",
     "mentor.png"),
    ("workdock", "船坞 · 个人工作台", "多工作台标签页 + 模块市场 + 数据备份",
     "skill-forge install workdock",
     "说「装船坞」→ 初始化本地工作台服务（默认端口 8777）",
     "workdock.png"),
    # ── 📄 其他实用工具 ──
    ("article-to-html", "文章装裱", "Word/Markdown 转精美 HTML 文章页",
     "skill-forge install article-to-html",
     "把文档丢给 AI → 自动装裱成网页 → 落盘 ~/articles/文章名-日期/",
     "article-to-html.png"),
    ("decision-log", "决策日志", "记录关键决策的「为什么」，不流水账",
     "skill-forge install decision-log",
     "说「记一下这个决策」→ AI 按四元组记录",
     "decision-log.png"),
    ("commit-heatmap", "提交热力图", "可视化 Git 提交活跃度",
     "skill-forge install commit-heatmap",
     "进入项目目录说「生成热力图」→ 自动生成 HTML",
     "commit-heatmap.png"),
    # ── 📅 报告类（按需安装，靠后）──
    ("daily-report", "日报报告", "每日工作日报，玻璃拟态 UI",
     "skill-forge install daily-report",
     "说「日报」→ AI 按模板提炼当天工作 → 落盘 ~/reports/daily-YYYY-MM-DD/",
     "daily-report.png"),
    ("weekly-report", "周报报告", "每周工作总结",
     "skill-forge install weekly-report",
     "说「周报」→ 提炼本周工作 → 落盘 ~/reports/weekly-YYYY-MM-WN/",
     "weekly-report.png"),
    ("quarterly-report", "季报报告", "每季度业务报告",
     "skill-forge install quarterly-report",
     "说「季报」→ 提炼季度业务 → 落盘 ~/reports/quarterly-YYYY-QN/",
     "quarterly-report.png"),
    ("annual-report", "年报报告", "年度总结报告",
     "skill-forge install annual-report",
     "说「年报」→ 总结全年工作 → 落盘 ~/reports/annual-YYYY/",
     "annual-report.png"),
]

# ── 技能目录来源：key → 源 skill 目录名（已安装技能的 user-config.md 里的 DIR 字段）
SKILL_SRC = {
    "pouch": ["prompt-pouch"],
    "dock": ["workdock", "dock"],
    "mentor": ["mentor"],
}
# 已安装技能的宿主目录（按常见助手扫描；星港只读 user-config.md，不写不碰）
_SKILL_ROOT_CANDS = [
    # 中国
    Path.home() / ".trae-cn" / "skills",
    Path.home() / ".trae" / "skills",
    Path.home() / ".qoder-cn" / "skills",
    Path.home() / ".marscode" / "skills",
    Path.home() / ".workbuddy" / "skills",
    Path.home() / ".codebuddy" / "skills",
    # 外国
    Path.home() / ".claude" / "skills",
    Path.home() / ".cursor" / "skills",
    Path.home() / ".windsurf" / "skills",
    Path.home() / ".codex" / "skills",
    Path.home() / ".gemini" / "skills",
    Path.home() / ".cline" / "skills",
    Path.home() / ".continue" / "skills",
    Path.home() / ".amazonq" / "skills",
]

# ── 模板统一视图（内置项元数据；用户可在 dashboard 基于模板添加同款实例，如第二个锦囊目录） ──
_TEMPLATES = {}
for _k, _n, _e, _d, _i in STATIC:
    _TEMPLATES[_k] = {"type": "static", "name": _n, "entry": _e,
                      "port": None, "desc": _d, "icon": _i}
# 委派模板改为懒加载：_fill_delegate_templates()（依赖 service.json 扫描，模块初始化时扫描缓存尚未定义）
# @1.3.28：产物类改为动态扫描（启动时调用 _build_artifact_templates()）
def _build_artifact_templates():
    """扫描已安装 skill 的 user-config.md 的 LAUNCH: artifact，动态生成产物模板"""
    for item in _scan_artifact_skills():
        _TEMPLATES[item["key"]] = {"type": "artifact", "name": item["name"],
                                   "entry": None, "port": None,
                                   "desc": f"{len(item['dirs'])} 个产物目录", "icon": item["icon"]}

def _hidden_set() -> set:
    """被用户移除的内置项 key（软删除，可恢复）"""
    return set(_load_local().get("hidden") or [])


def _custom_items() -> list:
    """local.json custom 自定义实例（如第二个锦囊目录），附模板展开的 type/entry/port"""
    _fill_delegate_templates()
    out = []
    for c in _load_local().get("custom") or []:
        tpl = _TEMPLATES.get(c.get("base") or "")
        if not tpl or not c.get("dir"):
            continue
        out.append({
            "key": c.get("key") or c["base"], "base": c["base"],
            "name": (c.get("name") or "").strip() or tpl["name"],
            "dir": c["dir"], "type": tpl["type"],
            "entry": tpl.get("entry"), "port": tpl.get("port"),
            "script": tpl.get("script"), "script_dir": tpl.get("script_dir"),
            "desc": (c.get("desc") or "").strip() or tpl["desc"],
            "icon": c.get("icon") or tpl["icon"],
        })
    return out

TOKEN = os.environ.get("DOCK_TOKEN", "")  # 空 = 不鉴权；设了 = 与船坞/谋定共用同一令牌
LOCK = threading.Lock()                   # 委派进程字典的并发保护
CONFIG_LOCK = threading.RLock()           # launchpad.local.json 读改写的互斥（连点改名/排序不再互相覆盖）
PROCS = {}                                # key -> {proc, port, url}
DEAD_KEYS = {}                            # @95 探活发现的死进程 key → 发现时间戳（展示「启动失败」而非「未启动」）
LOG_DIR = DEPLOY_DIR / "logs"             # @95 委派服务 stdout/stderr 日志目录（每 key 一份，启动时滚动归档）
RECENT_JSON = DEPLOY_DIR / "launchpad.recent.json"  # @95 最近打开记录（轻量文件，不参与配置备份池）
RECENT_KEEP = 8                           # 最近打开保留条数（按 url 去重，最新在前）
FAIL_FILE = DEPLOY_DIR / ".lp-failed.json"  # 启动失败记录 key → {ts, reason}（重启星港后仍能看到失败原因）
FAIL_REASON = {}                          # key -> {"ts": 时间戳, "reason": 文本}（内存视图，与 FAIL_FILE 同步）
FAIL_LOCK = threading.RLock()             # FAIL_REASON/FAIL_FILE 读改写互斥

VERSION = "1.0.0"  # 对外语义化版本（页脚「星港 vX.Y.Z」，服务端注入动态渲染）：功能/交互/服务任一升级时 bump；对内升级检测用页面戳 launchpad@N（sf-template），两者解耦
# @1.3.63 服务代码指纹（sha256 前 8 位）：手写 VERSION 会漏 bump，升级后用它确认部署目录代码是否真的更新
_CODE_FP = hashlib.sha256(Path(__file__).resolve().read_bytes()).hexdigest()[:8]

CURRENT_PORT = 0        # 当前实例绑定端口（main 启动成功后赋值，供运行中改配置迁移状态文件用）
CURRENT_HOST = "127.0.0.1"

# ── 短时缓存（time.monotonic，避免每个静态请求都重扫磁盘）──
_SCAN_CACHE = {}        # key -> (过期时刻, 值)
SCAN_TTL = 2.0          # 目录扫描缓存时长（秒）
PAGE_STAMP_TTL = 60.0   # 页面模板版本戳缓存时长（秒）
HOSTS_TTL = 60.0        # 允许主机白名单（含本机 LAN IP）缓存时长（秒）
BACKUP_MAX_FILES = 4000   # @1.3.63 全量备份 zip 文件数上限（超限截断并附 _INCOMPLETE_BACKUP.txt 说明，不再静默）


def _cache_get(key):
    item = _SCAN_CACHE.get(key)
    if item and item[0] > time.monotonic():
        return item[1]
    return None


def _cache_put(key, val, ttl: float = SCAN_TTL) -> None:
    _SCAN_CACHE[key] = (time.monotonic() + ttl, val)
    if len(_SCAN_CACHE) > 128:   # 兜底清理过期项，避免 key 无限增长
        now = time.monotonic()
        for k in [k for k, v in list(_SCAN_CACHE.items()) if v[0] <= now]:
            _SCAN_CACHE.pop(k, None)


# ── 委派技能声明式清单（service.json）：技能在自家目录声明 key/端口/入口，星港不再硬编码 ──
_KEY_RE = re.compile(r"^[a-z0-9_-]{1,32}$")


def _scan_manifests() -> dict:
    """扫描 DEPLOY_DIR.parent 下每个子目录的 service.json（不递归），返回 {key: {...}}。
    校验：key 形如 [a-z0-9_-]{1,32}、port 为 1..65535 整数、script/entry 为非空字符串、
    script 指向该技能目录内的真实文件（防路径穿越）；不合法清单静默跳过，不抛错。
    结果缓存 SCAN_TTL 秒（页面一次加载会多次取 /api/services）。"""
    hit = _cache_get("manifests")
    if hit is not None:
        return dict(hit)
    # 扫描根集合：全部助手技能目录（已安装技能带 service.json 时命中）+ 星港部署目录的 parent（兼容旧布局）
    roots = list(_SKILL_ROOT_CANDS)
    if DEPLOY_DIR.parent not in roots:
        roots.append(DEPLOY_DIR.parent)
    subs = []
    for root in roots:
        try:
            subs += sorted(root.iterdir()) if root.is_dir() else []
        except OSError:
            continue
    out = {}
    seen_dirs = set()
    for d in subs:
        if not d.is_dir() or d.name.startswith("."):
            continue
        rp = str(d.resolve())
        if rp in seen_dirs:
            continue
        seen_dirs.add(rp)
        mf = d / "service.json"
        if not mf.is_file():
            continue
        try:
            raw = json.loads(mf.read_text("utf-8"))
            if not isinstance(raw, dict):
                continue
            base = d.resolve()
            key, port = raw.get("key"), raw.get("port")
            script, entry = raw.get("script"), raw.get("entry")
            if not isinstance(key, str) or not _KEY_RE.match(key):
                continue
            if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
                continue
            if not isinstance(script, str) or not script.strip():
                continue
            if not isinstance(entry, str) or not entry.strip():
                continue
            sp = (base / script.strip()).resolve()
            if base != sp and base not in sp.parents:   # 脚本必须落在技能目录内
                continue
            if not sp.is_file():
                continue
        except Exception:
            continue
        raw_dir = str(raw.get("dir") or "").strip()   # 可选：数据目录默认值（如 "~/dock"）
        out[key] = {"key": key, "name": str(raw.get("name") or key),
                    "script": script.strip(), "port": port, "entry": entry.strip(),
                    "desc": str(raw.get("desc") or ""),
                    "icon": str(raw.get("icon") or "🔌"),
                    "script_dir": str(base),             # 脚本所在技能包目录
                    "dir": str(_expand(raw_dir)) if raw_dir else None}   # 数据目录候选（None 时沿用内置默认）
    _cache_put("manifests", out)
    return dict(out)


def _delegates() -> list:
    """委派技能清单（list of dict）：内置 DELEGATES 兜底 + service.json 声明覆盖/新增
    （manifest 优先，按 key 去重；manifest 未声明的字段沿用内置默认）。
    字段语义：dir = 数据目录候选（内置默认 / service.json 声明），script_dir = 脚本所在技能包目录"""
    out = {}
    for key, name, script, port, entry, desc, icon, data_dir in DELEGATES:
        out[key] = {"key": key, "name": name, "script": script, "port": port,
                    "entry": entry, "desc": desc, "icon": icon,
                    "dir": data_dir, "script_dir": None}
    for key, dl in _scan_manifests().items():
        merged = dict(out.get(key) or {"key": key, "name": "", "script": "scripts/serve.py",
                                       "port": 0, "entry": "index.html", "desc": "",
                                       "icon": "🔌", "dir": None, "script_dir": None})
        merged.update({k: v for k, v in dl.items() if v})   # 只覆盖非空字段，默认数据目录得以保留
        out[key] = merged
    return list(out.values())


def _delegate_keys() -> set:
    """委派 key 白名单（含 service.json 声明的技能）"""
    return {dl["key"] for dl in _delegates()}


def _script_of(key: str) -> str:
    """委派 key → serve 脚本相对路径（找不到时按老约定 scripts/serve.py）"""
    for dl in _delegates():
        if dl["key"] == key:
            return dl["script"]
    return "scripts/serve.py"


def _fill_delegate_templates() -> None:
    """委派模板懒加载：service.json 随磁盘变化，模板需在扫描函数可用后按需重建"""
    for dl in _delegates():
        _TEMPLATES[dl["key"]] = {"type": "delegate", "name": dl["name"], "entry": dl["entry"],
                                 "port": dl["port"], "script": dl["script"],
                                 "script_dir": dl["script_dir"],
                                 "desc": dl["desc"], "icon": dl["icon"]}


# ── 工具 ──
def _expand(p) -> Path:
    """路径展开（双平台）：~ → 用户主目录（macOS/Linux HOME、Windows USERPROFILE），
    %VAR%/$VAR → 环境变量（Windows 习惯写法 %USERPROFILE%\forge-pages 同样可用）；
    未定义的变量原样保留，绝对路径原样返回"""
    p = os.path.expandvars(str(p))
    if p.startswith("~"):
        p = os.path.expanduser(p)
    return Path(p)


def _lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()



def _local_ips() -> set:
    """收集本机全部 IPv4 地址：多网段 UDP connect 探测——各网卡出口网段不同，
    connect 只做本地路由决策并绑定源地址、不实际发包；VPN/虚拟网卡各有出口，逐一命中。
    gethostbyname_ex 兜底（hostname 未映射 /etc/hosts 的机器上它拿不到，不能只靠它）。"""
    ips = set()
    for probe in ("10.255.255.255", "172.31.255.255", "192.168.255.255",
                  "100.64.255.255", "169.254.255.255"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((probe, 1))
            ips.add(s.getsockname()[0])
        except OSError:
            pass
        finally:
            s.close()
    try:
        _, _, hs = socket.gethostbyname_ex(socket.gethostname())
        ips.update(hs)
    except OSError:
        pass
    return {str(ip).strip().lower() for ip in ips if ip}


def _host_of(value: str) -> str:
    """从 Host / Origin 头里取出主机名：去掉协议、端口、路径与 IPv6 方括号（统一小写）"""
    v = (value or "").strip().lower()
    if not v:
        return ""
    if "//" in v:
        v = v.split("//", 1)[1]
    v = v.split("/", 1)[0]
    if v.startswith("["):        # IPv6 形态 [::1]:8899 → ::1
        return v[1:].split("]", 1)[0]
    if v.count(":") == 1:        # host:port → host
        return v.split(":", 1)[0]
    return v


def _allowed_hosts() -> set:
    """写请求允许的 Host/Origin 主机名集合：本机回环 + 本机全部 IPv4 地址。
    gethostbyname_ex(gethostname) 把 VPN/多网卡/虚拟网卡地址一并收进来——
    只放行单张网卡的 LAN IP 时，换网段（连 VPN/插网线）后本机访问会莫名 403。
    （服务支持 HOST=0.0.0.0 局域网共享，不能只放行 localhost）；探测结果缓存 60 秒"""
    cached = _cache_get("allowed-hosts")
    if cached is not None:
        return cached
    hosts = {"127.0.0.1", "localhost", "::1"}
    try:
        ip = (_lan_ip() or "").strip()
        if ip:
            hosts.add(ip.lower())
    except Exception:
        pass
    try:
        hosts.update(_local_ips())
    except Exception:
        pass
    _cache_put("allowed-hosts", hosts, HOSTS_TTL)
    return hosts


def _free_port(base: int) -> int:
    for p in range(base, base + 20):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", p))
            s.close()
            return p
        except OSError:
            s.close()
    return 0


def _load_local() -> dict:
    if LOCAL_JSON.is_file():
        try:
            return json.loads(LOCAL_JSON.read_text("utf-8"))
        except Exception:
            return {}
    return {}


BK_KEEP = 10  # @91 备份池滚动保留份数（当前 + 近 9 次历史）：配置每次写回都自动备份、频次高，10 份≈一周回滚窗口；单份仅几 KB 不占空间


def _bts_key(f):
    """备份文件名时间戳排序键（文件名格式：<name>.<YYYYMMDD-HHMMSS-mmm>）。
    @1.3.63：copy2 保留原 mtime，按 st_mtime 排序会错乱（滚动删除可能误删新备份）——
    统一按文件名时间戳字符串排序（与 api/backup/list 一致，天然有序）。"""
    return f.name.rsplit(".", 1)[-1]


def _backup_now() -> tuple:
    """立即备份：当前 launchpad.local.json 存档到 backup/（滚动留最近 BK_KEEP 份，与写回自动备份同池）。
    返回 (备份文件名, 池内现有份数)；配置文件不存在时返回 ("", 0)。@88 手动「立即备份」复用
    @91 时间戳加毫秒 3 位（秒级时间戳同秒多次备份互相覆盖，锦囊同坑）
    @跳过优化：当前配置与最新备份内容相同 → 不重复写入，返回 ("skipped", 现有份数)"""
    if not LOCAL_JSON.is_file():
        return "", 0
    backup = DEPLOY_DIR / "backup"
    backup.mkdir(parents=True, exist_ok=True)
    # 跳过逻辑：比较当前配置哈希与最新备份哈希
    cur_hash = hashlib.sha256(LOCAL_JSON.read_bytes()).hexdigest()
    olds = sorted(backup.glob(f"{LOCAL_JSON.name}.*"), key=_bts_key)
    if olds:
        latest_hash = hashlib.sha256(olds[-1].read_bytes()).hexdigest()
        if cur_hash == latest_hash:
            return "skipped", len(olds)
    ts = time.strftime("%Y%m%d-%H%M%S") + "-%03d" % (time.time() * 1000 % 1000)
    shutil.copy2(LOCAL_JSON, backup / f"{LOCAL_JSON.name}.{ts}")
    olds = sorted(backup.glob(f"{LOCAL_JSON.name}.*"), key=_bts_key)
    for old in olds[:-BK_KEEP]:
        old.unlink(missing_ok=True)
    return f"{LOCAL_JSON.name}.{ts}", min(len(olds), BK_KEEP)


def _save_local(data: dict) -> None:
    # 写前自动备份（同锦囊数据处理机制）：backup/ 目录滚动留最近 BK_KEEP 份，
    # 每次覆盖写回（改卡片/目录/浏览器顺序/导入恢复等）前先存档旧配置。
    # 并发保护：全程持 CONFIG_LOCK，且原子写（同目录临时文件 + os.replace），
    # 避免连点改名/排序时读者读到半截 JSON 或多请求互相覆盖
    with CONFIG_LOCK:
        _backup_now()
        payload = json.dumps(data, ensure_ascii=False, indent=2)
        tmp = LOCAL_JSON.parent / f".{LOCAL_JSON.name}.tmp-{os.getpid()}-{threading.get_ident()}"
        tmp.write_text(payload, "utf-8")
        try:
            os.replace(str(tmp), str(LOCAL_JSON))
        except Exception:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise


def _mutate_local(fn):
    """读 → 改 → 写 全程互斥（与 _save_local 同一把 CONFIG_LOCK）：
    fn(local) 在锁内修改配置 dict 并返回结果（或 None），随后统一原子写回。
    @1.3.63 统一所有读-改-写端点，消除连点/双标签页并发丢更新窗口。"""
    with CONFIG_LOCK:
        local = _load_local()
        res = fn(local)
        _save_local(local)
        return res


def _parse_user_config(cfg: Path):
    """读 skill 的 user-config.md，返回 {LAUNCH, DIR, NAME}（未配置返回 {}）"""
    if not cfg.is_file():
        return {}
    out = {}
    try:
        for line in cfg.read_text("utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.lstrip().startswith("#"):
                continue
            for key in ("LAUNCH", "DIR"):
                if s.startswith(f"{key}:"):
                    v = s[len(key) + 1:].split("#")[0].strip().strip('"').strip("'")
                    if v:
                        out[key] = v
    except Exception:
        pass
    return out


def _scan_all_skills():
    """@1.3.28 通用扫描所有已安装 skill 的 user-config.md。
    同名 skill 在多目录安装时按 skill 目录名去重（取第一个能读到的配置）。
    返回 [{"key", "name", "dir", "launch"}]。"""
    seen = {}   # skill_dir_name → info（去重）
    for root in _SKILL_ROOT_CANDS:
        if not root.is_dir():
            continue
        for skill_dir in sorted(root.iterdir()):
            if not skill_dir.is_dir() or skill_dir.name.startswith("."):
                continue
            if skill_dir.name in seen:
                continue   # 去重：同名 skill 多目录安装只取第一次
            cfg = skill_dir / "user-config.md"
            info = _parse_user_config(cfg)
            launch = info.get("LAUNCH")
            if not launch:
                continue
            dir_v = info.get("DIR", "")
            dir_p = None
            if dir_v and dir_v.lower() != "auto":
                dir_p = _expand(dir_v)
            seen[skill_dir.name] = {
                "key": skill_dir.name,
                "launch": launch,
                "dir": dir_p,
            }
    return list(seen.values())


def _scan_artifact_skills():
    """动态扫描所有已安装 skill 的 user-config.md，返回 [{"key", "name", "icon", "dirs"}]
    LAUNCH: artifact 的 skill 才返回；每个 skill 独立一张卡片。
    结果缓存 SCAN_TTL 秒（页面加载时 /api/services 与多个静态请求会重复调用，避免反复遍历技能目录）；
    返回浅拷贝 list，调用方改动不影响缓存。"""
    hit = _cache_get("artifact-skills")
    if hit is not None:
        return list(hit)
    res = _scan_artifact_skills_raw()
    _cache_put("artifact-skills", res)
    return list(res)


def _scan_artifact_skills_raw():
    result = []
    for item in _scan_all_skills():
        if item["launch"] != "artifact":
            continue
        dir_p = item["dir"]
        if not dir_p:
            continue
        result.append({
            "key": f"artifact-{item['key']}",
            "name": item["key"].replace("-", " ").title(),
            "icon": "📦",
            "dirs": [dir_p],
        })
    return result


def _installed_skill_keys():
    """返回所有已安装 skill 的目录名集合（按 _scan_all_skills 去重后的）"""
    return {item["key"] for item in _scan_all_skills()}


# 推荐卡片图标（与技能台一致；缺省回退 🌟）
RECOMMENDED_ICONS = {
    "prompt-pouch": "🎒",
    "memory-recap": "🧠",
    "magic-deck": "🎬",
    "meeting-minutes": "📝",
    "one-pager": "🖼",
    "mentor": "🧭",
    "workdock": "⚓",
    "article-to-html": "🖋",
    "decision-log": "📌",
    "commit-heatmap": "🔥",
    "daily-report": "☀️",
    "weekly-report": "📅",
    "quarterly-report": "📈",
    "annual-report": "🏆",
}


def _recommended_uninstalled():
    """对比 RECOMMENDED_SKILLS 与已安装集合，返回未安装的推荐列表。
    截图路径转成星港可访问的 URL（/screenshot/<key>.png）。"""
    installed = _installed_skill_keys()
    out = []
    for key, name, desc, install_cmd, usage, shot in RECOMMENDED_SKILLS:
        if key in installed:
            continue   # 已装的不推荐
        out.append({
            "key": key,
            "name": name,
            "desc": desc,
            "install_cmd": install_cmd,
            "usage": usage,
            "icon": RECOMMENDED_ICONS.get(key, "🌟"),
            "screenshot": f"/screenshot/{shot}" if shot else None,
        })
    return out


def _artifact_dirs_by_key(key: str):
    """按 key（如 artifact-daily）返回该类型所有 DIR 路径列表"""
    ot = key.replace("artifact-", "", 1) if key.startswith("artifact-") else key
    for item in _scan_artifact_skills():
        if item["key"] == f"artifact-{ot}" or ot in item["key"]:
            return item["dirs"]
    return []


def _skill_dir_from_config(key: str):
    """读已安装 skill 的 user-config.md 里的 DIR 字段（yaml 块格式 `DIR: ~/xxx` 或
    prose 行 `- **DIR**：...默认 `~/xxx``——workdock 用 prose），返回展开后的目录 Path；
    未安装 / 读不到 / DIR 为 auto（运行时动态目录）时返回 None，由候选路径兜底。"""
    for name in SKILL_SRC.get(key) or []:
        for root in _SKILL_ROOT_CANDS:
            cfg = root / name / "user-config.md"
            if not cfg.is_file():
                continue
            try:
                for line in cfg.read_text("utf-8", errors="ignore").splitlines():
                    s = line.strip()
                    if not s or s.startswith("#"):
                        continue
                    v = ""
                    m = re.match(r"^DIR:\s*(.+)$", s, re.I)
                    if m:
                        v = m.group(1).split("#")[0].strip().strip('"').strip("'")
                    elif "**DIR**" in s and ("：" in s or ": " in s):
                        m2 = re.search(r"`([^`]+)`", s)   # prose：取第一个反引号值（默认目录）
                        v = m2.group(1).strip() if m2 else ""
                    if v and v.lower() != "auto":
                        return _expand(v)
            except Exception:
                continue
    return None


def _skill_home(key: str) -> Path:
    """已安装技能目录（user-config.md 所在目录，scripts/ 通常随装）；未安装返回 None。
    W2 脚本目录第三级兜底：星港从用户技能目录跑、service.json 未命中时，脚本从技能目录取。"""
    for name in SKILL_SRC.get(key) or []:
        for root in _SKILL_ROOT_CANDS:
            if (root / name).is_dir():
                return root / name
    return None


def _pick_dir(need: str, local: dict, key: str) -> Path:
    """目录解析（彻底收敛版）：local.json 固化优先 → 已安装 skill 的 user-config.md DIR → 不显示。
    不再有候选路径探测——星港不猜目录，单一真相源是技能自己的配置。"""
    if local.get("skills", {}).get(key):
        p = _expand(local["skills"][key])
        if (p / need).is_file():
            return p
    p = _skill_dir_from_config(key)
    if p and (p / need).is_file():
        return p
    return None


def _scan_html(root: Path) -> list:
    """目录扫描（缓存版，按目录路径缓存 SCAN_TTL 秒）：页面一次加载会请求几十个资源，
    避免每个请求都重新遍历磁盘。返回浅拷贝 list，调用方随意改不影响缓存。"""
    if not root:
        return []
    key = f"html:{root}"
    hit = _cache_get(key)
    if hit is not None:
        return list(hit)
    res = _scan_html_raw(root)
    _cache_put(key, res)
    return list(res)


def _scan_html_raw(root: Path, depth: int = 0) -> list:
    """递归扫描目录下全部 html（目录 + 多级子目录，限 4 级），返回 [{"name": 相对路径, "mtime": 修改时间戳, "ctime": 创建时间戳}]（@59 文件排序：后端按名称序扫描，展示排序由前端按所选字段执行）；
    跳过噪声目录（node_modules/.git/隐藏目录等）——支持用户把整个前端工程目录托管进来"""
    if not root or not root.is_dir() or depth > 4:
        return []
    out = []
    for p in sorted(root.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if p.is_dir():
            if p.name.startswith(".") or p.name in _SKIP_DIRS:
                continue
            for r in _scan_html_raw(p, depth + 1):
                out.append({"name": f"{p.name}/{r['name']}", "mtime": r["mtime"], "ctime": r["ctime"]})
        elif p.suffix.lower() in (".html", ".htm"):
            st = p.stat()
            out.append({"name": p.name, "mtime": st.st_mtime,
                        "ctime": getattr(st, "st_birthtime", st.st_ctime)})  # macOS 真实创建时间，无则回退 ctime
    return out


_SKIP_DIRS = {"node_modules", "backup", "__pycache__", "venv", ".venv"}


def _entry_for(root: Path) -> str:
    """目录入口页解析：用户配置（ext_entry，值为目录内相对路径）优先 →
    默认根 index.html/index.htm；配置/文件失效时返回空串（前端回退列表第一个）。
    @89 收藏架的 pages_entry 入口概念已移除（列表点开即用，入口徽章无实际作用），仅自定义目录保留入口页"""
    if not root or not root.is_dir():
        return ""
    local = _load_local()
    v = (local.get("ext_entry") or {}).get(str(root))
    if v and isinstance(v, str):
        vv = v.replace("\\", "/")
        if not vv.startswith((".", "/")) and ".." not in vv.split("/"):
            if (root / v).is_file():
                return v
    for cand in ("index.html", "index.htm"):
        if (root / cand).is_file():
            return cand
    return ""


def _pages_dir() -> Path:
    """收藏架目录解析（@1.3.64 修复 PAGES_DIR 死配置：user-config.md 的 PAGES_DIR 从未生效）。
    优先级：LAUNCHPAD_PAGES 环境变量 > local.pages_dir > user-config.md PAGES_DIR > ~/forge-pages"""
    local = _load_local()
    if local.get("pages_dir"):
        return _expand(local["pages_dir"])
    env = os.environ.get("LAUNCHPAD_PAGES", "").strip()
    if env:
        return _expand(env)
    for cfg in [SKILL_DIR / "user-config.md"] + [
            root / "launchpad" / "user-config.md" for root in _SKILL_ROOT_CANDS]:
        if not cfg.is_file():
            continue
        try:
            for line in cfg.read_text(encoding="utf-8").splitlines():
                line = line.split("#", 1)[0].strip()
                if line.startswith("PAGES_DIR:"):
                    v = line[10:].strip().strip('"').strip("'")
                    if v:
                        return _expand(v)
        except Exception:
            pass
        break
    return Path.home() / "forge-pages"


def _short(p: Path) -> str:
    """绝对路径显示缩写：用户主目录前缀替换为 ~（跨系统，页面列表展示用）"""
    s = str(p)
    home = str(Path.home())
    if s == home:
        return "~"
    if s.startswith(home + os.sep):
        return "~" + s[len(home):]
    return s


# ── 浏览器偏好（用户可在 dashboard 配置打开顺序，未配置时回退系统默认浏览器） ──
# 探测表：各平台常见浏览器 (id, 显示名, 探测方式)；打开时按 local.json browsers 顺序逐个尝试
_DARWIN_APPS = [
    ("chrome", "Google Chrome", "/Applications/Google Chrome.app"),
    ("safari", "Safari", "/Applications/Safari.app"),
    ("edge", "Microsoft Edge", "/Applications/Microsoft Edge.app"),
    ("firefox", "Firefox", "/Applications/Firefox.app"),
    ("arc", "Arc", "/Applications/Arc.app"),
    ("brave", "Brave Browser", "/Applications/Brave Browser.app"),
    ("opera", "Opera", "/Applications/Opera.app"),
    ("vivaldi", "Vivaldi", "/Applications/Vivaldi.app"),
]
_WIN_EXES = [
    ("chrome", "Google Chrome", [
        "%PROGRAMFILES%\\Google\\Chrome\\Application\\chrome.exe",
        "%PROGRAMFILES(X86)%\\Google\\Chrome\\Application\\chrome.exe",
        "%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"]),
    ("edge", "Microsoft Edge", [
        "%PROGRAMFILES(X86)%\\Microsoft\\Edge\\Application\\msedge.exe",
        "%PROGRAMFILES%\\Microsoft\\Edge\\Application\\msedge.exe"]),
    ("firefox", "Firefox", ["%PROGRAMFILES%\\Mozilla Firefox\\firefox.exe"]),
    ("opera", "Opera", ["%LOCALAPPDATA%\\Programs\\Opera\\opera.exe"]),
]
_LINUX_CMDS = [
    ("chrome", "Google Chrome", "google-chrome"),
    ("chromium", "Chromium", "chromium"),
    ("firefox", "Firefox", "firefox"),
    ("brave", "Brave Browser", "brave-browser"),
    ("edge", "Microsoft Edge", "microsoft-edge"),
]


def _detect_browsers() -> list:
    """探测本机已装浏览器，返回 [{id, name}]（按探测表顺序）"""
    found = []
    if sys.platform == "darwin":
        for bid, name, path in _DARWIN_APPS:
            if Path(path).exists():
                found.append({"id": bid, "name": name})
    elif os.name == "nt":
        for bid, name, paths in _WIN_EXES:
            if any(Path(os.path.expandvars(p)).exists() for p in paths):
                found.append({"id": bid, "name": name})
    else:
        for bid, name, cmd in _LINUX_CMDS:
            if shutil.which(cmd):
                found.append({"id": bid, "name": name})
    return found


def _open_with(bid: str, url: str) -> bool:
    """用指定浏览器打开 URL，成功返回 True（未安装/打开失败返回 False）。
    macOS 下先 AppleScript activate 把浏览器窗口拉到最前面，再 open URL——
    否则 Chrome 已在后台运行时，新标签页静默打开但窗口不前置，用户看起来「点了没反应」。"""
    try:
        if sys.platform == "darwin":
            name = next((n for i, n, _ in _DARWIN_APPS if i == bid), None)
            if not name:
                return False
            # 先 activate 把浏览器拉到前台（仅 macOS；其他平台 open 自带前置）
            try:
                subprocess.run(["osascript", "-e", f'tell application "{name}" to activate'],
                               capture_output=True, timeout=5)
            except Exception:
                pass  # activate 失败不阻塞，继续 open URL
            r = subprocess.run(["open", "-a", name, url],
                               capture_output=True, timeout=15)
            return r.returncode == 0
        if os.name == "nt":
            exe = None
            for i, _, paths in _WIN_EXES:
                if i != bid:
                    continue
                for p in paths:
                    if Path(os.path.expandvars(p)).exists():
                        exe = os.path.expandvars(p)
                        break
            if not exe:
                return False
            subprocess.Popen([exe, url], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return True
        cmd = next((c for i, _, c in _LINUX_CMDS if i == bid), None)
        if not cmd or not shutil.which(cmd):
            return False
        subprocess.Popen([cmd, url], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def _open_url(url: str, preferred: str = "") -> str:
    """按用户配置的浏览器优先级打开 URL；卡片指定专用浏览器（preferred）时先试它、失败回退全局顺序；未配置时用探测表顺序（Chrome 打头，支持目录授权等能力），全失败回退系统默认浏览器。
    返回 "ok"=已打开 / ""=无可用浏览器（调用方提示用户复制链接）"""
    if preferred and _open_with(preferred, url):
        return "ok"
    order = _load_local().get("browsers") or []
    if not order:
        order = [b["id"] for b in _detect_browsers()]
    for bid in order:
        if bid == preferred:  # 专用浏览器已试过，跳过
            continue
        if _open_with(bid, url):
            return "ok"
    try:
        if webbrowser.open(url):   # 必须看返回值：系统无浏览器时它静默返回 False 而不抛异常
            return "ok"
    except Exception:
        pass
    return ""


def _safe_open_target(url: str) -> str:
    """仅允许本机回环地址（相对路径拼本机端口 / 127.0.0.1 / localhost），返回可打开的完整 URL"""
    if url.startswith("/"):
        return f"http://127.0.0.1:{CURRENT_PORT}{url}"
    if url.startswith("http://127.0.0.1:") or url.startswith("http://localhost:"):
        return url
    return ""


def _state_file() -> Path:
    """运行时状态文件：<pages_dir>/.lp-running.json——其他技能『星港发射台优先』检测协议的第一探测点。
    多实例共存：instances 数组（每份星港发射台一条记录，互不覆盖；端口顺延各占各的）。"""
    return _pages_dir() / ".lp-running.json"


def _read_state() -> list:
    """读状态文件 → instances 数组；兼容旧版单对象格式"""
    try:
        sf = _state_file()
        if not sf.is_file():
            return []
        d = json.loads(sf.read_text("utf-8"))
        if isinstance(d, dict) and isinstance(d.get("instances"), list):
            return d["instances"]
        if isinstance(d, dict) and "port" in d:
            return [d]
    except Exception:
        pass
    return []


def _pid_alive(pid) -> bool:
    """本机进程存活判断（状态文件只记录本机实例，pid 已死即残留条目可清理）"""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except Exception:
        return True  # 权限等异常保守视为存活，不误删


def _write_state(port: int, host: str) -> None:
    """追加/更新本实例的运行状态（pid 去重自己），不覆盖其他实例的条目；
    条目带 skill_dir 标识归属（多份星港发射台共存时，launcher 只认自己的实例），顺带清理死进程残留"""
    try:
        _state_file().parent.mkdir(parents=True, exist_ok=True)
        ins = []
        for i in _read_state():
            if not isinstance(i, dict) or i.get("pid") == os.getpid():
                continue
            if _pid_alive(i.get("pid")):
                ins.append(i)
        ins.append({"port": port, "host": host, "pid": os.getpid(),
                    "skill_dir": str(SKILL_DIR),
                    "deploy_dir": str(DEPLOY_DIR),   # 单实例检测用：同配置 = 收藏架 + 技能目录都相同
                    "started_at": time.strftime("%Y-%m-%d %H:%M:%S")})
        _state_file().write_text(
            json.dumps({"instances": ins}, ensure_ascii=False), "utf-8",
        )
    except Exception:
        pass


def _clear_state() -> None:
    """仅移除自己写入的状态条目（pid 匹配才删）；其他实例条目保留，数组空则删文件"""
    try:
        sf = _state_file()
        if not sf.is_file():
            return
        ins = [i for i in _read_state() if isinstance(i, dict) and i.get("pid") != os.getpid()]
        if ins:
            sf.write_text(json.dumps({"instances": ins}, ensure_ascii=False), "utf-8")
        else:
            sf.unlink(missing_ok=True)
    except Exception:
        pass


import atexit
import signal
atexit.register(_clear_state)


def _sig_handler(signum, frame):
    """SIGTERM/SIGHUP（关终端窗口）→ 停靠委派 + 清理状态文件后退出"""
    _shutdown_delegates()
    _clear_state()
    sys.exit(0)


signal.signal(signal.SIGTERM, _sig_handler)
if hasattr(signal, "SIGHUP"):
    signal.signal(signal.SIGHUP, _sig_handler)


def _config_err(cfg) -> str:
    """校验导入的备份配置结构，返回错误文案（合法返回空串）"""
    if not isinstance(cfg, dict):
        return "需为 JSON 对象"
    for k in ("skills", "names"):
        if k in cfg and not isinstance(cfg[k], dict):
            return f"{k} 需为对象"
    for k in ("extra_dirs", "browsers", "custom", "hidden"):
        if k in cfg and not isinstance(cfg[k], list):
            return f"{k} 需为数组"
    if "order" in cfg and not (isinstance(cfg["order"], dict)
            and all(isinstance(v, list) for v in cfg["order"].values())):
        return "order 需为对象（值均为数组）"
    if "card_browsers" in cfg and not (isinstance(cfg["card_browsers"], dict)
            and all(isinstance(v, str) for v in cfg["card_browsers"].values())):
        return "card_browsers 需为对象（值均为浏览器 id 字符串）"
    if "pages_dir" in cfg and not isinstance(cfg["pages_dir"], str):
        return "pages_dir 需为字符串"
    if "ext_entry" in cfg and not (isinstance(cfg["ext_entry"], dict)
            and all(isinstance(v, str) for v in cfg["ext_entry"].values())):
        return "ext_entry 需为对象（值均为字符串）"
    return ""


def _extra_dirs() -> list:
    local = _load_local()
    return [d for d in local.get("extra_dirs", []) if _expand(d).is_dir()]


# ── 服务清单（每次 /api/services 实时构建，目录变化即时反映） ──
def _page_stamp() -> str:
    """读发射台页面头部的模板版本戳 <meta name="sf-template" content="...">（读不到返回 ""），
    结果缓存 60 秒：用于确认「页面文件 / 服务代码」是否同一版本。"""
    hit = _cache_get("page-stamp")
    if hit is not None:
        return hit
    stamp = ""
    try:
        html = _dashboard().read_text("utf-8", errors="ignore")
        i = html.find("sf-template")
        if i >= 0:
            start = html.rfind("<meta", 0, i)      # 先框定所属 meta 标签，避免误读到相邻 meta 的 content
            end = html.find(">", i)
            if start < 0:
                start = max(0, i - 200)
            if end < 0:
                end = min(len(html), i + 300)
            tag = html[start:end + 1]
            j = tag.find("content=")                # name/content 顺序都可能
            if j >= 0:
                rest = tag[j + len("content="):]
                q = rest[:1]
                if q in ("\"", "'"):
                    k = rest.find(q, 1)
                    if k > 0:
                        stamp = rest[1:k].strip()
    except Exception:
        stamp = ""
    _cache_put("page-stamp", stamp, PAGE_STAMP_TTL)
    return stamp


def _services() -> dict:
    local = _load_local()
    _fill_delegate_templates()
    hidden = _hidden_set()
    names = dict(local.get("names") or {})  # 内置项显示名覆盖（用户可改名）
    skills, delegates, artifacts = [], [], []
    for key, name, entry, desc, icon in STATIC:
        if key in hidden:
            continue
        d = _pick_dir(entry, local, key)
        skills.append({
            "key": key, "name": names.get(key) or name, "icon": icon, "desc": desc,
            "status": "ok" if d else "missing",
            "dir": str(d.resolve()) if d else None,
            "entry": f"/static/{key}/{entry}" if d else None,
            "added": _added_of(local, key, d),
            "kind": "builtin",
        })
    for dl in _delegates():
        key = dl["key"]
        if key in hidden:
            continue
        d = _pick_dir(dl["entry"], local, key)   # 数据目录以页面产物（entry）为存在标志
        if d is None and dl.get("dir"):          # 默认数据目录（内置兜底 / service.json 声明）
            cand = _expand(dl["dir"])
            if (cand / dl["entry"]).is_file():
                d = cand
        st = "missing"
        url = None
        with LOCK:
            info = PROCS.get(key)
            if info and info["proc"].poll() is None:
                st, url = "running", info["url"]
            elif info:
                st, url = "failed", None
                PROCS.pop(key, None)
            elif d and key in DEAD_KEYS:  # @95 探活发现的死进程：显示「启动失败」而非「未启动」
                st = "failed"
        if st == "missing" and d:
            st = "stopped"
        rec = FAIL_REASON.get(key) or {}
        delegates.append({
            "key": key, "name": names.get(key) or dl["name"], "icon": dl["icon"], "desc": dl["desc"],
            "status": st,
            "dir": str(d.resolve()) if d else None,
            "script_dir": dl.get("script_dir") or None,   # 脚本所在技能包目录（W2 分离）
            "default_port": dl["port"], "entry": dl["entry"],
            "url": url,
            "login_hint": f"/login?token={TOKEN}" if TOKEN else None,
            "added": _added_of(local, key, d),
            "kind": "builtin",
            "failed_at": rec.get("ts") or DEAD_KEYS.get(key) or None,  # 最近一次启动失败时间（无则 null）
            "last_error": rec.get("reason") or "",                     # 最近一次启动失败原因（无则空串）
        })
    # @1.3.28：动态扫描产物类 skill（LAUNCH: artifact）
    for item in _scan_artifact_skills():
        key, name, icon = item["key"], item["name"], item["icon"]
        if key in hidden:
            continue
        # 产物目录：固化值 > 技能 user-config.md DIR；目录存在即可（不要求入口文件）
        d = None
        if local.get("skills", {}).get(key):
            p = _expand(local["skills"][key])
            if p.is_dir():
                d = p
        if d is None:
            # 动态类型：用第一个产物目录（多个同类型合并）
            dirs = item["dirs"]
            if dirs and dirs[0].is_dir():
                d = dirs[0]
        pages = [{"name": f["name"], "url": f"/artifact/{key}/{f['name']}", "mtime": f["mtime"], "ctime": f["ctime"]} for f in _scan_html(d)]
        artifacts.append({
            "key": key, "name": names.get(key) or name, "icon": icon, "desc": f"{len(item['dirs'])} 个产物目录",
            "status": "ok" if d else "missing",
            "dir": str(d.resolve()) if d else None,
            "pages": pages,
            "added": _added_of(local, key, d),
            "kind": "builtin",
        })
    # 自定义实例（用户基于模板添加，如第二个锦囊目录）：目录必填，独立挂载/独立启动
    for c in _custom_items():
        d = _expand(c["dir"])
        ok = d.is_dir()
        if c["type"] == "static":
            skills.append({
                "key": c["key"], "name": c["name"], "icon": c["icon"], "desc": c["desc"],
                "status": "ok" if ok else "missing",
                "dir": str(d.resolve()) if ok else str(d.resolve()),
                "entry": f"/static/{c['key']}/{c['entry']}" if ok else None,
                "added": _added_of(local, c["key"], d),
                "kind": "custom",
            })
        elif c["type"] == "delegate":
            st = "stopped" if ok else "missing"
            url = None
            with LOCK:
                info = PROCS.get(c["key"])
                if info and info["proc"].poll() is None:
                    st, url = "running", info["url"]
                elif info:
                    st, url = "failed", None
                    PROCS.pop(c["key"], None)
                elif ok and c["key"] in DEAD_KEYS:  # @95 探活死进程记录
                    st = "failed"
            delegates.append({
                "key": c["key"], "name": c["name"], "icon": c["icon"], "desc": c["desc"],
                "status": st, "dir": str(d.resolve()),
                "script_dir": c.get("script_dir") or None,
                "default_port": c["port"], "entry": c["entry"],
                "url": url,
                "login_hint": f"/login?token={TOKEN}" if TOKEN else None,
                "added": _added_of(local, c["key"], d),
                "kind": "custom",
            })
        else:
            pages = [{"name": f["name"], "url": f"/artifact/{c['key']}/{f['name']}", "mtime": f["mtime"], "ctime": f["ctime"]} for f in _scan_html(d)] if ok else []
            artifacts.append({
                "key": c["key"], "name": c["name"], "icon": c["icon"], "desc": c["desc"],
                "status": "ok" if ok else "missing", "dir": str(d.resolve()),
                "pages": pages, "kind": "custom",
                "added": _added_of(local, c["key"], d),
            })
    pd = _pages_dir()
    pages = [{"name": f["name"], "url": f"/pages/{f['name']}", "mtime": f["mtime"], "ctime": f["ctime"]} for f in _scan_html(pd)]
    exts = []
    for i, d in enumerate(_extra_dirs(), 1):
        p = _expand(d)
        exts.append({
            "path": str(p.resolve()),
            "display": _short(p.resolve()),
            "url_base": f"/external-{i}",
            "entry": _entry_for(p.resolve()),
            "pages": [{"name": f["name"], "url": f"/external-{i}/{f['name']}", "mtime": f["mtime"], "ctime": f["ctime"]} for f in _scan_html(p)],
        })
    return {
        "version": VERSION,
        "server_version": VERSION,      # 服务代码版本（与页面 sf-template 版本戳分开，便于确认升级是否生效）
        "code_fp": _CODE_FP,            # @1.3.63 服务代码指纹（sha256 前 8 位）：VERSION 手写易漏 bump，升级后看它确认部署目录代码是否真的更新
        "page_stamp": _page_stamp(),    # 页面模板版本戳（如 launchpad@132），读不到为空串
        "skills": skills,
        "delegates": delegates,
        "artifacts": artifacts,
        "order": dict(local.get("order") or {}),  # 卡片手动排序：{skills:[key…], artifacts:[key…]}（不含已移除卡片 key）
        "pages_dir": {"path": str(pd), "display": "~/forge-pages" if str(pd) == str(Path.home() / "forge-pages") else str(pd), "pages": pages},
        "extra_dirs": exts,
        "hidden": sorted(local.get("hidden") or []),
        "templates": [{"key": k, "name": v["name"], "type": v["type"],
                       "desc": v["desc"], "icon": v["icon"]} for k, v in _TEMPLATES.items()],
        "auth": {"token_set": bool(TOKEN)},
        "recent": _recent_load(),  # @95 最近打开（最近在前，按 url 去重）
        "lan": {"ip": _lan_ip(), "port": CURRENT_PORT} if CURRENT_HOST not in ("127.0.0.1", "localhost") else None,  # @95 局域网共享地址（未开放 0.0.0.0 时为 None）
    }


def _added_of(local: dict, key: str, d, fallback=None) -> str:
    """卡片添加时间：自定义条目自身 added 优先 → local["added"] 表 → 部署目录 mtime 兜底
    （老卡无记录时近似添加时间）；未部署的内置卡用候选目录里第一个存在的目录 mtime（技能包
    安装时间近似）；卡片底部常驻时间戳用（@82）"""
    for c in local.get("custom") or []:
        if c.get("key") == key and c.get("added"):
            return c["added"]
    t = (local.get("added") or {}).get(key)
    if t:
        return t
    cands = []
    if d is not None:
        cands.append(d)
    if fallback:
        cands.extend(fallback)
    for p in cands:
        try:
            pp = _expand(p) if isinstance(p, str) else p
            if pp.is_dir():
                return time.strftime("%Y-%m-%d", time.localtime(pp.stat().st_mtime))
        except OSError:
            continue
    return ""


def _occupied_dirs(exclude_key: str = None) -> dict:
    """已占用目录（resolve 绝对路径）→ 占用者名称；exclude_key 用于改目录时排除自身。
    目录唯一：同一目录不能既是两个卡片/收藏架/自定义目录的部署位置。"""
    used = {}
    svc = _services()
    for group in ("skills", "delegates", "artifacts"):
        for it in svc.get(group) or []:
            if it.get("dir") and it.get("key") != exclude_key:
                used[it["dir"]] = it["name"]
    for e in svc.get("extra_dirs") or []:
        used[e["path"]] = "自定义目录"
    used[svc["pages_dir"]["path"]] = "收藏架托管目录"
    return used


# ── 委派进程管理 ──
def _rotate_log(key: str) -> None:
    """启动前归档上一份日志：<key>.log → <key>.<YYYYMMDD-HHMMSS>.log，
    同 key 归档按文件名排序只留最近 5 份（故障回溯：上一份不再被启动覆盖掉）"""
    lp = LOG_DIR / f"{key}.log"
    if not lp.is_file():
        return
    try:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        dest = LOG_DIR / f"{key}.{stamp}.log"
        n = 1
        while dest.exists():   # 同秒多次启动：加序号避免互相覆盖
            dest = LOG_DIR / f"{key}.{stamp}-{n}.log"
            n += 1
        os.replace(str(lp), str(dest))
    except OSError:
        return
    try:
        olds = sorted(LOG_DIR.glob(f"{key}.*.log"))  # 文件名时间戳天然有序
        for old in olds[:-5]:
            old.unlink()
    except OSError:
        pass


def _log_tail(key: str, limit: int = 400) -> str:
    """读委派日志末尾 limit 字符（启动失败时贴进 error，便于区分「端口冲突」与「缺依赖」）"""
    lp = LOG_DIR / f"{key}.log"
    if not lp.is_file():
        return ""
    try:
        return lp.read_bytes()[-limit:].decode("utf-8", errors="replace").strip()[:limit]
    except OSError:
        return ""


def _fail_load() -> None:
    """启动时载入失败记录：FAIL_REASON 与 DEAD_KEYS 同步（DEAD_KEYS 语义不变：仍是「失败」）"""
    try:
        if not FAIL_FILE.is_file():
            return
        data = json.loads(FAIL_FILE.read_text("utf-8"))
    except Exception:
        return
    if not isinstance(data, dict):
        return
    with FAIL_LOCK:
        for key, val in data.items():
            if not isinstance(val, dict):
                continue
            try:
                ts = float(val.get("ts") or 0)
            except (TypeError, ValueError):
                continue
            FAIL_REASON[key] = {"ts": ts, "reason": str(val.get("reason") or "")[:300]}
            DEAD_KEYS[key] = ts


def _fail_save() -> None:
    """原子写回失败记录（同目录临时文件 + os.replace），任何异常静默（不影响启动主流程）"""
    try:
        FAIL_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = FAIL_FILE.parent / f".{FAIL_FILE.name}.tmp-{os.getpid()}-{threading.get_ident()}"
        tmp.write_text(json.dumps(FAIL_REASON, ensure_ascii=False, indent=2), "utf-8")
        os.replace(str(tmp), str(FAIL_FILE))
    except Exception:
        pass


def _fail_mark(key: str, reason: str) -> None:
    """记一次启动失败并落盘（reason 截 300 字）"""
    with FAIL_LOCK:
        ts = time.time()
        FAIL_REASON[key] = {"ts": ts, "reason": str(reason or "")[:300]}
        DEAD_KEYS[key] = ts
        _fail_save()


def _fail_clear(key: str) -> None:
    """清除失败记录并落盘（启动成功 / 手动停止 / 重新启动成功时调用）"""
    with FAIL_LOCK:
        FAIL_REASON.pop(key, None)
        DEAD_KEYS.pop(key, None)
        _fail_save()


def _start_delegate(key: str) -> dict:
    svc = _services()["delegates"]
    d = next((x for x in svc if x["key"] == key), None)
    if not d or not d["dir"]:
        hint = "可在卡片上 ✎ 改目录指向正确位置" if d else "未找到该卡片"
        return {"ok": False, "error": f"未找到该技能的部署目录（{hint}）"}
    with LOCK:
        if key in PROCS and PROCS[key]["proc"].poll() is None:
            return {"ok": True, "url": PROCS[key]["url"], "already": True}

    # 端口只是「探测时」空闲，真正 bind 由子进程完成，中间存在被抢占的窗口：
    # 日志显示端口冲突就换下一个端口重试（最多 3 次），不再让用户去查「缺依赖」。
    port = _free_port(d["default_port"])
    tail = ""
    fail_msg = ""
    for _ in range(3):
        if not port:
            fail_msg = f"端口 {d['default_port']} 起均被占用"
            break
        ok, conflict, err = _launch_once(key, d, port)
        if ok:
            _fail_clear(key)   # 启动成功 → 清失败记录
            return {"ok": True, "url": f"http://127.0.0.1:{port}/{d['entry']}"}
        if err:                # 明确失败（脚本缺失等）：换端口无意义，直接报
            fail_msg = err
            break
        tail = _log_tail(key, 400) or tail
        if not conflict:
            break
        port = _free_port(port + 1)
    msg = fail_msg or f"{d['name']} 启动失败（缺依赖或端口冲突），可对 AI 说「打开{d['name']}」诊断"
    if tail:
        msg += f"（日志尾部：{tail}）"   # 一眼区分端口冲突 / 缺依赖（超 400 字符已截断）
    _fail_mark(key, msg)   # 失败原因落盘：重启星港后 /api/services 仍能看到 failed_at/last_error
    return {"ok": False, "error": msg}


def _sync_script(key: str, d: dict, data_dir: Path) -> None:
    """数据目录脚本与源（技能包/已安装技能目录）的单向模板同步（1.3.62 起：
    初始化随拷的配套防漂移——技能包修了 bug，数据目录里的旧脚本要能跟上）。
    ① 数据目录缺脚本且源可见 → 拷入补位（星港端自动完成「初始化随拷」，老部署目录一并补齐）
    ② 本地 == 上次同步版（未手改）→ 源变了自动覆盖 + 更新记录
    ③ 本地 != 上次同步版（手改过）→ 保留不动，源更不覆盖
    同步记录 <数据目录>/scripts/.serve-sync.json 只存源 hash，零新依赖；
    源不可见（技能已卸载）或记录读不出时一律不碰本地脚本。"""
    rel = _script_of(key)
    local = data_dir / rel
    src = None
    for base in (d.get("script_dir"), _skill_home(key)):
        if not base:
            continue
        cand = Path(base) / rel
        if cand.is_file():
            src = cand
            break
    if src is None:
        return  # 源不可见：不碰本地脚本（历史遗留/手改都保留）
    try:
        src_bytes = src.read_bytes()
    except OSError:
        return
    if local.is_file() and local.resolve() == src.resolve():
        return  # 同一文件（技能包即数据目录）：无需同步
    src_hash = hashlib.sha256(src_bytes).hexdigest()
    rec_file = local.parent / ".serve-sync.json"
    last = ""
    try:
        if rec_file.is_file():
            last = (json.loads(rec_file.read_text("utf-8")) or {}).get("src_hash", "")
    except Exception:
        last = ""
    if not local.is_file():
        # 补位：老部署目录无脚本 → 拷入并记源 hash
        try:
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(src_bytes)
            rec_file.write_text(json.dumps({"src_hash": src_hash}, ensure_ascii=False), "utf-8")
            print(f"[星港发射台] {key} 服务脚本已随数据目录落盘 → {local}", flush=True)
        except OSError:
            pass
        return
    try:
        local_hash = hashlib.sha256(local.read_bytes()).hexdigest()
    except OSError:
        return
    if last and local_hash != last:
        return  # 手改过：保留用户版本
    if local_hash != src_hash:
        # 未手改（或老目录无同步记录、视作未手改）→ 覆盖同步
        if not last:
            # @1.3.63 老目录无同步记录：无法判定是否手改 → 覆盖前先备份，防历史手改静默丢失
            try:
                shutil.copy2(local, local.with_name(local.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S")))
                print(f"[星港发射台] {key} 无同步记录的旧脚本已备份（{local.name}.bak-*，覆盖前留档）", flush=True)
            except OSError:
                pass
        try:
            local.write_bytes(src_bytes)
            rec_file.write_text(json.dumps({"src_hash": src_hash}, ensure_ascii=False), "utf-8")
            print(f"[星港发射台] {key} 服务脚本已同步至源版本 → {local}", flush=True)
        except OSError:
            pass


def _launch_once(key: str, d: dict, port: int):
    """起一次委派子进程并做就绪探测；返回 (是否就绪, 日志是否显示端口冲突, 失败原因)。
    W2 脚本/数据目录分离：serve.py 的 ROOT 是数据目录（d["dir"]），脚本位置三级解析——
    ① 数据目录内（整包导出「解压即跑」形态）② service.json 所在技能包 ③ 已安装技能目录。
    绝不再把技能代码目录当数据目录起服务（旧行为：页面 404 + 数据分裂两份）。
    启动前先 _sync_script 模板同步：初始化随拷的脚本与源保持「未手改自动同步」。"""
    data_dir = Path(d["dir"])
    _sync_script(key, d, data_dir)
    script = data_dir / _script_of(key)
    if not script.is_file():
        for base in (d.get("script_dir"), _skill_home(key)):
            if not base:
                continue
            cand = Path(base) / _script_of(key)
            if cand.is_file():
                script = cand
                break
    if not script.is_file():
        return (False, False,
                f"找不到服务脚本（数据目录 {data_dir} 与已安装技能目录均无 {_script_of(key)}），"
                f"可对 AI 说「打开{d['name']}」由 AI 代起服务")
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    _rotate_log(key)  # 上一份日志先归档（保留最近 5 份），启动不再把它冲掉
    lf = open(LOG_DIR / f"{key}.log", "wb")  # @95 stdout/stderr 落日志（每次启动新开），失败排障用
    proc = subprocess.Popen(
        [sys.executable, str(script), str(data_dir), str(port), "127.0.0.1"],
        cwd=str(data_dir),
        stdout=lf, stderr=lf,
    )
    lf.close()
    DEAD_KEYS.pop(key, None)  # @95 重新启动即清失败记录
    with LOCK:
        PROCS[key] = {"proc": proc, "port": port, "url": f"http://127.0.0.1:{port}/{d['entry']}"}
    ok = False
    for _ in range(50):  # 就绪探测：最多 5 秒
        if proc.poll() is not None:
            break
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.2)
        try:
            s.connect(("127.0.0.1", port))
            ok = True
            s.close()
            break
        except OSError:
            s.close()
        time.sleep(0.1)
    if ok:
        return True, False, ""
    with LOCK:
        PROCS.pop(key, None)
    tail = (_log_tail(key, 400) or "").lower()
    conflict = any(m in tail for m in ("address already in use", "errno 48", "errno 98", "10048"))
    if proc.poll() is None:
        try:
            proc.terminate()   # 没就绪但进程还活着（卡住）：收拾掉，避免占着端口变孤儿
        except Exception:
            pass
    return False, conflict, ""


def _stop_delegate(key: str) -> dict:
    with LOCK:
        info = PROCS.pop(key, None)
        if info:
            info["proc"].terminate()
    _fail_clear(key)   # 手动停止 → 清失败记录（用户主动停的不算「启动失败」）
    return {"ok": True}


def _shutdown_delegates():
    with LOCK:
        for key, info in list(PROCS.items()):
            try:
                info["proc"].terminate()
            except Exception:
                pass
        PROCS.clear()


# ── @95 委派探活：后台线程每 30s 对运行中的委派做 TCP 探活 ──
# 修「假运行」：进程活着但 HTTP 服务已挂（serve.py 内部崩溃/端口被外占）时，卡片一直显示
# 「运行中」点开才 404。探活发现服务无响应 → 杀僵死进程、记 DEAD_KEYS（下次 /api/services
# 显示「启动失败」+ 日志按钮）；进程已退出（外部 kill/崩溃）同步清理。
def _tcp_alive(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _watchdog_loop():
    while True:
        time.sleep(30)
        # 锁内只取快照：TCP 探测每个最多 0.5s，持锁做探测会把启停请求一起堵住
        with LOCK:
            snap = [(key, info, info.get("port", 0)) for key, info in PROCS.items()]
        dead = []   # (key, info, port, 进程已退出?)
        for key, info, port in snap:
            if info["proc"].poll() is not None:
                dead.append((key, info, port, True))
            elif not _tcp_alive(port):
                dead.append((key, info, port, False))
        if not dead:
            continue
        with LOCK:
            for key, info, port, exited in dead:
                cur = PROCS.get(key)
                if cur is None or cur is not info or cur.get("port", 0) != port:
                    continue   # 二次确认：探测期间该 key 已被重启/替换 → 不动新进程
                if not exited:
                    try:
                        info["proc"].terminate()
                    except Exception:
                        pass
                PROCS.pop(key, None)
                DEAD_KEYS[key] = time.time()


def _recent_load() -> list:
    try:
        if RECENT_JSON.is_file():
            items = json.loads(RECENT_JSON.read_text("utf-8"))
            return items if isinstance(items, list) else []
    except Exception:
        pass
    return []


def _recent_save(items: list) -> None:
    # @1.3.63 原子写（临时文件 + os.replace），与 _save_local 同纪律：并发读不会读到半截 JSON
    try:
        RECENT_JSON.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(items, ensure_ascii=False, indent=2)
        tmp = RECENT_JSON.parent / f".{RECENT_JSON.name}.tmp-{os.getpid()}-{threading.get_ident()}"
        tmp.write_text(payload, "utf-8")
        os.replace(str(tmp), str(RECENT_JSON))
    except Exception:
        pass


def _recent_add(name: str, label: str, url: str) -> None:
    """@95 最近打开记录：按 url 去重置顶，最多 RECENT_KEEP 条；独立轻量文件、无备份池（高频写不污染配置备份）"""
    items = [it for it in _recent_load() if it.get("url") != url]
    items.insert(0, {"name": name, "label": label, "url": url, "t": time.strftime("%m-%d %H:%M")})
    _recent_save(items[:RECENT_KEEP])


# ── HTTP 处理 ──
class Handler(BaseHTTPRequestHandler):
    server_version = f"Launchpad/{VERSION}"

    def log_message(self, fmt, *args):
        pass

    def _send_bytes(self, code, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code, obj):
        self._send_bytes(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                         "application/json; charset=utf-8")

    def _err(self, code, msg):
        self._send_json(code, {"ok": False, "error": msg})

    def _auth_ok(self) -> bool:
        if not TOKEN:
            return True
        # Cookie 通道用 SimpleCookie 解析后全等比较（子串匹配会让 dock_auth=abc 命中 dock_auth=abcd）
        try:
            jar = SimpleCookie()
            jar.load(self.headers.get("Cookie") or "")
            morsel = jar.get("dock_auth")
            if morsel is not None and morsel.value == TOKEN:
                return True
        except Exception:
            pass
        if self.headers.get("X-Dock-Token") == TOKEN:
            return True
        q = parse_qs(urlparse(self.path).query)
        if q.get("token", [""])[0] == TOKEN:
            return True
        return False

    # ── 写请求防护：Content-Type + Host/Origin 白名单（防跨站表单提交与 DNS rebinding）──
    def _guard_write(self, rel: str) -> bool:
        """do_POST / do_PUT 在鉴权之前调用；返回 False 表示已回错误响应、调用方直接 return。
        例外：rel == "login" 跳过 Content-Type 检查（登录页可用普通表单/JSON）"""
        ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if rel != "login" and not ctype.startswith("application/json"):
            self._err(400, "请求体需为 application/json")
            return False
        allowed = _allowed_hosts()   # 本机回环 + 全部 IPv4 地址（VPN/多网卡场景不误伤）
        host = _host_of(self.headers.get("Host") or "")
        if host not in allowed:
            port = self.server.server_address[1]
            self._err(403, f"非法 Host：仅本机地址可用（如 http://127.0.0.1:{port}）")
            return False
        origin = self.headers.get("Origin")
        if origin is not None:   # 无 Origin（curl / 桌面启动器）放行
            if _host_of(origin) not in allowed:
                self._err(403, "非法 Origin：仅本机页面可写")
                return False
        return True

    # ── 文件服务：把 /static/<key>/<rel> 等前缀解析到真实目录，防穿越 ──
    def _serve_file(self, root: Path, rel: str):
        p = (root / rel).resolve()
        if root.resolve() not in p.parents and p != root.resolve():
            self._err(403, "越界路径")
            return
        if not p.is_file():
            self._err(404, "文件不存在")
            return
        # @90 静态文件带 no-cache：星港托管的页面常被技能升级更新，浏览器启发式缓存会卡旧版
        #（曾导致用户看到旧版页面报「滚动行为没改」）；no-cache 每次条件验证，文件变即换新。
        # 加弱 ETag + Last-Modified：条件命中直接 304（不再全量重传几十个资源）
        try:
            st = p.stat()
        except OSError:
            self._err(404, "文件不存在")
            return
        etag = f'W/"{st.st_mtime_ns}-{st.st_size}"'
        headers = {"Cache-Control": "no-cache", "ETag": etag,
                   "Last-Modified": formatdate(st.st_mtime, usegmt=True)}
        if (self.headers.get("If-None-Match") or "").strip() == etag:
            self.send_response(304)
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            return
        self._send_bytes(200, p.read_bytes(), MIME.get(p.suffix, "application/octet-stream"), headers)

    def _resolve_mount(self, rel: str):
        """返回 (root, sub) 或 None。挂载表：/static/<key> /artifact/<key> /pages /external-N"""
        parts = rel.split("/")
        local = _load_local()
        if rel.startswith("static/") and len(parts) >= 2:
            if parts[1] not in _hidden_set():
                for key, name, entry, desc, icon in STATIC:
                    if parts[1] == key:
                        d = _pick_dir(entry, local, key)
                        return (d, "/".join(parts[2:])) if d else (None, None)
            for c in _custom_items():
                if c["type"] == "static" and parts[1] == c["key"]:
                    d = _expand(c["dir"])
                    return (d, "/".join(parts[2:])) if d.is_dir() else (None, None)
            return (None, None)
        if rel.startswith("artifact/") and len(parts) >= 2:
            if parts[1] not in _hidden_set():
                # @1.3.28：动态扫描产物类 skill
                for item in _scan_artifact_skills():
                    if parts[1] == item["key"]:
                        d = None
                        if local.get("skills", {}).get(item["key"]):
                            p = _expand(local["skills"][item["key"]])
                            if p.is_dir():
                                d = p
                        if d is None:
                            dirs = item["dirs"]
                            if dirs and dirs[0].is_dir():
                                d = dirs[0]
                        return (d, "/".join(parts[2:])) if d else (None, None)
            for c in _custom_items():
                if c["type"] == "artifact" and parts[1] == c["key"]:
                    d = _expand(c["dir"])
                    return (d, "/".join(parts[2:])) if d.is_dir() else (None, None)
            return (None, None)
        if rel.startswith("pages/"):
            return _pages_dir(), rel[len("pages/"):]
        if rel.startswith("external-"):
            idx = int(parts[0][9:]) - 1
            dirs = _extra_dirs()
            if 0 <= idx < len(dirs):
                return _expand(dirs[idx]), "/".join(parts[1:])
            return (None, None)
        return (None, None)

    # ── GET ──
    def do_GET(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if rel == "login":
            self._do_login()
            return
        if rel == "favicon.ico":
            # 浏览器标签站点图标：圆形太空渐变背景 + 页面同款火箭（@1.3.74 去星星改火箭，与桌面图标同源）
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                   '<defs>'
                   '<linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#14305e"/><stop offset=".55" stop-color="#0c2148"/><stop offset="1" stop-color="#0a1929"/></linearGradient>'
                   '<linearGradient id="bd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eaf6ff"/><stop offset="1" stop-color="#0ea5e9"/></linearGradient>'
                   '<linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#38bdf8"/><stop offset=".55" stop-color="#0ea5e9"/><stop offset="1" stop-color="#38bdf8" stop-opacity="0"/></linearGradient>'
                   '</defs>'
                   '<circle cx="50" cy="50" r="46" fill="url(#b)"/>'
                   '<circle cx="50" cy="50" r="46" fill="none" stroke="#38bdf8" stroke-opacity=".4" stroke-width="2"/>'
                   '<circle cx="30" cy="30" r="2.4" fill="#f7d9a0" opacity=".95"/>'
                   '<circle cx="70" cy="38" r="1.6" fill="#e3f0ff" opacity=".6"/>'
                   '<circle cx="72" cy="62" r="2" fill="#38bdf8" opacity=".75"/>'
                   '<g transform="translate(50 50) scale(1.1) translate(-32 -32)">'
                   '<path d="M25.5 33.5 L18.5 43.5 L26 41.5 Z" fill="#0ea5e9"/>'
                   '<path d="M38.5 33.5 L45.5 43.5 L38 41.5 Z" fill="#0ea5e9"/>'
                   '<path d="M32 7.5 C35.6 13.5 37.6 20.5 37.6 28.5 L37.6 42 L26.4 42 L26.4 28.5 C26.4 20.5 28.4 13.5 32 7.5 Z" fill="url(#bd)"/>'
                   '<path d="M32 7.5 C35.6 13.5 37.6 20.5 37.6 28.5 C37.3 23 35.7 17.5 33.4 12.8 Z" fill="#e3f0ff" opacity=".3"/>'
                   '<circle cx="32" cy="27.2" r="3.1" fill="#0a1929" stroke="#f7d9a0" stroke-width="1.5"/>'
                   '<circle cx="31" cy="26.3" r=".9" fill="#f7d9a0" opacity=".85"/>'
                   '<path d="M23.5 42 C26 50 29.3 55 32 59.5 C34.7 55 38 50 40.5 42 Q32 45.6 23.5 42 Z" fill="url(#fl)"/>'
                   '<path d="M27.2 42 C28.8 46.8 30.4 50.4 32 53.6 C33.6 50.4 35.2 46.8 36.8 42 Q32 44.4 27.2 42 Z" fill="#f7d9a0"/>'
                   '</g></svg>').encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Cache-Control", "max-age=3600")
            self.send_header("Content-Length", str(len(svg)))
            self.end_headers()
            self.wfile.write(svg)
            return
        if not self._auth_ok():
            self._err(401, "未授权：请在页面输入令牌，或访问 /login?token=<你的令牌>")
            return
        if rel == "" or rel == "launch.html":
            dash = _dashboard()
            self._serve_file(dash.parent, dash.name)
            return
        if rel == "dashboard.html":
            # 旧名兼容：301 到新页名
            self.send_response(301)
            self.send_header("Location", "/launch.html")
            self.end_headers()
            return
        if rel == "api/services":
            self._send_json(200, _services())
            return
        if rel == "api/recommended":
            # @1.3.29：推荐未安装的 skill
            self._send_json(200, {"recommended": _recommended_uninstalled()})
            return
        if rel == "api/page-upgrade":
            # @1.3.67：页面升级检测（版本/改动/升级内容/提示词）；执行升级走 do_POST
            self._send_json(200, _page_upgrade_info())
            return
        if rel.startswith("screenshot/"):
            # skill 截图静态服务：docs/images 在技能包根（不在 launchpad/ 子目录），逐级候选
            fname = rel.split("/", 1)[1]
            if "/" in fname or ".." in fname:
                self._err(400, "截图名不合法")
                return
            cands = [
                DEPLOY_DIR / "docs" / "images" / fname,
                SKILL_DIR.parent / "docs" / "images" / fname,   # 标准布局：<包根>/docs/images
                SKILL_DIR / "docs" / "images" / fname,          # 旧布局兼容
            ]
            sd = _load_local().get("skill_dir")
            if sd:
                cands.append(_expand(str(sd)).parent / "docs" / "images" / fname)
            for shot in cands:
                if shot.is_file():
                    self._serve_file(shot.parent, shot.name)
                    return
            self._err(404, f"截图不存在：{fname}")
            return
        if rel == "api/backup":
            # 配置导出：launchpad.local.json 快照下载（多实例/换机器迁移用）
            snap = {
                "format": "starport-config", "version": 1,
                "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "config": _load_local(),
            }
            payload = json.dumps(snap, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition",
                             f"attachment; filename=\"starport-backup-{time.strftime('%Y%m%d-%H%M%S')}.json\"")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if rel == "api/backup/list":
            # @88 备份清单：backup/ 下 launchpad.local.json.* 按文件名时间戳倒序（新在前），附内容摘要
            # @91 最新一份标 current（前端「当前备份」组），其余进「以往历史备份」组；文件名时间戳带毫秒后缀解析
            # @修复：之前按 f.stat().st_mtime 排序，但 shutil.copy2 保留原 mtime，导致排序混乱；改为按文件名时间戳排序
            backup = DEPLOY_DIR / "backup"
            items = []
            files = sorted(backup.glob(f"{LOCAL_JSON.name}.*"),
                           key=_bts_key, reverse=True)
            for i, f in enumerate(files):
                try:
                    data = json.loads(f.read_text("utf-8"))
                except Exception:
                    data = {}
                skills = dict(data.get("skills") or {})
                customs = list(data.get("custom") or [])
                extra = list(data.get("extra_dirs") or [])
                ts_part = f.name.rsplit(".", 1)[-1]
                sec_part = ts_part.rsplit("-", 1)[0] if "-" in ts_part else ts_part  # @91 剥离毫秒后缀
                try:
                    tm = time.strptime(sec_part, "%Y%m%d-%H%M%S")
                    tstr = time.strftime("%Y-%m-%d %H:%M:%S", tm)
                except Exception:
                    tstr = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(f.stat().st_mtime))
                items.append({
                    "name": f.name,
                    "time": tstr,
                    "size": f.stat().st_size,
                    "summary": f"技能 {len(skills)} · 自定义实例 {len(customs)} · 自定义目录 {len(extra)}",
                    "current": i == 0,  # @91 最新一份即最近存档
                })
            self._send_json(200, {"ok": True, "list": items})
            return
        if rel == "api/open-pages":
            pd = _pages_dir()
            pd.mkdir(parents=True, exist_ok=True)
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(pd)])
            elif os.name == "nt":
                subprocess.Popen(["explorer", str(pd)])
            else:
                subprocess.Popen(["xdg-open", str(pd)])
            self._send_json(200, {"ok": True})
            return
        if rel.startswith("api/delegate-log/"):
            # @95 委派服务日志：启动失败的排障入口（stdout/stderr 全部落 logs/<key>.log）
            key = rel[len("api/delegate-log/"):].strip()
            allowed = _delegate_keys() | {c.get("key") for c in _custom_items()}
            if not key or key not in allowed:
                self._err(404, "未找到该委派卡片")
                return
            lp = LOG_DIR / f"{key}.log"
            text = ""
            running = False
            with LOCK:
                info = PROCS.get(key)
                running = bool(info and info["proc"].poll() is None)
            if lp.is_file():
                try:
                    raw = lp.read_bytes()
                    text = raw[-65536:].decode("utf-8", errors="replace")  # 尾部 64KB
                except Exception:
                    text = "（日志读取失败）"
            self._send_json(200, {"ok": True, "key": key, "log": text, "running": running})
            return
        if rel == "api/logs":
            # 委派日志接口：?key=<key>&tail=<N>（默认 40 行，夹在 1..200），附归档日志清单
            q = parse_qs(urlparse(self.path).query)
            key = (q.get("key", [""])[0] or "").strip()
            if key not in _delegate_keys():
                self._err(404, "未找到该委派卡片")
                return
            try:
                tail = int(q.get("tail", ["40"])[0] or 40)
            except (TypeError, ValueError):
                tail = 40
            tail = max(1, min(200, tail))
            lp = LOG_DIR / f"{key}.log"
            log = ""
            if lp.is_file():
                try:
                    log = "\n".join(lp.read_text("utf-8", errors="replace").splitlines()[-tail:])
                except OSError:
                    log = ""
            archives = []
            try:
                files = sorted(LOG_DIR.glob(f"{key}.*.log"),
                               key=lambda f: f.stat().st_mtime, reverse=True)
                archives = [f.name for f in files[:5]]
            except OSError:
                archives = []
            self._send_json(200, {"ok": True, "key": key, "path": str(lp.resolve()),
                                  "log": log, "archives": archives})
            return
        if rel == "api/backup-all":
            # @95 全量备份：配置 + 全部托管目录的 data/** 与 backup/*.json 打包 zip 下载
            # @1.3.63 截断不再静默：超 BACKUP_MAX_FILES 时 zip 内附 _INCOMPLETE_BACKUP.txt + 响应头 X-Truncated: 1
            buf = io.BytesIO()
            svc = _services()
            seen = set()
            total_files = 0
            truncated = False

            def _pack(root_str, prefix):
                nonlocal total_files, truncated
                rp = Path(root_str).resolve()
                if rp in seen or not rp.is_dir():
                    return
                seen.add(rp)
                for sub in ("data", "backup"):
                    d = rp / sub
                    if not d.is_dir():
                        continue
                    for f in d.rglob("*"):
                        if not f.is_file():
                            continue
                        if total_files >= BACKUP_MAX_FILES:
                            truncated = True
                            continue
                        rel = f.relative_to(rp)
                        z.write(f, f"{prefix}/{rel}")
                        total_files += 1
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                if LOCAL_JSON.is_file():
                    z.write(LOCAL_JSON, "config/launchpad.local.json")
                    total_files += 1
                for s in svc["skills"]:
                    if s.get("dir"):
                        _pack(s["dir"], "skills/" + s["key"])
                for d in svc["delegates"]:
                    if d.get("dir"):
                        _pack(d["dir"], "delegates/" + d["key"])
                for a in svc["artifacts"]:
                    if a.get("dir"):
                        _pack(a["dir"], "artifacts/" + a["key"])
                _pack(svc["pages_dir"]["path"], "pages")
                for e in svc["extra_dirs"]:
                    _pack(e["path"], "ext/" + Path(e["path"]).name)
                if truncated:
                    # @1.3.63 必须在 zip 关闭前写入（writestr 在 with 块外会 ValueError：archive already closed）
                    z.writestr("_INCOMPLETE_BACKUP.txt",
                               f"此备份不完整：文件总数超过 {BACKUP_MAX_FILES} 个上限，部分文件被跳过。\n"
                               "请精简托管目录（或分批迁移）后重新备份。\n")
            data = buf.getvalue()
            fname = f"starport-backup-{time.strftime('%Y%m%d-%H%M%S')}.zip"
            extra = {"Content-Disposition": f'attachment; filename="{fname}"'}
            if truncated:
                extra["X-Truncated"] = "1"
            self._send_bytes(200, data, "application/zip", extra)
            return
        if rel == "api/browsers":
            avail = _detect_browsers()
            local = _load_local()
            configured = "browsers" in local
            order = local.get("browsers") or []
            if not configured:
                # 从未配置过顺序：自动收录全部已装浏览器（探测表顺序即 Chrome 优先），
                # 与发射默认尝试顺序一致，页面直接展示完整列表无需手动「＋ 加入」；
                # 保存过一次后（含故意清空）即尊重用户手动配置，不再自动收录
                order = [b["id"] for b in avail]
            self._send_json(200, {"available": avail, "order": order, "configured": configured})
            return
        if rel == "api/card-browsers":
            # 卡片级专用浏览器映射（{卡片 key: 浏览器 id}），页面渲染卡片徽标用
            self._send_json(200, {"mapping": _load_local().get("card_browsers") or {}})
            return
        if rel.startswith("api/"):
            # 未知 /api 路径或方法不支持：明确报接口不存在，别落到静态挂载解析（会误报「技能未安装」）
            self._err(404, "未知接口或不支持该请求方法")
            return
        root, sub = self._resolve_mount(rel)
        if root is None and sub is None and not rel.startswith("api/"):
            self._err(404, "未找到该挂载路径")
            return
        if root is None:
            self._err(404, "该技能未安装（部署目录未找到），可对 AI 说「装XX」先初始化")
            return
        self._serve_file(root, sub)

    # ── 登录：GET 302 跳转 / POST JSON {token} ──
    def _do_login(self):
        token = None
        if self.command == "GET":
            q = parse_qs(urlparse(self.path).query)
            token = q.get("token", [""])[0]
        else:
            length = int(self.headers.get("Content-Length", 0) or 0)
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                token = body.get("token", "")
            except Exception:
                token = None
        if not TOKEN:
            self._login_ok()
            return
        if token != TOKEN:
            self._err(401, "令牌错误")
            return
        self._login_ok()

    def _login_ok(self):
        if self.command == "GET":
            self.send_response(302)
            self.send_header("Set-Cookie", f"dock_auth={TOKEN}; Path=/; SameSite=Lax")
            self.send_header("Location", "/launch.html")
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Set-Cookie", f"dock_auth={TOKEN}; Path=/; SameSite=Lax")
            self.send_header("Content-Type", "application/json; charset=utf-8")
            body = b'{"ok": true}'
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    # ── PUT：写回 data/*.json（写前备份 backup/，滚动留 BK_KEEP 份）──
    def do_PUT(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if not self._guard_write(rel):   # 写防护先于鉴权：Content-Type / Host / Origin
            return
        if not self._auth_ok():
            self._err(401, "未授权：请先登录")
            return
        root, sub = self._resolve_mount(rel)
        if root is None or not sub:
            self._err(404, "未找到该挂载路径")
            return
        parts = sub.split("/")
        if "data" not in parts or not sub.endswith(".json"):
            self._err(405, "仅允许 PUT 写回 data/*.json")
            return
        p = (root / sub).resolve()
        if root.resolve() not in p.parents and p != root.resolve():
            self._err(403, "越界路径")
            return
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            json.loads(raw.decode("utf-8"))
        except Exception as e:
            self._err(400, f"JSON 校验失败：{e}")
            return
        # 写前备份
        if p.exists():
            backup = root / "backup"
            backup.mkdir(parents=True, exist_ok=True)
            ts = time.strftime("%Y%m%d-%H%M%S") + "-%03d" % (time.time() * 1000 % 1000)  # @91 毫秒后缀防同秒覆盖
            shutil.copy2(p, backup / f"{p.name}.{ts}")
            # 滚动：同名只留最近 BK_KEEP 份（@91 3→10，与配置备份池一致）
            # @1.3.63 排序改文件名时间戳（copy2 保留 mtime，st_mtime 排序会错乱）
            olds = sorted(backup.glob(f"{p.name}.*"), key=_bts_key)
            for old in olds[:-BK_KEEP]:
                old.unlink(missing_ok=True)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        self._send_json(200, {"ok": True})

    # ── POST：登录 / 委派启停 / 目录增删 ──
    def do_POST(self):
        rel = unquote(self.path.lstrip("/").split("?")[0])
        if rel == "login":
            self._do_login()
            return
        if not self._guard_write(rel):   # 写防护先于鉴权：Content-Type / Host / Origin
            return
        if not self._auth_ok():
            self._err(401, "未授权：请先登录")
            return
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b""
        body = {}
        try:
            if raw:
                body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._err(400, "请求体需为 JSON")
            return
        if rel == "api/page-upgrade":
            # @1.3.67：按确认升级（页面横幅「立即升级」）——备份旧页后换新版模板
            p = _dashboard()
            _sync_template_page(p, quiet=False, force=True)
            self._send_json(200, {"ok": True, "current": _page_ver(p)})
            return
        if rel.startswith("api/start/"):
            key = rel[len("api/start/"):]
            res = _start_delegate(key)
            self._send_json(200 if res.get("ok") else 500, res)   # @1.3.63 失败为 500（启动失败），不再借 404（资源不存在）
            return
        if rel.startswith("api/stop/"):
            key = rel[len("api/stop/"):]
            self._send_json(200, _stop_delegate(key))
            return
        if rel == "api/dirs":
            path = (body.get("path") or "").strip()
            if not path:
                self._err(400, "请提供目录路径")
                return
            p = _expand(path).resolve()
            if not p.is_dir():
                self._err(404, "目录不存在")
                return
            # 重复检测：任一已有目录 resolve 后等于新目录才算重复（旧逻辑在空列表时误判恒重复，导致第一个目录永远加不进）
            with CONFIG_LOCK:   # 读 → 改 → 写 全程互斥（并发连点不会互相覆盖）
                local = _load_local()
                if any(_expand(str(d)).resolve() == p for d in (local.get("extra_dirs") or []) if d):
                    self._err(409, "该目录已在列表中")
                    return
                dirs = list(local.get("extra_dirs") or [])
                dirs.append(str(p))
                local["extra_dirs"] = dirs
                _save_local(local)
            self._send_json(200, {"ok": True})
            return
        if rel == "api/dirs/remove":
            path = (body.get("path") or "").strip()
            with CONFIG_LOCK:
                local = _load_local()
                dirs = [d for d in local.get("extra_dirs", []) if _expand(d).resolve() != _expand(path).resolve()]
                local["extra_dirs"] = dirs
                _save_local(local)
            self._send_json(200, {"ok": True})
            return
        if rel == "api/pages-put":
            # 拖放上传：页面内把 html/整个前端工程目录拖到收藏架区 → 前端递归读文件 POST 到这里 → 写入托管目录
            # @95 支持子目录相对路径（文件夹拖放）与静态资源白名单（css/js/图片等），二进制走 base64
            name = (body.get("name") or "").strip()
            content = body.get("content") or ""
            encoding = (body.get("encoding") or "").strip()
            if not name or not content:
                self._err(400, "请提供文件名与内容")
                return
            parts = name.replace("\\", "/").split("/")
            if any(not p or p == ".." or p.startswith(".") for p in parts):
                self._err(400, "文件名不合法（不允许路径穿越与隐藏文件）")
                return
            ext = os.path.splitext(parts[-1])[1].lower()
            _PAGE_EXTS = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".map", ".txt", ".md",
                          ".xml", ".csv", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
                          ".woff", ".woff2", ".ttf", ".mp4", ".webm", ".mp3", ".pdf", ".webmanifest",
                          ".wasm", ".zip"}
            if ext not in _PAGE_EXTS:
                self._err(400, f"不支持 {ext or '无扩展名'} 文件类型")
                return
            if encoding == "base64":
                try:
                    data = base64.b64decode(content)
                except Exception:
                    self._err(400, "base64 内容解析失败")
                    return
            else:
                data = content.encode("utf-8")
            if len(data) > 8 * 1024 * 1024:
                self._err(413, "文件过大（超过 8MB）")
                return
            pd = _pages_dir()
            pd.mkdir(parents=True, exist_ok=True)
            dest = pd.joinpath(*parts)
            existed = dest.exists()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            self._send_json(200, {"ok": True, "existed": existed})
            return
        if rel == "api/pages-dir":
            # 更换收藏架托管目录：校验存在且为目录 → 写 launchpad.local.json →
            # 状态文件迁移（旧位置清理、新位置写入当前运行状态，保持检测协议不断）
            path = (body.get("path") or "").strip()
            if not path:
                self._err(400, "请提供目录路径")
                return
            p = _expand(path).resolve()
            if not p.is_dir():
                self._err(404, "目录不存在")
                return
            with CONFIG_LOCK:   # @1.3.63 清旧状态 + 写配置 全程互斥
                _clear_state()  # 先清旧位置状态文件（此时配置未变，路径指向旧目录）
                local = _load_local()
                local["pages_dir"] = str(p)
                _save_local(local)
            if CURRENT_PORT:
                _write_state(CURRENT_PORT, CURRENT_HOST)  # 新位置写入当前运行状态
            display = "~/forge-pages" if p == Path.home() / "forge-pages" else str(p)
            self._send_json(200, {"ok": True, "path": str(p), "display": display})
            return
        if rel == "api/ext-entry":
            # 自定义目录入口页配置：{path, entry}——entry 为该目录内相对路径（可带子目录），
            # 空 entry = 清除配置恢复自动默认（根 index.html 或列表第一个）
            path = (body.get("path") or "").strip()
            entry = (body.get("entry") or "").strip()
            if not path:
                self._err(400, "请提供目录路径")
                return
            p = _expand(path).resolve()
            if entry:
                if entry.startswith(("/", "\\", ".")) or ".." in entry.replace("\\", "/").split("/"):
                    self._err(400, "入口需为目录内相对路径")
                    return
                if not (p / entry).is_file():
                    self._err(404, "入口文件不存在（目录内相对路径）")
                    return
            def _mut(cfg):
                if not any(_expand(str(d)).resolve() == p for d in (cfg.get("extra_dirs") or []) if d):
                    return "not-found"
                et = dict(cfg.get("ext_entry") or {})
                if entry:
                    et[str(p)] = entry
                else:
                    et.pop(str(p), None)
                if et:
                    cfg["ext_entry"] = et
                else:
                    cfg.pop("ext_entry", None)
                return "ok"
            st = _mutate_local(_mut)   # @1.3.63 读 → 改 → 写 全程互斥
            if st == "not-found":
                self._err(404, "目录未在自定义目录列表中")
                return
            self._send_json(200, {"ok": True})
            return
        if rel == "api/browsers":
            order = (body.get("order") or []) if isinstance(body, dict) else []
            if not isinstance(order, list) or any(not isinstance(x, str) for x in order):
                self._err(400, "order 需为浏览器 id 数组")
                return
            with CONFIG_LOCK:   # 保存浏览器顺序：读 → 改 → 写 全程互斥
                local = _load_local()
                local["browsers"] = order
                _save_local(local)
            self._send_json(200, {"ok": True, "order": order})
            return
        if rel == "api/card-browsers":
            # 卡片级专用浏览器：{name: 卡片 key, browser: 浏览器 id}；browser 为空 = 恢复跟随全局默认
            name = (body.get("name") or "").strip() if isinstance(body, dict) else ""
            browser = (body.get("browser") or "").strip() if isinstance(body, dict) else ""
            if not name:
                self._err(400, "请提供卡片 key")
                return
            def _mut(cfg):
                mapping = dict(cfg.get("card_browsers") or {})
                if browser:
                    mapping[name] = browser
                else:
                    mapping.pop(name, None)
                if mapping:
                    cfg["card_browsers"] = mapping
                else:
                    cfg.pop("card_browsers", None)
                return mapping
            mapping = _mutate_local(_mut)   # @1.3.63 读 → 改 → 写 全程互斥
            self._send_json(200, {"ok": True, "mapping": mapping})
            return
        if rel == "api/open-url":
            url = _safe_open_target((body.get("url") or "").strip() if isinstance(body, dict) else "")
            if not url:
                self._err(400, "仅支持打开本机页面（/ 开头的相对路径或 127.0.0.1/localhost 地址）")
                return
            name = (body.get("name") or "").strip() if isinstance(body, dict) else ""
            label = (body.get("label") or name or "").strip() if isinstance(body, dict) else ""  # @95 最近打开展示名
            preferred = _load_local().get("card_browsers", {}).get(name, "") if name else ""
            opened = _open_url(url, preferred)
            if opened:
                _recent_add(name, label, url)  # @95 打开成功记最近
            self._send_json(200, {
                "ok": bool(opened),
                "url": url,
                "error": "" if opened else "未找到可用浏览器，链接已复制，可粘贴到任意浏览器打开",
            })
            return
        if rel == "api/recent-del":
            # @95 最近打开移除：{url} 删单条 / {all:true} 清空
            if body.get("all"):
                _recent_save([])
            else:
                url = (body.get("url") or "").strip()
                _recent_save([it for it in _recent_load() if it.get("url") != url])
            self._send_json(200, {"ok": True})
            return
        if rel == "api/items":
            # 添加自定义实例：基于模板（如第二个锦囊目录），目录必填且全局唯一
            base = (body.get("base") or "").strip()
            if base not in _TEMPLATES:
                self._err(400, "模板不存在")
                return
            dir_raw = (body.get("dir") or "").strip()
            if not dir_raw:
                self._err(400, "请提供目录路径")
                return
            p = _expand(dir_raw).resolve()
            if not p.is_dir():
                self._err(404, "目录不存在")
                return
            occupied = _occupied_dirs()
            if str(p) in occupied:
                self._err(409, f"该目录已被 {occupied[str(p)]} 使用，一个目录只能对应一张卡片")
                return
            name = (body.get("name") or "").strip()[:30]
            desc = (body.get("desc") or "").strip()[:80]
            def _mut(cfg):
                custom = cfg.get("custom") or []
                used = {c.get("key") for c in custom} | set(_TEMPLATES)
                n = 2
                while f"{base}-{n}" in used:
                    n += 1
                item = {"key": f"{base}-{n}", "base": base, "dir": str(p),
                        "added": time.strftime("%Y-%m-%d %H:%M")}
                if name:
                    item["name"] = name
                if desc:
                    item["desc"] = desc
                custom.append(item)
                cfg["custom"] = custom
                return item
            item = _mutate_local(_mut)   # @1.3.63 读 → 改 → 写 全程互斥（并发添加不撞 key）
            self._send_json(200, {"ok": True, "item": item})
            return
        if rel == "api/items/dir":
            key = (body.get("key") or "").strip()
            path = (body.get("path") or "").strip()
            if not key or not path:
                self._err(400, "缺少 key/path")
                return
            p = _expand(path).resolve()
            if not p.is_dir():
                self._err(404, "目录不存在")
                return
            occupied = _occupied_dirs(exclude_key=key)
            if str(p) in occupied:
                self._err(409, f"该目录已被 {occupied[str(p)]} 使用，一个目录只能对应一张卡片")
                return
            with CONFIG_LOCK:   # 改目录：读 → 改 → 写 全程互斥
                local = _load_local()
                if key in _TEMPLATES:
                    local.setdefault("skills", {})[key] = str(p)
                    local.setdefault("added", {})
                    if not local["added"].get(key):
                        local["added"][key] = time.strftime("%Y-%m-%d %H:%M")
                    _save_local(local)
                    self._send_json(200, {"ok": True})
                    return
                for c in local.get("custom") or []:
                    if c.get("key") == key:
                        c["dir"] = str(p)
                        c.setdefault("added", time.strftime("%Y-%m-%d %H:%M"))
                        _save_local(local)
                        self._send_json(200, {"ok": True})
                        return
            self._err(404, "未找到该卡片")
            return
        if rel == "api/items/name":
            # 改名：key 是唯一 ID，名字只是展示用（内置项存 local.json names 覆盖，自定义项写 custom[].name）
            key = (body.get("key") or "").strip()
            name = (body.get("name") or "").strip()[:30]
            if not key:
                self._err(400, "缺少 key")
                return
            with CONFIG_LOCK:   # 改名：读 → 改 → 写 全程互斥
                local = _load_local()
                if key in _TEMPLATES:
                    names = dict(local.get("names") or {})
                    if name:
                        names[key] = name
                    else:
                        names.pop(key, None)
                    local["names"] = names
                    _save_local(local)
                    self._send_json(200, {"ok": True, "name": name or _TEMPLATES[key]["name"]})
                    return
                for c in local.get("custom") or []:
                    if c.get("key") == key:
                        if name:
                            c["name"] = name
                        else:
                            c.pop("name", None)
                        _save_local(local)
                        self._send_json(200, {"ok": True, "name": name or _TEMPLATES.get(c["base"], {}).get("name", key)})
                        return
            self._err(404, "未找到该卡片")
            return
        if rel == "api/order":
            # 卡片手动排序：{group: skills|artifacts, order: [key…]} → 写 local.json order 字段；
            # skills 组 = 技能台全部卡片（静态技能 + 委派服务，含自定义实例）；只保留当前存在的 key
            group = (body.get("group") or "").strip() if isinstance(body, dict) else ""
            order = (body.get("order") or []) if isinstance(body, dict) else []
            if group not in ("skills", "artifacts"):
                self._err(400, "group 需为 skills/artifacts")
                return
            if not isinstance(order, list) or any(not isinstance(x, str) for x in order):
                self._err(400, "order 需为卡片 key 数组")
                return
            svc = _services()
            if group == "skills":
                known = {it["key"] for it in svc["skills"] + svc["delegates"]}
            else:
                known = {it["key"] for it in svc["artifacts"]}
            order = [k for k in order if k in known]
            with CONFIG_LOCK:   # 排序：读 → 改 → 写 全程互斥
                local = _load_local()
                o = dict(local.get("order") or {})
                o[group] = order
                local["order"] = o
                _save_local(local)
            self._send_json(200, {"ok": True, "order": order})
            return
        if rel == "api/backup/now":
            # @88 手动立即备份：当前配置存档到 backup/（滚动留 BK_KEEP 份，与写回自动备份同池）
            name, count = _backup_now()
            self._send_json(200, {"ok": True, "name": name, "count": count,
                                 "note": "" if name else "尚无配置文件，暂无备份"})
            return
        if rel == "api/backup/restore":
            # 配置恢复：接受导出快照（{config:{…}}）或裸配置对象，或 name 指定 backup/ 内已有备份文件名（@88 恢复弹框）；
            # 结构校验 → 覆盖写回；_save_local 写前自动备份当前配置（恢复前自动备份，同锦囊）；
            # pages_dir 变化时状态文件迁移（先清旧位置、再写新位置，保持检测协议不断）
            name = (body.get("name") or "").strip() if isinstance(body, dict) else ""
            if name:
                if "/" in name or "\\" in name or not name.startswith(LOCAL_JSON.name):
                    self._err(400, "非法备份文件名")
                    return
                bf = DEPLOY_DIR / "backup" / name
                if not bf.is_file():
                    self._err(404, "备份文件不存在")
                    return
                try:
                    body = json.loads(bf.read_text("utf-8"))
                except Exception:
                    self._err(400, "备份文件损坏，无法恢复")
                    return
            cfg = body.get("config") if isinstance(body, dict) and isinstance(body.get("config"), dict) else body
            err = _config_err(cfg)
            if err:
                self._err(400, f"备份文件无效：{err}")
                return
            with CONFIG_LOCK:   # @1.3.63 读 → 写 全程互斥（_save_local 内部锁可重入）
                old = _load_local()
                new_pd = (cfg.get("pages_dir") or "").strip() or "~/forge-pages"
                old_pd = old.get("pages_dir") or "~/forge-pages"
                moved = _expand(new_pd).resolve() != _expand(old_pd).resolve()
                if moved:
                    _clear_state()  # 先清旧位置状态文件（此时配置未变，路径指向旧目录）
                _save_local(cfg)
            if moved and CURRENT_PORT:
                _write_state(CURRENT_PORT, CURRENT_HOST)  # 新位置写入当前运行状态
            self._send_json(200, {"ok": True, "pages_dir_moved": moved})
            return
        if rel == "api/shutdown":
            # 一键停止（.app 无终端窗口时的停止方式）：停委派 + 清状态 + 退出
            def _do_exit():
                _shutdown_delegates()
                _clear_state()
                os._exit(0)
            threading.Timer(0.6, _do_exit).start()
            self._send_json(200, {"ok": True, "msg": "星港发射台已停止"})
            return
        if rel == "api/items/remove":
            key = (body.get("key") or "").strip()
            if not key:
                self._err(400, "缺少 key")
                return
            def _mut(cfg):
                if key in _TEMPLATES:
                    hidden = cfg.get("hidden") or []
                    if key not in hidden:
                        hidden.append(key)
                    cfg["hidden"] = hidden
                    return True
                cfg["custom"] = [c for c in (cfg.get("custom") or []) if c.get("key") != key]
                return False
            hidden = _mutate_local(_mut)   # @1.3.63 读 → 改 → 写 全程互斥
            self._send_json(200, {"ok": True, "hidden": hidden})
            return
        if rel == "api/items/restore":
            _mutate_local(lambda cfg: cfg.update({"hidden": []}))   # @1.3.63 读 → 改 → 写 全程互斥
            self._send_json(200, {"ok": True})
            return
        self._err(405, "未知端点")

    def do_OPTIONS(self):
        # @1.3.63 写请求为同源设计（页面与 API 同端口），跨源预检无意义；
        # 只回 Allow-Methods 不回 Access-Control-Allow-Origin 是半截实现（浏览器预检照样失败）→ 统一 405
        self._err(405, "不支持该方法")


# ── 安装探测：生成 launchpad.local.json ──
def cmd_init_local():
    local = _load_local()
    skills = dict(local.get("skills", {}))
    # @1.3.64 中文 Windows 控制台 GBK（cp936）无法编码 Emoji，print 时 UnicodeEncodeError 直接崩溃；
    # 探测当前输出编码，不可编码则降级 ASCII 标记 [OK]/[--]
    try:
        "✅".encode(sys.stdout.encoding or "utf-8")
        ok_m, no_m = "✅", "⬜"
    except (UnicodeEncodeError, LookupError):
        ok_m, no_m = "[OK]", "[--]"
    print("══ 星港发射台 · 技能目录探测 ══", flush=True)
    report = []
    for key, name, entry, desc, icon in STATIC:
        d = _pick_dir(entry, local, key)
        skills[key] = str(d.resolve()) if d else ""
        report.append(f"  {ok_m if d else no_m} 锦囊类 {name}: {d or '未找到（需安装技能或在 user-config.md 配 DIR）'}")
    for dl in _delegates():
        d = _pick_dir(dl["script"], local, dl["key"]) or dl.get("dir")
        if d and not isinstance(d, Path):
            # @1.3.65 dl["dir"] 是内置默认字符串（如 ~/dock），未安装委派技能时
            # _pick_dir 返回 None 落到这里——旧代码直接 d.resolve() 对 str 崩溃，
            # 导致没装船坞/谋定的用户首次安装 --init-local 必崩
            d = Path(_expand(str(d)))
        skills[dl["key"]] = str(d.resolve()) if d else ""
        report.append(f"  {ok_m if d else no_m} 委派类 {dl['name']}: {d or '未找到（需安装技能或在 user-config.md 配 DIR / service.json）'}")
    # @1.3.28：动态扫描产物类 skill
    for item in _scan_artifact_skills():
        key, name = item["key"], item["name"]
        d = None
        if local.get("skills", {}).get(key):
            p = _expand(local["skills"][key])
            if p.is_dir():
                d = p
        if d is None:
            dirs = item["dirs"]
            if dirs and dirs[0].is_dir():
                d = dirs[0]
        skills[key] = str(d.resolve()) if d else ""
        report.append(f"  {ok_m if d else no_m} 产物类 {name}: {d or '未找到（需安装技能或在 user-config.md 配 LAUNCH: artifact + DIR）'}")
    env_pages = os.environ.get("LAUNCHPAD_PAGES", "").strip()
    pd = Path(_expand(env_pages)) if env_pages else _pages_dir()
    pd.mkdir(parents=True, exist_ok=True)
    welcome = pd / "WELCOME.txt"
    if not welcome.exists():
        welcome.write_text(
            "欢迎使用星港发射台收藏架 ✦\n\n"
            "把任意 HTML 文件（或含 HTML 的文件夹）丢进本目录，\n"
            "回到星港发射台页面刷新，它们就会出现在「收藏架」区，点开即用。\n\n"
            "提示：\n"
            "· 咱们的技能产物（文章页/海报/幻灯片/报告）会自动被「产物架」收录，不用丢到这里；\n"
            "· 这里放的是「跟咱们无关」的 HTML——网上下的、自己写的都行；\n"
            "· 需要写数据（如 data/*.json）的页面，在星港发射台里打开后可直接保存。\n",
            "utf-8",
        )
    out = {"version": 1, "skills": skills, "pages_dir": str(pd),
           "extra_dirs": local.get("extra_dirs", [])}
    # 保留用户配置（浏览器顺序/卡片专用浏览器/自定义实例/移除记录/改名/排序/入口页），重跑安装器不丢失
    for _k in ("browsers", "card_browsers", "custom", "hidden",
               "names", "order", "ext_entry"):
        if _k in local:
            out[_k] = local[_k]
    _save_local(out)
    print("\n".join(report), flush=True)
    print(f"  收藏架目录: {pd}", flush=True)
    print(f"  配置已写入: {LOCAL_JSON}", flush=True)
    print("══ 探测完成 ══", flush=True)


def _rocket_png_bytes(size: int = 64) -> bytes:
    """@1.3.74 桌面图标：页面同款火箭（白蓝渐变箭身/金色舷窗/双层尾焰，缩放 0.77 居中）+ 无边框太空渐变背景 + 星点。
    内嵌 64x64 PNG 经 base64 解码返回，纯标准库零依赖（Windows .ico / Linux .png 桌面图标共用）。"""
    import base64

    return base64.b64decode(
        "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"
    )


def _ico_from_png(png: bytes, size: int = 64) -> bytes:
    """PNG 字节 → ICO 字节（Vista+ 支持 PNG 内嵌；≤255 尺寸直接写长宽）"""
    import struct
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(png), 6 + 16)
    return header + entry + png


def cmd_desktop_icon():
    """@1.3.64 桌面启动图标（--desktop-icon）：
    Windows → 部署目录写 starport.ico + 桌面建「星港发射台.lnk」（真实 Desktop 路径，OneDrive 重定向安全）；
    Linux → ~/.local/share/icons/starport.png + 应用菜单/桌面 .desktop（终端模式）；
    macOS → 桌面图标由 自助初始化.command 生成「星港发射台.app」，本命令只提示。
    可选参数：启动器文件路径（Windows 的桌面 .bat），快捷方式指向它。"""
    launcher = None
    idx = sys.argv.index("--desktop-icon")
    if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith("--"):
        launcher = sys.argv[idx + 1]
    if sys.platform.startswith("win"):
        ico = DEPLOY_DIR / "starport.ico"
        ico.write_bytes(_ico_from_png(_rocket_png_bytes(64)))
        print(f"[星港发射台] 图标已生成: {ico}", flush=True)
        # 真实桌面路径（OneDrive 重定向时 Desktop 不在 USERPROFILE 下）
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 '[Environment]::GetFolderPath("Desktop")'],
                capture_output=True, text=True, check=False)
            desk_raw = (r.stdout or "").strip()
        except Exception:
            r, desk_raw = None, ""
        desk_dir = Path(desk_raw) if desk_raw and r.returncode == 0 else (Path.home() / "Desktop")
        desk_dir.mkdir(parents=True, exist_ok=True)
        if launcher and Path(launcher).is_file():
            target = Path(launcher)
        else:
            bat = desk_dir / "Launchpad.bat"
            target = bat if bat.is_file() else (DEPLOY_DIR / "launchpad.py")
        if target.suffix.lower() == ".py":
            target_path, target_args = str(Path(sys.executable)), f'"{DEPLOY_DIR / "launchpad.py"}" --open'
        else:
            target_path, target_args = str(target), ""
        # @1.3.65 幂等复用：桌面已有指向同一目标的快捷方式 → 覆盖重建，
        # 重跑安装器不堆积「星港发射台-2/-3/...」编号副本
        lnk = desk_dir / "星港发射台.lnk"
        reuse = None
        for cand in sorted(desk_dir.glob("星港发射台*.lnk")):
            try:
                r3 = subprocess.run(
                    ["powershell", "-NoProfile", "-Command",
                     "$ws = New-Object -ComObject WScript.Shell; "
                     f"$s = $ws.CreateShortcut(\"{cand}\"); "
                     f"if ($s.TargetPath -eq \"{target_path}\") {{ \"SAME\" }}"],
                    capture_output=True, text=True, check=False)
            except Exception:
                r3 = None
            if r3 is not None and r3.returncode == 0 and "SAME" in (r3.stdout or ""):
                reuse = cand
                break
        if reuse is not None:
            lnk = reuse
        else:
            n = 2
            while lnk.exists():  # 多实例：已存在则编号副本（同 mac 桌面 .app 编号逻辑）
                lnk = desk_dir / f"星港发射台-{n}.lnk"
                n += 1
        ps = ('$ws = New-Object -ComObject WScript.Shell; '
              f'$s = $ws.CreateShortcut("{lnk}"); '
              f'$s.TargetPath = "{target_path}"; '
              f'$s.Arguments = \'{target_args}\'; '
              f'$s.IconLocation = "{ico}"; '
              f'$s.WorkingDirectory = "{DEPLOY_DIR}"; '
              '$s.Save()')
        try:
            r2 = subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False)
        except Exception:
            r2 = None
        if r2 is not None and r2.returncode == 0:
            print(f"[星港发射台] 桌面快捷方式已生成: {lnk}", flush=True)
        else:
            print(f"[星港发射台] 快捷方式生成失败，可右键 {target} 手动创建（图标: {ico}）", flush=True)
    elif sys.platform == "darwin":
        print("[星港发射台] macOS 桌面图标由 自助初始化.command 生成（星港发射台.app），无需本命令", flush=True)
    else:
        icon_png = Path.home() / ".local" / "share" / "icons" / "starport.png"
        icon_png.parent.mkdir(parents=True, exist_ok=True)
        icon_png.write_bytes(_rocket_png_bytes(64))
        py = shutil.which("python3") or sys.executable
        entry = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=星港发射台\n"
            "Comment=SkillForge 技能统一入口\n"
            f'Exec=sh -c \'cd "{DEPLOY_DIR}" && "{py}" launchpad.py --open; echo 按回车停止星港; read x\'\n'
            f"Icon={icon_png}\n"
            "Terminal=true\n"
            "Categories=Utility;\n"
        )
        app_dir = Path.home() / ".local" / "share" / "applications"
        app_dir.mkdir(parents=True, exist_ok=True)
        (app_dir / "starport.desktop").write_text(entry, encoding="utf-8")
        desk = Path.home() / "Desktop"
        if desk.is_dir():
            dfile = desk / "星港发射台.desktop"
            dfile.write_text(entry, encoding="utf-8")
            try:
                dfile.chmod(0o755)
            except OSError:
                pass
        print("[星港发射台] Linux 桌面图标已生成（应用菜单 starport.desktop + 桌面副本）", flush=True)


def _check_python() -> None:
    """Python 版本门禁：星港要求 3.8+（Path.unlink missing_ok 等特性）。
    版本过低直接报出升级指引退出，不让用户面对莫名语法错误。"""
    if sys.version_info < (3, 8):
        sys.stderr.write(
            "[星港] Python 版本过低：当前 %s，需要 3.8 及以上。\n"
            "升级方法：macOS 终端运行 xcode-select --install（或到 python.org 装新版）；\n"
            "Windows 到 python.org 下载安装（勾选 Add python.exe to PATH）。\n"
            % sys.version.split()[0]
        )
        sys.exit(1)


def _page_upgrade_info() -> dict:
    """页面升级检测（@1.3.67）：落盘页面 vs 技能包模板的版本/改动/升级内容。
    upgradable=True 表示有新版可升；modified=True 表示用户改过页面（自动戳同步不动它，
    需用户确认后升级）。"""
    p = _dashboard()   # 附带静默自愈：未改过的旧版会被自动同步掉
    src = SKILL_DIR / "resources" / "launch.html"
    cur = _page_ver(p)
    latest = _page_ver(src)
    old_hash = _sha256_hex(p)
    rec = ""
    try:
        rec = _template_stamp_path(p).read_text(encoding="utf-8").strip()
    except Exception:
        pass
    modified = bool(rec) and old_hash != rec
    changes = []
    for v in range(cur + 1, latest + 1):
        changes.extend(PAGE_CHANGELOG.get(v, []))
    if not changes and cur < latest:
        changes = [f"页面模板已更新至 @{latest}（新版样式与交互修复）"]
    skip = _read_skip_ver(p)
    skipped = skip > 0 and skip == latest   # 只静默被记住的那个版本；更新版本恢复提示
    return {"current": cur, "latest": latest, "modified": modified,
            "upgradable": cur < latest, "changes": changes,
            "prompt": "升级星港页面", "skipped": skipped}


def _prompt_page_upgrade(info: dict) -> None:
    """双击启动器启动时的升级确认弹框（@1.3.67）：页面有新版且用户改过 → 询问是否升级。
    弹框失败（无 GUI 会话）静默降级为日志；页面内横幅随时可升级。"""
    cur, latest = info["current"], info["latest"]
    lines = "\n".join(f"  · {c}" for c in info["changes"][:4])
    msg = (f"星港页面有新版 @{latest}（你当前 @{cur}）。\n\n"
           f"升级内容：\n{lines}\n\n"
           f"注意：你的页面有自定义修改，升级将换成新版模板（旧页自动备份）。\n"
           f"选「不再提示」则此版本不再提醒，新版本发布时会再次询问。")
    try:
        def _remember():
            """「不再提示」：按版本号记住（新版本发布时 latest 变化，恢复提示）"""
            _write_skip_ver(_dashboard(), latest)
            print(f"[星港发射台] 已记住选择：@{latest} 不再提示（出新版本时会再次询问）", flush=True)

        if sys.platform == "darwin":
            m = msg.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            r = subprocess.run([
                "osascript", "-e",
                'tell application "System Events" to activate',
                "-e",
                f'set ans to display dialog "{m}" buttons {{"不再提示", "暂不升级", "立即升级"}} '
                f'default button "立即升级" with icon note',
                "-e", "return button returned of ans"
            ], capture_output=True, text=True, check=False, timeout=30)
            out = r.stdout or ""
            if r.returncode == 0 and "立即升级" in out:
                _sync_template_page(_dashboard(), force=True)
                print("[星港发射台] 页面已按确认升级到最新版", flush=True)
            elif "不再提示" in out:
                _remember()
            else:
                print("[星港发射台] 页面升级已暂不（页面内横幅可随时升级）", flush=True)
        elif sys.platform.startswith("win"):
            ps_msg = msg.replace('"', '""').replace("\n", "`n")
            r = subprocess.run([
                "powershell", "-NoProfile", "-Command",
                "Add-Type -AssemblyName System.Windows.Forms; "
                f"$r=[System.Windows.Forms.MessageBox]::Show(\"{ps_msg}\", "
                "\"星港页面升级\", \"YesNoCancel\", \"Question\"); "
                "if ($r -eq 'Yes') { 'YES' } elseif ($r -eq 'Cancel') { 'SKIP' } else { 'NO' }"
            ], capture_output=True, text=True, check=False, timeout=30)
            out = r.stdout or ""
            if "YES" in out:
                _sync_template_page(_dashboard(), force=True)
                print("[星港发射台] 页面已按确认升级到最新版", flush=True)
            elif "SKIP" in out:
                _remember()
            else:
                print("[星港发射台] 页面升级已暂不（页面内横幅可随时升级）", flush=True)
    except Exception as e:
        # subprocess.TimeoutExpired 也落这里：弹框超时/不可用一律静默降级，不阻塞服务启动
        print(f"[星港发射台] 升级确认弹框不可用或超时: {e}（页面内横幅可升级）", flush=True)


def _read_launchpad_config():
    """从已装技能的 user-config.md 读 PORT / HOST / SERVER_DIR / HTML_DIR（命令行参数优先）。"""
    port, host, srv_dir, html_dir = None, None, None, None
    for root in _SKILL_ROOT_CANDS:
        cfg = root / "launchpad" / "user-config.md"
        if not cfg.is_file():
            continue
        try:
            for line in cfg.read_text(encoding="utf-8").splitlines():
                line = line.split("#", 1)[0].strip()
                if line.startswith("PORT:"):
                    v = line[5:].strip()
                    if v.isdigit():
                        port = int(v)
                elif line.startswith("HOST:"):
                    v = line[5:].strip()
                    if v:
                        host = v
                elif line.startswith("SERVER_DIR:"):
                    v = line[11:].strip().strip('"').strip("'")
                    if v:
                        srv_dir = os.path.expanduser(v)   # @1.3.26：展开 ~ 为 $HOME
                elif line.startswith("HTML_DIR:"):
                    v = line[9:].strip().strip('"').strip("'")
                    if v:
                        html_dir = os.path.expanduser(v)   # @1.3.26：展开 ~ 为 $HOME
        except Exception:
            pass
        break
    return port, host, srv_dir, html_dir


def _assert_deploy_dir_ready() -> None:
    """部署目录自检（@1.3.26）：起服务前对照 user-config.md 验证部署目录。
    优先级：环境变量 LP_DEPLOY_DIR > user-config.md 的 SERVER_DIR > 默认判定。
    缺任何关键文件 → 弹框提示用户（osascript/PowerShell），不静默起一个 404 服务就走。"""
    problems = []
    # 1. 解析实际部署目录（环境变量 > 配置文件）
    cfg_port, cfg_host, cfg_srv, cfg_html = _read_launchpad_config()
    deploy = DEPLOY_DIR  # 默认判定
    if os.environ.get("LP_DEPLOY_DIR", "").strip():
        deploy = DEPLOY_DIR  # 环境变量已在模块顶层处理
    elif cfg_srv:
        deploy = Path(cfg_srv).resolve()   # cfg_srv 已在 _read_launchpad_config 里展开过 ~
    # 2. 部署目录必须存在且有 launchpad.py
    if not deploy.is_dir():
        problems.append(f"服务目录不存在：{deploy}（配置 user-config.md 的 SERVER_DIR）")
    elif not (deploy / "launchpad.py").is_file():
        problems.append(f"服务代码缺失：{deploy}/launchpad.py")
    # 3. 页面文件：优先 LAUNCHPAD_HTML 环境变量，否则配置 HTML_DIR，否则 _dashboard() 自愈
    dash_env = os.environ.get("LAUNCHPAD_HTML", "").strip()
    if dash_env:
        dash_path = Path(_expand(dash_env))
        if not dash_path.is_file():
            problems.append(f"发射台页面缺失：{dash_path}（配置 LAUNCHPAD_HTML 环境变量）")
    elif cfg_html:
        dash_path = Path(cfg_html)   # cfg_html 已在 _read_launchpad_config 里展开过 ~
        if not dash_path.is_file():
            problems.append(f"发射台页面缺失：{dash_path}（配置 user-config.md 的 HTML_DIR）")
    if not problems:
        return
    if sys.platform.startswith("win"):
        init_hint = "双击 自助初始化.bat 重新选目录"
    elif sys.platform == "darwin":
        init_hint = "双击 自助初始化.command 重新选目录"
    else:
        init_hint = "运行安装脚本重新选目录"
    msg = "星港发射台启动自检失败：\n\n• " + "\n• ".join(problems) + (
        "\n\n建议：\n"
        "1) 双击桌面「星港发射台」启动器重新安装（会自动探测目录）\n"
        "2) 或对 AI 说「打开星港」让它帮你诊断\n"
        "3) " + init_hint
    )
    print(f"[星港发射台] {msg}", flush=True)
    # 弹框（macOS osascript / Windows PowerShell / Linux notify-send）；弹不出来就只打日志
    try:
        if sys.platform == "darwin":
            subprocess.run([
                "osascript", "-e",
                f'display dialog "{msg}" buttons {{"知道了"}} default button 1 with icon stop'
            ], check=False)
        elif sys.platform.startswith("win"):
            # @1.3.64 修复两处：① MessageBox] 前缺 [ 的语法错误（PowerShell 直接报错不弹窗）；
            # ② 缺 Add-Type 装载 System.Windows.Forms；消息内换行转反引号 n、双引号转义
            ps_msg = msg.replace('"', '""').replace("\n", "`n")
            subprocess.run([
                "powershell", "-NoProfile", "-Command",
                "Add-Type -AssemblyName System.Windows.Forms; "
                f'[void][System.Windows.Forms.MessageBox]::Show("{ps_msg}", "星港发射台启动失败", "OK", "Error")'
            ], check=False)
        elif shutil.which("notify-send"):
            subprocess.run([
                "notify-send", "-u", "critical", "-t", "10000",
                "星港发射台启动失败", msg
            ], check=False)
    except Exception:
        pass
    sys.exit(1)


def _real(p) -> str:
    """路径归一化（realpath），单实例检测比较用"""
    try:
        return os.path.realpath(os.path.expanduser(str(p)))
    except Exception:
        return str(p)


def _probe_pages_dir(port: int, timeout: float = 0.8):
    """探测端口上的星港实例 → 其收藏架路径（不通/不是星港/未鉴权返回 None）"""
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/services")
    if TOKEN:
        req.add_header("Cookie", f"dock_auth={TOKEN}")
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 绕过系统代理直连本机
        with opener.open(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        pd = data.get("pages_dir") if isinstance(data, dict) else None
        path = pd.get("path") if isinstance(pd, dict) else ""
        return str(path) if path else None
    except Exception:
        return None


def _find_running_instance() -> tuple:
    """单实例检测：返回 (同配置实例端口, 仅共享收藏架的异配置实例端口)；都为 0 表示无。
    同配置 = 收藏架（pages_dir）相同 且 技能目录（DEPLOY_DIR）相同——只有同配置才复用退出；
    不同副本共享同一收藏架是既有用法（多份星港并存），继续启动。"""
    cur_pages, cur_deploy = _real(_pages_dir()), _real(DEPLOY_DIR)
    same, shared = 0, 0
    for inst in _read_state():
        if not isinstance(inst, dict):
            continue
        if (inst.get("host") or "").strip() not in ("127.0.0.1", "0.0.0.0", "localhost"):
            continue
        try:
            port = int(inst.get("port") or 0)
        except (TypeError, ValueError):
            continue
        if not port:
            continue
        pd = _probe_pages_dir(port)
        if not pd or _real(pd) != cur_pages:
            continue
        deploy = inst.get("deploy_dir") or inst.get("skill_dir") or ""
        if deploy and _real(deploy) == cur_deploy:
            same = port
            break
        shared = shared or port
    return same, shared


def main():
    _check_python()
    args = sys.argv[1:]
    if "--init-local" in args:
        cmd_init_local()
        return
    if "--desktop-icon" in args:
        cmd_desktop_icon()
        return
    if "--sync-page" in args:
        cmd_sync_page()
        return
    _assert_deploy_dir_ready()  # 部署目录自检：缺 launchpad.py / 页面缺失 → 弹框提示并中止
    _fail_load()               # 载入上次的启动失败记录（重启星港后仍能显示失败原因）
    base = 8765
    host = "127.0.0.1"
    do_open = "--open" in args
    # 从 user-config.md 读 PORT/HOST/SERVER_DIR/HTML_DIR（命令行参数优先于配置文件）
    cfg_port, cfg_host, cfg_srv, cfg_html = _read_launchpad_config()
    if cfg_port is not None:
        base = cfg_port
    if cfg_host is not None:
        host = cfg_host
    for a in args:
        if a.isdigit():
            base = int(a)
        elif a.startswith("0.0.") or a in ("localhost", "::"):
            host = a
    # 单实例锁：同一份配置（收藏架 + 技能目录都相同）已在跑 → 直接复用；--force / LP_ALLOW_MULTI=1 跳过
    if "--force" not in args and os.environ.get("LP_ALLOW_MULTI", "").strip() != "1":
        same_port, shared_port = _find_running_instance()
        if same_port:
            url = f"http://127.0.0.1:{same_port}/launch.html"
            print(f"[星港发射台] 已有实例在跑 → {url}"
                  "（如需强制再开一个，加 --force 或设 LP_ALLOW_MULTI=1）", flush=True)
            if do_open:
                _open_url(url)
            sys.exit(0)
        if shared_port:
            print(f"[星港发射台] 检测到另一份配置共享同一收藏架（127.0.0.1:{shared_port}），继续启动本实例",
                  flush=True)
    srv = None
    port = base
    while port < base + 20:
        try:
            srv = ThreadingHTTPServer((host, port), Handler)
            break
        except OSError:
            port += 1
    if srv is None:
        print(f"[星港发射台] 点火失败：端口 {base}–{base + 19} 均被占用。")
        sys.exit(1)
    _write_state(port, host)
    global CURRENT_PORT, CURRENT_HOST
    CURRENT_PORT, CURRENT_HOST = port, host
    # @95 委派探活线程：30s 周期检测委派服务假运行（进程死/端口不通 → DEAD_KEYS 标记「启动失败」）
    threading.Thread(target=_watchdog_loop, daemon=True).start()
    print(f"[星港发射台] 点火升空 → http://127.0.0.1:{port}/launch.html", flush=True)
    dash = _dashboard()
    if dash != SKILL_DIR / "resources" / "launch.html":
        print(f"[星港发射台] 页面文件（LAUNCHPAD_HTML）→ {dash}", flush=True)
    # @1.3.67：双击启动器启动（LP_LAUNCHED=1）→ 页面有新版且改过时弹框确认升级；
    # AI 起的服务不带该环境变量 → 不弹框，仅页面内横幅监测（横幅可复制提示词让 AI 升级）
    if os.environ.get("LP_LAUNCHED", "").strip() == "1":
        try:
            up = _page_upgrade_info()
            if up["upgradable"] and up["modified"] and not up["skipped"]:
                _prompt_page_upgrade(up)
            elif up["upgradable"]:
                # 未改过：静默自愈已换新版，无需打扰
                print(f"[星港发射台] 页面模板已自动同步至 @{up['latest']}", flush=True)
        except Exception as e:
            print(f"[星港发射台] 启动升级检测跳过: {e}", flush=True)
    if host not in ("127.0.0.1", "localhost"):
        lan = _lan_ip()
        if TOKEN:
            print(f"[星港发射台] 局域网访问 → http://{lan}:{port}/launch.html（已开启鉴权，页面内输入令牌）", flush=True)
        else:
            print(f"[星港发射台] 局域网访问 → http://{lan}:{port}/launch.html（⚠ 未设 DOCK_TOKEN，局域网内均可读写）", flush=True)
    if do_open:
        threading.Timer(0.4, _open_url, args=(f"http://127.0.0.1:{port}/launch.html",)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[星港发射台] 返航，正在停靠委派服务…", flush=True)
        _shutdown_delegates()
        _clear_state()
        print("[星港发射台] 已停靠。", flush=True)


if __name__ == "__main__":
    main()
