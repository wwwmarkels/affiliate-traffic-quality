"""Teste de ponta a ponta: os publishers com fraude simulada precisam ser pegos."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from traffic_quality import cli, sample_data, scoring

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def scorecard(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("run")
    csv = tmp / "events.csv"
    sample_data.generate(seed=42).to_csv(csv, index=False)
    card = cli.run(csv, ROOT / "config.yaml", ROOT / "sql" / "queries.sql", tmp / "reports", tmp / "docs")
    return card.set_index("publisher_id"), tmp


def test_fraudes_simuladas_sao_bloqueadas(scorecard):
    card, _ = scorecard
    for pid in ["PID_1006", "PID_1007", "PID_1008"]:
        assert card.loc[pid, "status"] == "BLOQUEAR", pid


def test_click_spamming_vai_para_revisao(scorecard):
    card, _ = scorecard
    assert card.loc["PID_1009", "status"] == "REVISAR"


def test_publishers_limpos_ficam_ok(scorecard):
    card, _ = scorecard
    for pid in ["PID_1001", "PID_1002", "PID_1003", "PID_1005"]:
        assert card.loc[pid, "status"] == "OK", pid


def test_payout_em_risco_nunca_passa_do_payout(scorecard):
    card, _ = scorecard
    assert (card["payout_em_risco_brl"] <= card["payout_brl"]).all()


def test_saidas_sao_geradas(scorecard):
    _, tmp = scorecard
    for f in ["reports/publisher_scorecard.csv", "reports/report.md",
              "reports/payout_em_risco.png", "docs/index.html"]:
        assert (tmp / f).exists(), f


def test_status_respeita_limites_do_config():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))["status"]
    row = pd.Series({"pct_suspeito": 0.25, "alerta_conversao_alta": False, "pct_cliques_rajada": 0.0})
    assert scoring.decide_status(row, cfg) == "BLOQUEAR"
    row["pct_suspeito"] = 0.06
    assert scoring.decide_status(row, cfg) == "REVISAR"
    row["pct_suspeito"] = 0.0
    assert scoring.decide_status(row, cfg) == "OK"
