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
import hashlib
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
import zipfile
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
    # 发射台页面文件三级回退：环境变量 LAUNCHPAD_HTML（默认 ~/starport/launch.html 锦囊式落盘）
    # → 技能包 resources/launch.html。页面与 API 解耦：页面放哪个目录读都行，/api/* 始终由本服务
    # 提供（技能台/产物架/收藏架/自定义目录/委派启停等能力全在 API 层，与页面文件位置无关——
    # 多前端托管不受影响）。
    raw = os.environ.get("LAUNCHPAD_HTML", "").strip()
    if raw:
        p = Path(_expand(raw))
        if p.is_file():
            return p
        # 自愈落盘（锦囊式）：目标文件还不存在（首次使用/被删）→ 从技能包复制一份过去（目录自动创建）。
        # 复制成功后本服务改用落盘文件，之后页面归用户所有（升级技能包不再覆盖，用户/AI 随便改）。
        src = SKILL_DIR / "resources" / "launch.html"
        try:
            if src.is_file():
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, p)
                print(f"[星港发射台] 页面已落盘（锦囊式）→ {p}", flush=True)
                return p
        except Exception:
            pass
    return SKILL_DIR / "resources" / "launch.html"

# ── 技能清单（目录解析顺序：launchpad.local.json 固化 → 已安装技能 user-config.md 的 DIR → 不显示） ──
# 设计原则：内置卡片 = 已安装技能的「镜像」。星港不硬编码猜目录，不做候选路径探测；
# 技能没装或 user-config.md 没配 DIR → 卡片显示「未安装」，用户想看别的目录用「自定义目录」添加。
# 静态类：(key, 名称, 入口文件, 描述, 图标)
STATIC = [
    ("pouch", "锦囊 · 提示词管理台",
     "prompt-pouch.html", "分组管理提示词、搜索、插值复用、一键复制", "🎒"),
]
# 委派类：(key, 名称, serve 脚本相对路径, 默认端口, 打开路径, 描述, 图标)
DELEGATES = [
    ("dock", "船坞 · 个人工作台",
     "scripts/serve.py", 8777, "dock.html", "多工作台标签页 + 模块市场 + 数据备份", "⚓"),
    ("mentor", "谋定 · 投资罗盘",
     "scripts/serve.py", 8933, "mentor.html", "网格信号、持仓回填、回测报告", "🧭"),
]
# 产物目录：@1.3.28 起不再硬编码，改为动态扫描已安装 skill 的 user-config.md
# 读取规则：LAUNCH: artifact → 按 OUTPUT_TYPE 分组挂到产物架
# OUTPUT_TYPE → 卡片名 / 图标 映射
_OUTPUT_TYPE_META = {
    "daily":     ("日报报告",   "📅"),
    "weekly":    ("周报报告",   "📆"),
    "monthly":   ("月报报告",   "🌙"),
    "quarterly": ("季报报告",   "📊"),
    "annual":    ("年报报告",   "🎯"),
    "article":   ("文章装裱产物", "📄"),
    "slides":    ("幻灯与海报", "🎬"),
    "handoff":   ("记忆回顾快照", "🧠"),
    "onepager":  ("一页纸产物",   "📃"),
    "other":     ("其他产物",   "📦"),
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
    ("magic-deck", "魔法幻灯", "一键生成演示文稿 HTML，玻璃拟态 + 动效",
     "skill-forge install magic-deck",
     "说「做幻灯」→ AI 生成 deck → 落盘 ~/Desktop/幻灯名-日期/",
     "magic-deck.png"),
    ("meeting-minutes", "会议纪要", "自动提炼会议要点、行动项、责任人",
     "skill-forge install meeting-minutes",
     "把会议录音转文字丢给 AI → 自动生成纪要",
     "meeting-minutes.png"),
    ("one-pager", "一页纸海报", "把复杂信息浓缩成一张漂亮的海报",
     "skill-forge install one-pager",
     "说「做一页纸」→ AI 生成海报 → 落盘 posters/ 目录",
     "one-pager.svg"),
    ("mentor", "谋定 · 投资罗盘", "网格信号、持仓回填、回测报告",
     "skill-forge install mentor",
     "说「谋定」→ 启动本地投资分析服务（默认端口 8933）",
     "mentor.png"),
    ("workdock", "船坞 · 个人工作台", "多工作台标签页 + 模块市场 + 数据备份",
     "skill-forge install workdock",
     "说「装船坞」→ 初始化本地工作台服务（默认端口 8777）",
     "workdock.svg"),
    # ── 📄 其他实用工具 ──
    ("article-to-html", "文章装裱", "Word/Markdown 转精美 HTML 文章页",
     "skill-forge install article-to-html",
     "把文档丢给 AI → 自动装裱成网页 → 落盘 ~/articles/文章名-日期/",
     "article-to-html.png"),
    ("decision-log", "决策日志", "记录关键决策的「为什么」，不流水账",
     "skill-forge install decision-log",
     "说「记一下这个决策」→ AI 按四元组记录",
     "decision-log.svg"),
    ("commit-heatmap", "提交热力图", "可视化 Git 提交活跃度",
     "skill-forge install commit-heatmap",
     "进入项目目录说「生成热力图」→ 自动生成 HTML",
     "commit-heatmap.svg"),
    # ── 📅 报告类（按需安装，靠后）──
    ("daily-report", "日报报告", "每日工作日报，玻璃拟态 UI",
     "skill-forge install daily-report",
     "说「日报」→ AI 按模板提炼当天工作 → 落盘 ~/reports/daily-YYYY-MM-DD/",
     "daily-report.png"),
    ("weekly-report", "周报报告", "每周工作总结",
     "skill-forge install weekly-report",
     "说「周报」→ 提炼本周工作 → 落盘 ~/reports/weekly-YYYY-MM-WN/",
     "weekly-report.svg"),
    ("quarterly-report", "季报报告", "每季度业务报告",
     "skill-forge install quarterly-report",
     "说「季报」→ 提炼季度业务 → 落盘 ~/reports/quarterly-YYYY-QN/",
     "quarterly-report.svg"),
    ("annual-report", "年报报告", "年度总结报告",
     "skill-forge install annual-report",
     "说「年报」→ 总结全年工作 → 落盘 ~/reports/annual-YYYY/",
     "annual-report.svg"),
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
for _k, _n, _s, _p, _e, _d, _i in DELEGATES:
    _TEMPLATES[_k] = {"type": "delegate", "name": _n, "entry": _e,
                      "port": _p, "script": _s, "desc": _d, "icon": _i}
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
            "script": tpl.get("script"), "desc": (c.get("desc") or "").strip() or tpl["desc"],
            "icon": c.get("icon") or tpl["icon"],
        })
    return out

TOKEN = os.environ.get("DOCK_TOKEN", "")  # 空 = 不鉴权；设了 = 与船坞/谋定共用同一令牌
LOCK = threading.Lock()                   # 委派进程字典的并发保护
PROCS = {}                                # key -> {proc, port, url}
DEAD_KEYS = {}                            # @95 探活发现的死进程 key → 发现时间戳（展示「启动失败」而非「未启动」）
LOG_DIR = DEPLOY_DIR / "logs"             # @95 委派服务 stdout/stderr 日志目录（每 key 一份，启动时覆盖）
RECENT_JSON = DEPLOY_DIR / "launchpad.recent.json"  # @95 最近打开记录（轻量文件，不参与配置备份池）
RECENT_KEEP = 8                           # 最近打开保留条数（按 url 去重，最新在前）

VERSION = "0.1"

CURRENT_PORT = 0        # 当前实例绑定端口（main 启动成功后赋值，供运行中改配置迁移状态文件用）
CURRENT_HOST = "127.0.0.1"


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
    olds = sorted(backup.glob(f"{LOCAL_JSON.name}.*"), key=lambda x: x.stat().st_mtime)
    if olds:
        latest_hash = hashlib.sha256(olds[-1].read_bytes()).hexdigest()
        if cur_hash == latest_hash:
            return "skipped", len(olds)
    ts = time.strftime("%Y%m%d-%H%M%S") + "-%03d" % (time.time() * 1000 % 1000)
    shutil.copy2(LOCAL_JSON, backup / f"{LOCAL_JSON.name}.{ts}")
    olds = sorted(backup.glob(f"{LOCAL_JSON.name}.*"), key=lambda x: x.stat().st_mtime)
    for old in olds[:-BK_KEEP]:
        old.unlink(missing_ok=True)
    return f"{LOCAL_JSON.name}.{ts}", min(len(olds), BK_KEEP)


def _save_local(data: dict) -> None:
    # 写前自动备份（同锦囊数据处理机制）：backup/ 目录滚动留最近 BK_KEEP 份，
    # 每次覆盖写回（改卡片/目录/浏览器顺序/导入恢复等）前先存档旧配置
    _backup_now()
    LOCAL_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")


def _parse_user_config(cfg: Path):
    """读 skill 的 user-config.md，返回 {LAUNCH, OUTPUT_TYPE, DIR, NAME}（未配置返回 {}）"""
    if not cfg.is_file():
        return {}
    out = {}
    try:
        for line in cfg.read_text("utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.lstrip().startswith("#"):
                continue
            for key in ("LAUNCH", "OUTPUT_TYPE", "DIR"):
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
    返回 [{"key", "name", "dir", "launch", "output_type"}]。"""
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
                "output_type": info.get("OUTPUT_TYPE", ""),
                "dir": dir_p,
            }
    return list(seen.values())


def _scan_artifact_skills():
    """动态扫描所有已安装 skill 的 user-config.md，返回 [{"key", "name", "icon", "dirs"}]
    LAUNCH: artifact 的 skill 才返回；同 OUTPUT_TYPE 多个 skill 合并到一张卡片。"""
    seen_types = {}   # output_type → {key, name, icon, dirs: []}
    for item in _scan_all_skills():
        if item["launch"] != "artifact":
            continue
        ot = item["output_type"] or "other"
        dir_p = item["dir"]
        meta = _OUTPUT_TYPE_META.get(ot, _OUTPUT_TYPE_META["other"])
        if ot not in seen_types:
            seen_types[ot] = {
                "key": f"artifact-{ot}",
                "name": meta[0],
                "icon": meta[1],
                "dirs": [],
            }
        if dir_p:
            seen_types[ot]["dirs"].append(dir_p)
    return list(seen_types.values())


def _installed_skill_keys():
    """返回所有已安装 skill 的目录名集合（按 _scan_all_skills 去重后的）"""
    return {item["key"] for item in _scan_all_skills()}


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
    """读已安装 skill 的 user-config.md 里的 DIR 字段（yaml 块格式 `DIR: ~/xxx`），
    返回展开后的目录 Path；未安装 / 读不到 / 字段非 yaml 格式（如 workdock 的 prose 说明）/
    DIR 为 auto（运行时动态目录）时返回 None，由候选路径兜底。"""
    for name in SKILL_SRC.get(key) or []:
        for root in _SKILL_ROOT_CANDS:
            cfg = root / name / "user-config.md"
            if not cfg.is_file():
                continue
            try:
                for line in cfg.read_text("utf-8", errors="ignore").splitlines():
                    s = line.strip()
                    if s.startswith("DIR:") and not s.lstrip().startswith("#"):
                        v = s[4:].split("#")[0].strip().strip('"').strip("'")
                        if v and v.lower() != "auto":
                            return _expand(v)
            except Exception:
                continue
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


def _scan_html(root: Path, depth: int = 0) -> list:
    """递归扫描目录下全部 html（目录 + 多级子目录，限 4 级），返回 [{"name": 相对路径, "mtime": 修改时间戳, "ctime": 创建时间戳}]（@59 文件排序：后端按名称序扫描，展示排序由前端按所选字段执行）；
    跳过噪声目录（node_modules/.git/隐藏目录等）——支持用户把整个前端工程目录托管进来"""
    if not root or not root.is_dir() or depth > 4:
        return []
    out = []
    for p in sorted(root.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if p.is_dir():
            if p.name.startswith(".") or p.name in _SKIP_DIRS:
                continue
            for r in _scan_html(p, depth + 1):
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
    local = _load_local()
    raw = local.get("pages_dir") or os.environ.get("LAUNCHPAD_PAGES", "~/forge-pages")
    return _expand(raw)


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


# ── 内置内核兑底（懒装）：系统无任何浏览器时用 Playwright Chromium 打开页面 ──
# 内核装在 playwright 全局缓存（macOS ~/Library/Caches/ms-playwright / Windows %LOCALAPPDATA%\ms-playwright），
# 不随 skill 分发（SkillForge 是文档仓库不塞二进制）；首次兑底时后台下载安装（官方源失败自动切
# npmmirror 镜像），装一次长久有效、全局共享；打开用 subprocess 直接拉起 chromium 二进制，不依赖
# playwright 库版本匹配。

_KERNEL_LOCK = threading.Lock()
_KERNEL_INSTALLING = False


def _kernel_bin() -> str:
    """返回 Playwright Chromium 可执行文件路径（取最新构建）；未安装返回空串"""
    import glob
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    if not base:
        if sys.platform == "darwin":
            base = str(Path.home() / "Library" / "Caches" / "ms-playwright")
        elif os.name == "nt":
            base = str(Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "ms-playwright")
        else:
            base = str(Path.home() / ".cache" / "ms-playwright")
    if sys.platform == "darwin":
        pat = str(Path(base) / "chromium-*" / "chrome-mac" / "Chromium.app" / "Contents" / "MacOS" / "Chromium")
    elif os.name == "nt":
        pat = str(Path(base) / "chromium-*" / "chrome-win" / "chrome.exe")
    else:
        pat = str(Path(base) / "chromium-*" / "chrome-linux" / "chrome")
    hits = sorted(glob.glob(pat))
    return hits[-1] if hits else ""


def _open_kernel(url: str) -> str:
    """用内置内核打开 URL。返回 "ok"=已打开 / "installing"=内核安装中（装好自动打开）/ ""=失败"""
    global _KERNEL_INSTALLING
    bin_path = _kernel_bin()
    if bin_path:
        try:
            subprocess.Popen([bin_path, "--no-first-run", "--no-default-browser-check", url],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "ok"
        except Exception:
            return ""
    with _KERNEL_LOCK:
        if _KERNEL_INSTALLING:
            return "installing"
        _KERNEL_INSTALLING = True
    threading.Thread(target=_install_kernel, args=(url,), daemon=True).start()
    return "installing"


def _install_kernel(url: str) -> None:
    """后台懒装：pip 装 playwright（提供下载 CLI）→ 下载 chromium 内核（官方源失败切 npmmirror 镜像）→ 装好自动打开目标页"""
    global _KERNEL_INSTALLING
    try:
        py = sys.executable
        # 1) playwright CLI（--user 装不进时退回默认环境）
        r1 = subprocess.run([py, "-m", "pip", "install", "--user", "--quiet", "playwright"],
                            capture_output=True, text=True, timeout=600)
        if r1.returncode != 0:
            subprocess.run([py, "-m", "pip", "install", "--quiet", "playwright"],
                           capture_output=True, text=True, timeout=600)
        # 2) 内核下载：官方源 → 失败切 npmmirror 镜像重试
        env = dict(os.environ)
        r2 = subprocess.run([py, "-m", "playwright", "install", "chromium"],
                            capture_output=True, text=True, timeout=1800, env=env)
        if r2.returncode != 0:
            env["PLAYWRIGHT_DOWNLOAD_HOST"] = "https://cdn.npmmirror.com/binaries/playwright"
            subprocess.run([py, "-m", "playwright", "install", "chromium"],
                           capture_output=True, text=True, timeout=1800, env=env)
    except Exception:
        pass
    finally:
        _KERNEL_INSTALLING = False
    bin_path = _kernel_bin()
    if bin_path:
        try:
            subprocess.Popen([bin_path, "--no-first-run", "--no-default-browser-check", url],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def _open_url(url: str, preferred: str = "") -> str:
    """按用户配置的浏览器优先级打开 URL；卡片指定专用浏览器（preferred）时先试它、失败回退全局顺序；未配置时用探测表顺序（Chrome 打头，支持目录授权等能力），全失败回退系统默认浏览器，仍失败走内置内核兑底（懒装）。
    返回 "ok"=已打开 / "installing"=内核安装中（装好自动打开）/ ""=全部失败"""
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
        webbrowser.open(url)
        return "ok"
    except Exception:
        pass
    return _open_kernel(url)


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
def _services() -> dict:
    local = _load_local()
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
    for key, name, script, port, entry, desc, icon in DELEGATES:
        if key in hidden:
            continue
        d = _pick_dir(script, local, key)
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
        delegates.append({
            "key": key, "name": names.get(key) or name, "icon": icon, "desc": desc,
            "status": st,
            "dir": str(d.resolve()) if d else None,
            "default_port": port, "entry": entry,
            "url": url,
            "login_hint": f"/login?token={TOKEN}" if TOKEN else None,
            "added": _added_of(local, key, d),
            "kind": "builtin",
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
def _start_delegate(key: str) -> dict:
    svc = _services()["delegates"]
    d = next((x for x in svc if x["key"] == key), None)
    if not d or not d["dir"]:
        hint = "可在卡片上 ✎ 改目录指向正确位置" if d else "未找到该卡片"
        return {"ok": False, "error": f"未找到该技能的部署目录（{hint}）"}
    with LOCK:
        if key in PROCS and PROCS[key]["proc"].poll() is None:
            return {"ok": True, "url": PROCS[key]["url"], "already": True}
        port = _free_port(d["default_port"])
        if not port:
            return {"ok": False, "error": f"端口 {d['default_port']} 起均被占用"}
        script = Path(d["dir"]) / "scripts" / "serve.py"
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        lf = open(LOG_DIR / f"{key}.log", "wb")  # @95 stdout/stderr 落日志（启动覆盖），失败排障用
        proc = subprocess.Popen(
            [sys.executable, str(script), str(d["dir"]), str(port), "127.0.0.1"],
            cwd=str(d["dir"]),
            stdout=lf, stderr=lf,
        )
        lf.close()
        DEAD_KEYS.pop(key, None)  # @95 重新启动即清失败记录
        url = f"http://127.0.0.1:{port}/{d['entry']}"
        PROCS[key] = {"proc": proc, "port": port, "url": url}
    # 就绪探测：最多 5 秒
    ok = False
    for _ in range(50):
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
    if not ok:
        with LOCK:
            PROCS.pop(key, None)
        return {"ok": False, "error": f"{d['name']} 启动失败（缺依赖或端口冲突），可对 AI 说「打开{d['name']}」诊断"}
    return {"ok": True, "url": url}


def _stop_delegate(key: str) -> dict:
    with LOCK:
        info = PROCS.pop(key, None)
        if info:
            info["proc"].terminate()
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
        with LOCK:
            for key in list(PROCS.keys()):
                info = PROCS.get(key)
                if not info:
                    continue
                if info["proc"].poll() is not None:
                    PROCS.pop(key, None)
                    DEAD_KEYS[key] = time.time()
                    continue
                if not _tcp_alive(info.get("port", 0)):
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
    try:
        RECENT_JSON.parent.mkdir(parents=True, exist_ok=True)
        RECENT_JSON.write_text(json.dumps(items, ensure_ascii=False, indent=2), "utf-8")
    except Exception:
        pass


def _recent_add(name: str, label: str, url: str) -> None:
    """@95 最近打开记录：按 url 去重置顶，最多 RECENT_KEEP 条；独立轻量文件、无备份池（高频写不污染配置备份）"""
    items = [it for it in _recent_load() if it.get("url") != url]
    items.insert(0, {"name": name, "label": label, "url": url, "t": time.strftime("%m-%d %H:%M")})
    _recent_save(items[:RECENT_KEEP])


# ── HTTP 处理 ──
class Handler(BaseHTTPRequestHandler):
    server_version = "Launchpad/0.1"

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
        if f"dock_auth={TOKEN}" in (self.headers.get("Cookie") or ""):
            return True
        if self.headers.get("X-Dock-Token") == TOKEN:
            return True
        q = parse_qs(urlparse(self.path).query)
        if q.get("token", [""])[0] == TOKEN:
            return True
        return False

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
        #（曾导致用户看到旧版页面报「滚动行为没改」）；no-cache 每次条件验证，文件变即换新
        self._send_bytes(200, p.read_bytes(), MIME.get(p.suffix, "application/octet-stream"),
                         {"Cache-Control": "no-cache"})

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
            # 浏览器自动请求的站点图标：返回内联五角星 SVG，消除 404 console 噪音（@95）
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                   '<path fill="#f59e0b" d="M50 5 L60 36 L93 36 L66 55 L77 86 L50 67 L24 86 '
                   'L34 55 L7 36 L40 36 Z"/></svg>').encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Cache-Control", "max-age=86400")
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
        if rel.startswith("screenshot/"):
            # @1.3.29：skill 截图静态服务（优先部署目录 docs/images/，回退 SKILL_DIR）
            fname = rel.split("/", 1)[1]
            shot = DEPLOY_DIR / "docs" / "images" / fname
            if not shot.is_file():
                shot = SKILL_DIR / "docs" / "images" / fname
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
            def _ts_key(f):
                """从文件名提取时间戳作为排序键（文件名格式：launchpad.local.json.20261212-141039-968）"""
                ts_part = f.name.rsplit(".", 1)[-1]  # 20261212-141039-968
                return ts_part  # 字符串比较即可（YYYYMMDD-HHMMSS-mmm 格式天然有序）
            files = sorted(backup.glob(f"{LOCAL_JSON.name}.*"),
                           key=_ts_key, reverse=True)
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
            allowed = {k for k, *_ in DELEGATES} | {c.get("key") for c in _custom_items()}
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
        if rel == "api/backup-all":
            # @95 全量备份：配置 + 全部托管目录的 data/** 与 backup/*.json 打包 zip 下载
            buf = io.BytesIO()
            svc = _services()
            seen = set()
            total_files = 0

            def _pack(root_str, prefix):
                nonlocal total_files
                rp = Path(root_str).resolve()
                if rp in seen or not rp.is_dir():
                    return
                seen.add(rp)
                for sub in ("data", "backup"):
                    d = rp / sub
                    if not d.is_dir():
                        continue
                    for f in d.rglob("*"):
                        if not f.is_file() or total_files >= 4000:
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
            data = buf.getvalue()
            fname = f"starport-backup-{time.strftime('%Y%m%d-%H%M%S')}.zip"
            self._send_bytes(200, data, "application/zip",
                             {"Content-Disposition": f'attachment; filename="{fname}"'})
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
            olds = sorted(backup.glob(f"{p.name}.*"), key=lambda x: x.stat().st_mtime)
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
        if rel.startswith("api/start/"):
            key = rel[len("api/start/"):]
            res = _start_delegate(key)
            self._send_json(200 if res.get("ok") else 404, res)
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
            local = _load_local()
            # 重复检测：任一已有目录 resolve 后等于新目录才算重复（旧逻辑在空列表时误判恒重复，导致第一个目录永远加不进）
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
            local = _load_local()
            _clear_state()  # 先清旧位置状态文件（此时配置未变，路径指向旧目录）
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
            local = _load_local()
            if not any(_expand(str(d)).resolve() == p for d in (local.get("extra_dirs") or []) if d):
                self._err(404, "目录未在自定义目录列表中")
                return
            et = dict(local.get("ext_entry") or {})
            if entry:
                if entry.startswith(("/", "\\", ".")) or ".." in entry.replace("\\", "/").split("/"):
                    self._err(400, "入口需为目录内相对路径")
                    return
                if not (p / entry).is_file():
                    self._err(404, "入口文件不存在（目录内相对路径）")
                    return
                et[str(p)] = entry
            else:
                et.pop(str(p), None)
            if et:
                local["ext_entry"] = et
            else:
                local.pop("ext_entry", None)
            _save_local(local)
            self._send_json(200, {"ok": True})
            return
        if rel == "api/browsers":
            order = (body.get("order") or []) if isinstance(body, dict) else []
            if not isinstance(order, list) or any(not isinstance(x, str) for x in order):
                self._err(400, "order 需为浏览器 id 数组")
                return
            local = _load_local()
            local["browsers"] = order
            _save_local(local)
            self._send_json(200, {"ok": True, "order": order})
            return
        if rel == "api/card-browsers":
            # 卡片级专用浏览器：{name: 卡片 key, browser: 浏览器 id}；browser 为空 = 恢复跟随全局默认
            local = _load_local()
            mapping = dict(local.get("card_browsers") or {})
            name = (body.get("name") or "").strip() if isinstance(body, dict) else ""
            browser = (body.get("browser") or "").strip() if isinstance(body, dict) else ""
            if not name:
                self._err(400, "请提供卡片 key")
                return
            if browser:
                mapping[name] = browser
            else:
                mapping.pop(name, None)
            if mapping:
                local["card_browsers"] = mapping
            else:
                local.pop("card_browsers", None)
            _save_local(local)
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
            if opened and opened != "installing":
                _recent_add(name, label, url)  # @95 打开成功记最近（安装中不记）
            self._send_json(200, {"ok": opened != "", "pending": opened == "installing"})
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
            local = _load_local()
            custom = local.get("custom") or []
            used = {c.get("key") for c in custom} | set(_TEMPLATES)
            n = 2
            while f"{base}-{n}" in used:
                n += 1
            item = {"key": f"{base}-{n}", "base": base, "dir": str(p),
                    "added": time.strftime("%Y-%m-%d %H:%M")}
            name = (body.get("name") or "").strip()[:30]
            desc = (body.get("desc") or "").strip()[:80]
            if name:
                item["name"] = name
            if desc:
                item["desc"] = desc
            custom.append(item)
            local["custom"] = custom
            _save_local(local)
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
            local = _load_local()
            if key in _TEMPLATES:
                hidden = local.get("hidden") or []
                if key not in hidden:
                    hidden.append(key)
                local["hidden"] = hidden
                _save_local(local)
                self._send_json(200, {"ok": True, "hidden": True})
                return
            local["custom"] = [c for c in (local.get("custom") or []) if c.get("key") != key]
            _save_local(local)
            self._send_json(200, {"ok": True, "hidden": False})
            return
        if rel == "api/items/restore":
            local = _load_local()
            local["hidden"] = []
            _save_local(local)
            self._send_json(200, {"ok": True})
            return
        self._err(405, "未知端点")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET,PUT,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


# ── 安装探测：生成 launchpad.local.json ──
def cmd_init_local():
    local = _load_local()
    skills = dict(local.get("skills", {}))
    print("══ 星港发射台 · 技能目录探测 ══", flush=True)
    report = []
    for key, name, entry, desc, icon in STATIC:
        d = _pick_dir(entry, local, key)
        skills[key] = str(d.resolve()) if d else ""
        report.append(f"  {'✅' if d else '⬜'} 锦囊类 {name}: {d or '未找到（需安装技能或在 user-config.md 配 DIR）'}")
    for key, name, script, port, entry, desc, icon in DELEGATES:
        d = _pick_dir(script, local, key)
        skills[key] = str(d.resolve()) if d else ""
        report.append(f"  {'✅' if d else '⬜'} 委派类 {name}: {d or '未找到（需安装技能或在 user-config.md 配 DIR）'}")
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
        report.append(f"  {'✅' if d else '⬜'} 产物类 {name}: {d or '未找到（需安装技能或在 user-config.md 配 LAUNCH: artifact + DIR）'}")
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
            "· 咱们的技能产物（文章页/海报/幻灯/报告）会自动被「产物架」收录，不用丢到这里；\n"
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
    msg = "星港发射台启动自检失败：\n\n• " + "\n• ".join(problems) + (
        "\n\n建议：\n"
        "1) 双击桌面「星港发射台」启动器重新安装（会自动探测目录）\n"
        "2) 或对 AI 说「打开星港」让它帮你诊断\n"
        "3) 或双击 自助初始化.command 重新选目录"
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
            subprocess.run([
                "powershell", "-NoProfile", "-Command",
                f'[void](System.Windows.Forms.MessageBox]::Show("{msg}", "星港发射台启动失败", "OK", "Error"))'
            ], check=False)
        elif shutil.which("notify-send"):
            subprocess.run([
                "notify-send", "-u", "critical", "-t", "10000",
                "星港发射台启动失败", msg
            ], check=False)
    except Exception:
        pass
    sys.exit(1)


def main():
    _check_python()
    args = sys.argv[1:]
    if "--init-local" in args:
        cmd_init_local()
        return
    _assert_deploy_dir_ready()  # 部署目录自检：缺 launchpad.py / 页面缺失 → 弹框提示并中止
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
