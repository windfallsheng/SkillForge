# -*- coding: utf-8 -*-
"""谋定 · 访问控制（纯逻辑，无 Streamlit 依赖，可独立测试）

三件套（均在 .auth/ 下，.gitignore 已排除）：
- admin.hash    主密码：PBKDF2-HMAC-SHA256（20 万次迭代 + 16 字节随机盐），绝无明文
- guest.json    访客通行码：6 位数字，30 分钟 TTL，多码共存（上限 5 个），逐个作废
- lock.json     防爆破（per-IP 分桶）：单个 IP 连续 5 次失败锁该 IP（指数退避 10 分钟起倍增，24 小时封顶），谁撞锁谁、不误伤主人；跨会话有效（按磁盘文件计）

另有两份审计与登录态文件：
- login_history.json  登录历史（成/败都记）：时间、身份、IP、归属地、UA；环形保留 50 条
- session.guests.json guest 登录槽（多端并存，上限 10 槽，超出踢最老）

主密码首次启动引导设置；通行码由管理员在看板「🎫 访客通行」面板一键生成。
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # 部署目录根
AUTH_DIR = ROOT / ".auth"

# 门槛参数
MAX_FAILS = 5          # 连续失败次数上限
LOCK_SECONDS = 600     # 首轮锁定时长（秒）
LOCK_MAX_SECONDS = 86400  # 指数退避封顶（秒）= 24 小时
GUEST_TTL = 1800       # 通行码有效期（秒）= 30 分钟
GUEST_MAX = 5           # 通行码同时生效数量上限

# 登录态（角色分槽）：
# - admin 单槽互踢（session.json）：同一时间仅一个主账号在线，新登录覆盖旧槽 = 旧端互踢
# - guest 多端并存（session.guests.json）：访客只读且短命，各端独立槽，互不干扰、也动不了主人
SESSION_TTL = 7 * 24 * 3600   # 登录态有效期（秒）= 7 天；admin 滑动续期
HISTORY_MAX = 200             # 登录历史环形保留条数（攻击期流水刷不掉真实记录）
GUEST_SLOT_MAX = 10           # guest 同时在线槽数上限，超出踢最老
GLOBAL_ALERT_FAILS = 30       # 24h 全站失败达此数 → 保护模式（登录页强警示，不锁任何人）
ALERT_WINDOW = 24 * 3600      # 攻击摘要统计窗口（秒）
IP_FAIL_WINDOW = 1800         # per-IP 失败计数窗口：30 分钟无新失败自动清零

# ── 文件句柄 ────────────────────────────────────────────────
def _admin_file() -> Path:
    return AUTH_DIR / "admin.hash"

def _guest_file() -> Path:
    return AUTH_DIR / "guest.json"

def _lock_file() -> Path:
    return AUTH_DIR / "lock.json"

def _session_file() -> Path:
    return AUTH_DIR / "session.json"

def _guest_slots_file() -> Path:
    return AUTH_DIR / "session.guests.json"

def _history_file() -> Path:
    return AUTH_DIR / "login_history.json"

def _atomic_write(path: Path, data: bytes) -> None:
    AUTH_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)

# ── 哈希工具 ────────────────────────────────────────────────
def _hash(secret: str, salt: bytes | None = None) -> tuple[str, str]:
    """返回 (salt_hex, hash_hex)。PBKDF2-HMAC-SHA256，20 万次迭代。"""
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, 200_000)
    return salt.hex(), digest.hex()

def _verify(secret: str, salt_hex: str, hash_hex: str) -> bool:
    try:
        digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), bytes.fromhex(salt_hex), 200_000)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), hash_hex)

# ── 主密码 ─────────────────────────────────────────────────
def admin_exists() -> bool:
    return _admin_file().exists()

def set_admin(password: str) -> None:
    if len(password) < 6:
        raise ValueError("主密码至少 6 位")
    salt_hex, hash_hex = _hash(password)
    _atomic_write(_admin_file(), f"{salt_hex}${hash_hex}".encode("utf-8"))

def ensure_admin_from_env() -> bool:
    """部署预置：MENTOR_ADMIN_PASSWORD 环境变量是主人的最终权威。

    - 无 admin.hash → 用环境变量落盘：首次启动即锁定、设置页不出现，杜绝「先到先得」
    - admin.hash 与环境变量不一致 → 环境变量覆盖：被抢先设置时，主人设变量重启即夺回
    - 环境变量未设置或过短（<6 位）→ 不动，走首次引导设置页
    返回是否发生写入。
    """
    env = os.environ.get("MENTOR_ADMIN_PASSWORD", "").strip()
    if len(env) < 6:
        return False
    if not admin_exists() or not verify_admin(env):
        set_admin(env)
        return True
    return False


def verify_admin(password: str) -> bool:
    f = _admin_file()
    if not f.exists():
        return False
    try:
        salt_hex, hash_hex = f.read_text(encoding="utf-8").strip().split("$", 1)
    except ValueError:
        return False
    return _verify(password, salt_hex, hash_hex)

# ── 访客通行码（多码共存：最多 GUEST_MAX 个同时生效） ─────
def _read_guest_codes() -> list[dict]:
    """读取生效中的通行码清单（兼容旧单码格式），惰性清理过期码。"""
    f = _guest_file()
    if not f.exists():
        return []
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (ValueError, json.JSONDecodeError):
        return []
    now = time.time()
    raw = d.get("codes") if isinstance(d, dict) and "codes" in d else ([d] if "hash" in d else [])
    codes = [c for c in raw if isinstance(c, dict) and float(c.get("expires_at", 0)) > now]
    if codes != raw:
        _write_guest_codes(codes)  # 清理落盘
    return codes

def _write_guest_codes(codes: list[dict]) -> None:
    _atomic_write(_guest_file(), json.dumps({"codes": codes}).encode("utf-8"))

def guest_status() -> list[dict]:
    """生效中通行码状态清单：[{id, created_at, expires_at, remaining, suffix, code}]；无则空列表。
    code 为明文（@107 起留档，供管理页登录人随时查看/复制；旧码无此字段返回 None）。"""
    now = time.time()
    return [{"id": c.get("id") or str(c.get("created_at", 0)),
             "created_at": c.get("created_at", 0), "expires_at": c.get("expires_at", 0),
             "remaining": int(c.get("expires_at", 0) - now),
             "suffix": str(c.get("suffix", "??")),
             "code": c.get("code")}
            for c in _read_guest_codes()]

def issue_guest(ttl_seconds: int = GUEST_TTL) -> str | None:
    """生成 6 位数字通行码追加进清单，返回明文；已达上限返回 None。
    @107 起同时留明文 code 字段：管理页登录人可随时查看/复制（.auth/ 600 权限不落日志）。"""
    codes = _read_guest_codes()
    if len(codes) >= GUEST_MAX:
        return None
    code = f"{secrets.randbelow(1_000_000):06d}"
    salt_hex, hash_hex = _hash(code)
    codes.append({"id": secrets.token_hex(8), "salt": salt_hex, "hash": hash_hex,
                  "code": code, "suffix": code[-2:], "created_at": int(time.time()),
                  "expires_at": int(time.time() + ttl_seconds)})
    _write_guest_codes(codes)
    return code

def verify_guest(code: str) -> bool:
    """任一通行码未过期且匹配即通过。"""
    for c in _read_guest_codes():
        if _verify(code, c.get("salt", ""), c.get("hash", "")):
            return True
    return False

def revoke_guest(code_id: str) -> None:
    """按唯一 id 作废指定通行码（旧格式无 id 的码按创建时间戳兜底）。"""
    _write_guest_codes([c for c in _read_guest_codes()
                        if (c.get("id") or str(c.get("created_at", 0))) != code_id])


def update_guest_expiry(code_id: str, ttl_seconds: int) -> bool:
    """@108-fix 按 id 调整单个通行码有效期（从当前时刻重新起算）；找到并更新返回 True。"""
    codes = _read_guest_codes()
    for c in codes:
        if (c.get("id") or str(c.get("created_at", 0))) == code_id:
            c["expires_at"] = int(time.time() + ttl_seconds)
            _write_guest_codes(codes)
            return True
    return False

def verify_guest_ttl(code: str) -> int | None:
    """匹配通行码则返回剩余有效秒数（供登录时定会话时长）；无匹配返回 None。"""
    now = time.time()
    for c in _read_guest_codes():
        if _verify(code, c.get("salt", ""), c.get("hash", "")):
            remaining = int(float(c.get("expires_at", 0)) - now)
            return remaining if remaining > 0 else None
    return None

# ── 登录态（角色分槽：admin 单槽互踢，guest 多端并存） ──────
def _sha256(secret: str) -> str:
    """会话令牌是高熵随机数，SHA-256 足够；不需要 PBKDF2 慢哈希。"""
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()

def _read_guest_slots() -> dict:
    f = _guest_slots_file()
    if not f.exists():
        return {}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (ValueError, json.JSONDecodeError):
        return {}

def _write_guest_slots(slots: dict) -> None:
    _atomic_write(_guest_slots_file(), json.dumps(slots).encode("utf-8"))

def issue_session(role: str, ttl: int, ip: str = "", ua: str = "", region: str = "") -> str:
    """签发登录态。

    - admin：单槽覆盖 = 旧端互踢（session.json，槽内记 ip/ua/region 供被踢端亮出接管者）
    - guest：多端并存（session.guests.json），上限 GUEST_SLOT_MAX，超出踢最老
    返回明文 token（仅此一次可见）；服务端只存 SHA-256 与元数据。
    """
    token = secrets.token_hex(32)
    meta = {
        "token_hash": _sha256(token),
        "role": role,
        "expires_at": int(time.time() + ttl),
        "created_at": int(time.time()),
        "ip": ip or "",
        "ua": ua or "",
        "region": region or "",
    }
    if role == "admin":
        _atomic_write(_session_file(), json.dumps(meta).encode("utf-8"))
    else:
        slots = _read_guest_slots()
        now = time.time()
        slots = {k: v for k, v in slots.items() if float(v.get("expires_at", 0)) > now}
        slots[meta["token_hash"]] = meta
        if len(slots) > GUEST_SLOT_MAX:
            oldest = min(slots, key=lambda k: float(slots[k].get("created_at", 0)))
            del slots[oldest]
        _write_guest_slots(slots)
    return token

def validate_session(token: str, renew_ttl: int = SESSION_TTL) -> str | None:
    """校验登录态令牌：通过返回 role；已过期 / 被新登录顶替返回 None。

    - admin 单槽：滑动续期，剩余不足 6 天时续满 7 天
    - guest 多槽：不续期，到期即失效
    """
    if not token:
        return None
    token_hash = _sha256(token)
    f = _session_file()
    if f.exists():
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError):
            d = None
        if isinstance(d, dict) and hmac.compare_digest(str(d.get("token_hash", "")), token_hash):
            now = time.time()
            expires_at = float(d.get("expires_at", 0))
            if expires_at > now and str(d.get("role", "")) == "admin":
                if expires_at - now < renew_ttl - 24 * 3600:
                    d["expires_at"] = int(now + renew_ttl)  # 滑动续期落盘
                    _atomic_write(_session_file(), json.dumps(d).encode("utf-8"))
                return "admin"
            return None  # 槽是自己的但已过期
    slot = _read_guest_slots().get(token_hash)
    if slot and float(slot.get("expires_at", 0)) > time.time():
        return str(slot.get("role", "guest"))
    return None

def revoke_session(token: str) -> None:
    """退出登录：hash 匹配才清槽（防止误删他人刚签的新会话）；admin 槽与 guest 槽都查。"""
    if not token:
        return
    token_hash = _sha256(token)
    f = _session_file()
    if f.exists():
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError):
            d = None
        if isinstance(d, dict) and hmac.compare_digest(str(d.get("token_hash", "")), token_hash):
            f.unlink()
            return
    slots = _read_guest_slots()
    if token_hash in slots:
        del slots[token_hash]
        _write_guest_slots(slots)

def kick_info() -> dict | None:
    """本端被踢后读取：当前 admin 槽的接管者（时间/IP/归属地/UA）。"""
    f = _session_file()
    if not f.exists():
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (ValueError, json.JSONDecodeError):
        return None
    if not isinstance(d, dict):
        return None
    return {"ts": int(float(d.get("created_at", 0))),
            "ip": str(d.get("ip", "")),
            "ua": str(d.get("ua", "")),
            "region": str(d.get("region", ""))}

def guest_sessions() -> list[dict]:
    """当前在线访客清单（新在前）：[{ip, region, ua, created_at, expires_at}]。"""
    now = time.time()
    return sorted(
        [v for v in _read_guest_slots().values() if float(v.get("expires_at", 0)) > now],
        key=lambda v: float(v.get("created_at", 0)), reverse=True)

# ── 登录历史（审计账本：成/败都记） ────────────────────────
def login_history_raw() -> list[dict]:
    """落盘原样（时间序，旧 → 新）。"""
    f = _history_file()
    if not f.exists():
        return []
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return [e for e in d if isinstance(e, dict)] if isinstance(d, list) else []
    except (ValueError, json.JSONDecodeError):
        return []

def login_history() -> list[dict]:
    """最近登录事件（新在前）。"""
    return login_history_raw()[::-1]

def record_login(role: str, ip: str = "", ua: str = "", success: bool = True, region: str = "",
                reason: str = "") -> dict:
    """记一条登录事件（环形保留 HISTORY_MAX 条），返回本条记录。

    reason 取值：\"\"（成功）/ "bad-password"（密码错）/ "bad-slider"（拼图未过，不计防爆破）。
    """
    entry = {"ts": int(time.time()), "role": role, "ip": ip or "",
             "region": region or "", "ua": ua or "", "success": bool(success),
             "reason": reason or ""}
    hist = login_history_raw()
    hist.append(entry)
    if len(hist) > HISTORY_MAX:
        hist = hist[-HISTORY_MAX:]
    _atomic_write(_history_file(), json.dumps(hist).encode("utf-8"))
    return entry

def last_login(role: str) -> dict | None:
    """该身份最近一次成功登录（调用方须在本次登录记入历史之前调用）。"""
    for e in login_history():
        if e.get("success") and e.get("role") == role:
            return e
    return None

def last_failed_login() -> dict | None:
    """最近一次失败登录（供登录页警示）。"""
    for e in login_history():
        if not e.get("success"):
            return e
    return None

# ── 防爆破锁（per-IP 分桶，跨会话：按磁盘文件计） ────────────
# lock.json v2 结构：{"by_ip": {ip: {"fails": n, "locked_until": ts, "strikes": n, "last_fail_ts": ts}}}
# 旧版全局单桶 {fails, locked_until, strikes} 自动迁移：旧全站锁直接丢弃——
# 全局锁会把主人也锁在门外（反向 DoS），per-IP 锁已足够挡住单源撞库，分布式撞库由
# 滑块验证码 + PBKDF2 慢哈希兜底，24h 全站失败量由 attack_summary 观察并触发保护模式警示。
def _read_lock() -> dict:
    f = _lock_file()
    d = {}
    if f.exists():
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError):
            d = {}
    if not isinstance(d, dict) or not isinstance(d.get("by_ip"), dict):
        d = {"by_ip": {}}
    # 惰性清理：锁过期且失败计数超窗的桶直接丢弃
    now = time.time()
    for ip, v in list(d["by_ip"].items()):
        if not isinstance(v, dict):
            d["by_ip"].pop(ip, None)
            continue
        if int(v.get("locked_until", 0)) <= now and now - int(v.get("last_fail_ts", 0)) > IP_FAIL_WINDOW:
            d["by_ip"].pop(ip, None)
    return d

def _write_lock(d: dict) -> None:
    _atomic_write(_lock_file(), json.dumps(d).encode("utf-8"))

def ip_fails(ip: str) -> int:
    """该 IP 当前未触发锁定的失败计数（登录页提示用）。"""
    b = _read_lock()["by_ip"].get(ip or "")
    return int(b.get("fails", 0)) if b else 0

def lock_remaining(ip: str = "") -> int:
    """该 IP 锁定剩余秒数；未锁定返回 0。"""
    if not ip:
        return 0
    b = _read_lock()["by_ip"].get(ip)
    if not b:
        return 0
    return max(0, int(b.get("locked_until", 0)) - int(time.time()))

def locked_ips() -> list[dict]:
    """当前被锁 IP 清单（管理页展示/解锁用）。"""
    now = time.time()
    out = []
    for ip, v in _read_lock()["by_ip"].items():
        if int(v.get("locked_until", 0)) > now:
            out.append({"ip": ip, "fails": int(v.get("fails", 0)),
                        "locked_until": int(v.get("locked_until", 0)),
                        "strikes": int(v.get("strikes", 0))})
    return out

def record_failure(ip: str = "") -> int:
    """记一次密码失败；该 IP 达阈值 → 锁该 IP（不锁别人）。返回该 IP 锁定剩余秒数。

    指数退避：每被锁一轮 strikes+1，时长 10 分钟 × 2^(strikes-1)，24 小时封顶。
    慢性撞库（锁完撞、撞完锁）会越拖越慢；该 IP 登录成功 reset_lock(ip) 才清零。
    """
    d = _read_lock()
    key = ip or ""
    b = d["by_ip"].get(key)
    if b is None:
        b = {"fails": 0, "locked_until": 0, "strikes": 0, "last_fail_ts": 0}
    b["fails"] = int(b.get("fails", 0)) + 1
    b["last_fail_ts"] = int(time.time())
    if b["fails"] >= MAX_FAILS:
        strikes = int(b.get("strikes", 0)) + 1
        duration = min(LOCK_SECONDS * (2 ** (strikes - 1)), LOCK_MAX_SECONDS)
        b["locked_until"] = int(time.time()) + duration
        b["strikes"] = strikes
        b["fails"] = 0
    d["by_ip"][key] = b
    _write_lock(d)
    return max(0, int(b.get("locked_until", 0)) - int(time.time()))

def reset_lock(ip: str | None = None) -> None:
    """登录成功清零：ip 给定时只清该 IP 桶；None 清全部（管理页「解锁全部」）。"""
    d = _read_lock()
    if ip:
        d["by_ip"].pop(ip, None)
    else:
        d["by_ip"] = {}
    _write_lock(d)

# ── 攻击摘要（管理页安全区块 / 登录后提醒横幅的数据源） ─────────
def attack_summary() -> dict:
    """24h 失败登录聚合：总失败数 + 来源 IP 排行（含归属地与锁定状态）+ 保护模式。

    从 login_history 聚合（时间戳天然支持窗口），不另维护观察计数。
    """
    now = time.time()
    cutoff = now - ALERT_WINDOW
    fails = [e for e in login_history_raw()
             if not e.get("success") and float(e.get("ts", 0)) > cutoff]
    by_ip: dict = {}
    for e in fails:
        ip = str(e.get("ip", "") or "")
        g = by_ip.setdefault(ip, {"fails": 0, "last_ts": 0, "region": ""})
        g["fails"] += 1
        ts = float(e.get("ts", 0))
        if ts > g["last_ts"]:
            g["last_ts"] = ts
            g["region"] = str(e.get("region", ""))
    locks = {b["ip"]: b for b in locked_ips()}
    top = []
    for ip, g in sorted(by_ip.items(), key=lambda kv: -kv[1]["fails"])[:8]:
        top.append({"ip": ip, "fails": g["fails"], "last_ts": int(g["last_ts"]),
                    "region": g["region"],
                    "locked_until": locks.get(ip, {}).get("locked_until", 0)})
    return {"fails_24h": len(fails), "top_ips": top,
            "mode": "alert" if len(fails) >= GLOBAL_ALERT_FAILS else "normal"}

def security_mode() -> str:
    """当前安全态势：normal 正常 / alert 保护模式（24h 失败 ≥ GLOBAL_ALERT_FAILS，仅警示）。"""
    return attack_summary()["mode"]
