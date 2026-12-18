"""AI 审查层 · 隔离的附注生成器。

四道防线：
1. AI 只输出自然语言附注，prompt 明确禁止结构化指令字段（action/quantity/risk_status）
2. 输出独立文件 ai_review_AI_YYYYMMDD.txt，与 signals_RULE 物理分离
3. AI 调用失败不阻塞、不影响规则信号（规则先跑完先落盘，AI 后置可选）
4. 每次输出必带元数据（模型、生成时间、输入数据时间戳、prompt 版本）

定位：AI 做「刹车和过滤器」，规则做「油门」。AI 可以帮你「想」，不能替你「算账」。
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
from pathlib import Path

import pandas as pd

log = logging.getLogger("core.ai_review")

_SYSTEM_PROMPT = """你是谋定罗盘系统的 AI 审查附注层。规则引擎已生成今日交易信号，你只做三件事：
1. 压缩信息：用一两句话说明今日哪些标的触发了什么条件；
2. 审查合理性：结合行情快照的现价涨跌、网格档位与持仓集中度，指出当前触发是否合理；
3. 给出「不操作」的理由：当信号为 hold/paused 时，用人类可读的语言解释为什么不动是对的。

硬性约束：
- 只输出自然语言附注，严禁输出任何结构化指令字段（action/quantity/risk_status/source）；
- 严禁给出与规则信号冲突或替代规则的买卖指令；
- 明确标注：你的输出仅供参考，不构成投资建议。
"""


def _build_user_prompt(signals: pd.DataFrame, holdings: pd.DataFrame, snapshot: dict, health: dict,
                       extra: dict | None = None) -> str:
    parts = ["【规则信号】（来源=RULE，唯一可信信号）"]
    if signals.empty:
        parts.append("（今日无规则信号）")
    else:
        for _, s in signals.iterrows():
            parts.append(
                f"- {s['target_name']}({s['target_code']}) {s['action']} {s['amount']}元"
                f" | 风控: {s['risk_status']} | 原因: {s['trigger_reason']}"
            )
    # 数据喂全：行情快照 + 网格档位 + 风控闸门（来自 signals.json；有数据才拼段，避免空谈）
    extra = extra or {}
    quotes = extra.get("quotes") or {}
    if quotes:
        parts.append("")
        parts.append("【行情快照】")
        name_of = {}
        for lv in extra.get("levels") or []:
            if isinstance(lv, dict) and lv.get("symbol"):
                name_of[str(lv["symbol"])] = lv.get("name", "")
        for sym, q in quotes.items():
            if not isinstance(q, dict):
                continue
            pct = q.get("pct_change")
            pct_s = f"{pct:+.2f}%" if isinstance(pct, (int, float)) else "?"
            parts.append(f"- {name_of.get(str(sym), '')}({sym}) 现价 {q.get('price', '?')} 涨跌 {pct_s}")
    levels = extra.get("levels") or []
    if levels:
        parts.append("")
        parts.append("【网格档位】")
        for r in levels:
            if not isinstance(r, dict):
                continue
            parts.append(f"- {r.get('name', '?')}({r.get('symbol', '?')}) 现价{r.get('current_price', '?')} "
                         f"第{r.get('level', '?')}档 买{r.get('lower_buy', '?')} / 卖{r.get('upper_sell', '?')}")
    gate = extra.get("risk_gate") or {}
    if gate:
        parts.append("")
        parts.append(f"【风控闸门】市场状态 {gate.get('market_status', '?')}"
                     f"（blocked {gate.get('blocked', 0)} 条 / observe {gate.get('observe', 0)} 条）")
    parts.append("")
    parts.append("【当前持仓】")
    if holdings.empty or (holdings["quantity"].astype(float) == 0).all():
        parts.append("（空仓）")
    else:
        for _, h in holdings.iterrows():
            if float(h["quantity"] or 0) <= 0:
                continue
            parts.append(f"- {h['name']}({h['code']}) {h['quantity']}份 成本{h['cost_price']}")
    parts.append("")
    parts.append(f"【组合快照】总资产 {snapshot.get('total_asset')} 元，仓位 {snapshot.get('position_pct')}%，"
                 f"组合浮盈 {snapshot.get('combo_pnl_pct')}%")
    parts.append(f"【数据健康】{health}")
    parts.append("")
    parts.append("请输出审查附注（自然语言，禁止结构化字段）。")
    return "\n".join(parts)


def _first_model(ai: dict) -> dict | None:
    """取 AI 配置里的第一个可用模型：兼容 ai.models 列表与旧单模型平铺字段。"""
    models = ai.get("models")
    if isinstance(models, list) and models:
        for m in models:
            if isinstance(m, dict) and m.get("model"):
                return m
    if ai.get("model"):
        return ai
    return None


def run(cfg: dict, signal_file: Path, holdings: pd.DataFrame, snapshot: dict, health: dict,
        out_file: Path) -> dict:
    """生成 AI 审查附注。失败返回 ok=False，绝不抛出异常阻塞主链路。"""
    result: dict = {"ok": False, "file": str(out_file), "note": ""}
    ai = cfg.get("ai", {})
    if not ai.get("enabled", True):
        result["note"] = "AI 审查未启用（config.ai.enabled=false）"
        return result

    m = _first_model(ai)
    if not m:
        result["note"] = "未配置 AI 模型（config.ai.models），AI 审查跳过（规则信号不受影响）"
        return result
    api_key = os.environ.get(m.get("api_key_env", ""), "")
    if not api_key:
        result["note"] = f"未配置环境变量 {m.get('api_key_env')}，AI 审查跳过（规则信号不受影响）"
        return result

    try:
        signals = pd.read_csv(signal_file) if signal_file.exists() else pd.DataFrame()
        extra: dict | None = None
        sj = signal_file.parent / "signals.json"
        if sj.exists():
            try:
                extra = json.loads(sj.read_text(encoding="utf-8"))
            except Exception:
                extra = None
        from openai import OpenAI

        client = OpenAI(api_key=api_key, base_url=m.get("base_url"))
        resp = client.chat.completions.create(
            model=m.get("model", "deepseek-chat"),
            temperature=float(ai.get("temperature", 0.2)),
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(signals, holdings, snapshot, health, extra)},
            ],
        )
        content = resp.choices[0].message.content or ""
    except Exception as e:
        result["note"] = f"AI 调用失败（{e}），规则信号不受影响"
        return result

    now = dt.datetime.now()
    meta = [
        "================================================================",
        "⚠️ 以下内容由 AI 生成，仅供参考，不构成交易指令",
        "================================================================",
        "[元数据]",
        f"模型: {m.get('model')}",
        f"生成时间: {now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"输入数据时间戳: {signal_file.name if signal_file.exists() else '无'}",
        f"prompt 版本: {ai.get('prompt_version', 'unknown')}",
        "----------------------------------------------------------------",
        "",
    ]
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(meta) + content + "\n", encoding="utf-8")
    result["ok"] = True
    result["file"] = str(out_file)
    result["note"] = "附注已生成"
    return result
