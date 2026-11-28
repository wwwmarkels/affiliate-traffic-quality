"""
Scorecard por publisher: junta performance (SQL) e sinais de fraude (Python)
e decide o status de cada publisher: OK, REVISAR ou BLOQUEAR.
"""

import re
import sqlite3
from pathlib import Path

import pandas as pd

from . import rules

STATUS_ORDER = {"BLOQUEAR": 0, "REVISAR": 1, "OK": 2}


def load_queries(path: Path) -> dict:
    """Separa um arquivo .sql em consultas nomeadas pelo comentário '-- name:'."""
    blocks = re.split(r"^-- name:\s*", Path(path).read_text(encoding="utf-8"), flags=re.M)[1:]
    queries = {}
    for block in blocks:
        name, _, body = block.partition("\n")
        queries[name.strip()] = body.strip()
    return queries


def performance(events: pd.DataFrame, queries: dict) -> pd.DataFrame:
    """Roda a consulta de performance no SQLite em memória."""
    with sqlite3.connect(":memory:") as con:
        events.to_sql("events", con, index=False)
        return pd.read_sql_query(queries["performance_por_publisher"], con)


def decide_status(row: pd.Series, s: dict) -> str:
    if row["pct_suspeito"] >= s["block_pct"]:
        return "BLOQUEAR"
    if (row["pct_suspeito"] >= s["review_pct"]
            or row["alerta_conversao_alta"]
            or row["pct_cliques_rajada"] >= s["burst_review_pct"]):
        return "REVISAR"
    return "OK"


def build_scorecard(events: pd.DataFrame, cfg: dict, queries: dict) -> tuple:
    """Devolve (scorecard por publisher, conversões marcadas)."""
    perf = performance(events, queries)
    df = rules.prepare(events)
    conv = rules.flag_conversions(df, cfg)
    df["click_burst"] = rules.click_burst(df, cfg["rules"]["burst_min_clicks"])

    fraud = conv.groupby("publisher_id").agg(
        conversoes_suspeitas=("suspicious", "sum"),
        ctit_rapido=("ctit_too_fast", "sum"),
        ip_concentrado=("ip_concentration", "sum"),
        click_id_duplicado=("duplicate_click_id", "sum"),
        geo_fora=("geo_mismatch", "sum"),
    )
    risk = conv[conv["suspicious"]].groupby("publisher_id")["payout_brl"].sum()
    burst = df.groupby("publisher_id")["click_burst"].mean().rename("pct_cliques_rajada")

    card = (perf.set_index("publisher_id")
                .join(fraud).join(risk.rename("payout_em_risco_brl")).join(burst)
                .fillna(0).reset_index())
    card["pct_suspeito"] = (card["conversoes_suspeitas"] / card["conversoes"].where(card["conversoes"] > 0)).fillna(0).round(3)
    card["pct_cliques_rajada"] = card["pct_cliques_rajada"].round(3)

    mediana = card["taxa_conversao_pct"].median()
    card["alerta_conversao_alta"] = card["taxa_conversao_pct"] > mediana * cfg["rules"]["cr_high_multiplier"]
    card["status"] = card.apply(decide_status, axis=1, s=cfg["status"])

    card["_ordem"] = card["status"].map(STATUS_ORDER)
    card = card.sort_values(["_ordem", "payout_em_risco_brl"], ascending=[True, False]).drop(columns="_ordem")
    return card.reset_index(drop=True), conv
