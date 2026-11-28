"""
Regras de detecção de fraude.

Cada função recebe os eventos e devolve uma coluna True/False dizendo
se o evento é suspeito por aquele motivo. Assim cada regra pode ser
testada sozinha (ver tests/test_rules.py).
"""

import pandas as pd


def prepare(events: pd.DataFrame) -> pd.DataFrame:
    """Converte datas e calcula o CTIT (click-to-install time) em segundos."""
    df = events.copy()
    df["click_time"] = pd.to_datetime(df["click_time"])
    df["conversion_time"] = pd.to_datetime(df["conversion_time"].replace("", None))
    df["converted"] = df["conversion_time"].notna()
    df["ctit_s"] = (df["conversion_time"] - df["click_time"]).dt.total_seconds()
    return df


def ctit_too_fast(conv: pd.DataFrame, min_seconds: float) -> pd.Series:
    """Click injection: conversão poucos segundos após o clique."""
    return conv["ctit_s"] < min_seconds


def ip_concentration(conv: pd.DataFrame, max_conversions: int) -> pd.Series:
    """Click farm: muitas conversões do mesmo IP dentro do mesmo publisher."""
    per_ip = conv.groupby(["publisher_id", "ip"])["click_id"].transform("count")
    return per_ip >= max_conversions


def duplicate_click_id(conv: pd.DataFrame) -> pd.Series:
    """Conversão duplicada: o mesmo click_id aparece de novo."""
    return conv.duplicated("click_id", keep="first")


def geo_mismatch(conv: pd.DataFrame, allowed_countries: list) -> pd.Series:
    """Conversão vinda de um país que não faz parte da campanha."""
    return ~conv["country"].isin(allowed_countries)


def click_burst(clicks: pd.DataFrame, min_clicks: int) -> pd.Series:
    """Click spamming: rajada de cliques do mesmo IP no mesmo publisher."""
    per_ip = clicks.groupby(["publisher_id", "ip"])["click_id"].transform("count")
    return per_ip >= min_clicks


CONVERSION_RULES = ["ctit_too_fast", "ip_concentration", "duplicate_click_id", "geo_mismatch"]


def flag_conversions(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Aplica todas as regras de conversão e marca a coluna `suspicious`."""
    r = cfg["rules"]
    conv = df[df["converted"]].copy()
    conv["ctit_too_fast"] = ctit_too_fast(conv, r["ctit_min_seconds"])
    conv["ip_concentration"] = ip_concentration(conv, r["ip_max_conversions"])
    conv["duplicate_click_id"] = duplicate_click_id(conv)
    conv["geo_mismatch"] = geo_mismatch(conv, cfg["campaign"]["allowed_countries"])
    conv["suspicious"] = conv[CONVERSION_RULES].any(axis=1)
    return conv
