"""
Linha de comando.

Exemplos:
    python -m traffic_quality                      # usa os dados de exemplo
    python -m traffic_quality --input meus.csv     # analisa outro arquivo
    python -m traffic_quality --generate-sample    # recria data/events.csv
"""

import argparse
from pathlib import Path

import pandas as pd
import yaml

from . import report, sample_data, scoring

ROOT = Path(__file__).resolve().parents[2]


def run(input_csv: Path, config: Path, queries: Path, reports_dir: Path, docs_dir: Path) -> pd.DataFrame:
    cfg = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    events = pd.read_csv(input_csv, keep_default_na=False)
    card, _ = scoring.build_scorecard(events, cfg, scoring.load_queries(queries))

    reports_dir.mkdir(parents=True, exist_ok=True)
    card.to_csv(reports_dir / "publisher_scorecard.csv", index=False)
    charts = report.save_charts(card, cfg, reports_dir)
    report.write_markdown(card, cfg, reports_dir)
    report.write_html(card, cfg, charts, docs_dir / "index.html")
    return card


def main(argv=None):
    p = argparse.ArgumentParser(description="Analisa a qualidade de tráfego de afiliados.")
    p.add_argument("--input", type=Path, default=ROOT / "data" / "events.csv")
    p.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    p.add_argument("--queries", type=Path, default=ROOT / "sql" / "queries.sql")
    p.add_argument("--reports", type=Path, default=ROOT / "reports")
    p.add_argument("--docs", type=Path, default=ROOT / "docs")
    p.add_argument("--generate-sample", action="store_true", help="recria o dataset fictício antes de analisar")
    a = p.parse_args(argv)

    if a.generate_sample or not a.input.exists():
        a.input.parent.mkdir(parents=True, exist_ok=True)
        sample_data.generate().to_csv(a.input, index=False)
        print(f"Dataset fictício gerado em {a.input}")

    card = run(a.input, a.config, a.queries, a.reports, a.docs)
    s = report.summary(card)
    print(card[["publisher_id", "conversoes", "pct_suspeito", "pct_cliques_rajada", "status"]].to_string(index=False))
    print(f"\nPayout em risco: {report.brl(s['risco'])} ({s['pct_risco']:.1%})")
    print(f"Relatórios em {a.reports} · dashboard em {a.docs / 'index.html'}")


if __name__ == "__main__":
    main()
