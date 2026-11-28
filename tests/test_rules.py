"""Testes de cada regra de fraude, com dados pequenos feitos à mão."""

import pandas as pd

from traffic_quality import rules


def make_events(rows):
    base = {"publisher_id": "PID_1", "inventory_type": "app", "ip": "1.1.1.1",
            "device": "android", "country": "BR", "payout_brl": 12.0}
    return rules.prepare(pd.DataFrame([{**base, **r} for r in rows]))


def test_ctit_rapido_marca_conversao_em_segundos():
    df = make_events([
        {"click_id": "a", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 10:00:05"},
        {"click_id": "b", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 11:00:00"},
    ])
    assert rules.ctit_too_fast(df, 10).tolist() == [True, False]


def test_ip_concentrado_marca_a_partir_do_limite():
    df = make_events([
        {"click_id": str(i), "click_time": "2026-11-01 10:00:00",
         "conversion_time": "2026-11-01 12:00:00", "ip": "9.9.9.9"} for i in range(3)
    ] + [{"click_id": "x", "click_time": "2026-11-01 10:00:00",
          "conversion_time": "2026-11-01 12:00:00", "ip": "8.8.8.8"}])
    assert rules.ip_concentration(df, 3).tolist() == [True, True, True, False]


def test_click_id_duplicado_mantem_o_primeiro():
    df = make_events([
        {"click_id": "dup", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 12:00:00"},
        {"click_id": "dup", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 12:00:00"},
    ])
    assert rules.duplicate_click_id(df).tolist() == [False, True]


def test_geo_fora_da_campanha():
    df = make_events([
        {"click_id": "a", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 12:00:00", "country": "BR"},
        {"click_id": "b", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 12:00:00", "country": "VN"},
    ])
    assert rules.geo_mismatch(df, ["BR", "MX"]).tolist() == [False, True]


def test_rajada_de_cliques_por_ip():
    df = make_events([
        {"click_id": str(i), "click_time": "2026-11-01 10:00:00", "conversion_time": "", "ip": "7.7.7.7"}
        for i in range(10)
    ] + [{"click_id": "solo", "click_time": "2026-11-01 10:00:00", "conversion_time": "", "ip": "6.6.6.6"}])
    flags = rules.click_burst(df, 10)
    assert flags.sum() == 10 and not flags.iloc[-1]


def test_conversao_limpa_nao_e_suspeita():
    cfg = {"rules": {"ctit_min_seconds": 10, "ip_max_conversions": 3},
           "campaign": {"allowed_countries": ["BR"]}}
    df = make_events([
        {"click_id": "ok", "click_time": "2026-11-01 10:00:00", "conversion_time": "2026-11-01 13:00:00"},
    ])
    assert not rules.flag_conversions(df, cfg)["suspicious"].any()
