"""
Saídas do analisador: gráficos PNG, relatório em markdown, scorecard em CSV
e um dashboard HTML (docs/index.html, publicado no GitHub Pages).
"""

import base64
import html
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

COLORS = {"OK": "#34D399", "REVISAR": "#FBBF24", "BLOQUEAR": "#F87171"}
RULE_LABELS = {
    "ctit_rapido": "CTIT < limite (click injection)",
    "ip_concentrado": "IP concentrado (click farm)",
    "click_id_duplicado": "click_id duplicado",
    "geo_fora": "País fora da campanha",
}


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", alpha=0.2)


def save_charts(card: pd.DataFrame, cfg: dict, out: Path) -> list:
    out.mkdir(parents=True, exist_ok=True)
    colors = card["status"].map(COLORS)
    files = []

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(card["publisher_id"], card["pct_suspeito"] * 100, color=colors)
    ax.axvline(cfg["status"]["review_pct"] * 100, ls="--", color=COLORS["REVISAR"], lw=1, label="revisar")
    ax.axvline(cfg["status"]["block_pct"] * 100, ls="--", color=COLORS["BLOQUEAR"], lw=1, label="bloquear")
    ax.set_xlabel("% de conversões suspeitas")
    ax.set_title("Qualidade de tráfego por publisher")
    ax.invert_yaxis(); ax.legend(frameon=False); _style(ax)
    fig.tight_layout(); f = out / "pct_suspeito_por_publisher.png"; fig.savefig(f, dpi=150); plt.close(fig); files.append(f)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.bar(card["publisher_id"], card["payout_brl"], color="#60A5FA", label="payout total")
    ax.bar(card["publisher_id"], card["payout_em_risco_brl"], color=COLORS["BLOQUEAR"], label="payout em risco")
    ax.set_ylabel("R$"); ax.set_title("Payout total vs. payout em risco")
    ax.tick_params(axis="x", rotation=30); ax.legend(frameon=False); _style(ax)
    fig.tight_layout(); f = out / "payout_em_risco.png"; fig.savefig(f, dpi=150); plt.close(fig); files.append(f)

    totals = card[list(RULE_LABELS)].sum().rename(RULE_LABELS).sort_values()
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.barh(totals.index, totals.values, color="#A78BFA")
    ax.set_xlabel("conversões marcadas"); ax.set_title("Sinais de fraude encontrados")
    _style(ax)
    fig.tight_layout(); f = out / "sinais_de_fraude.png"; fig.savefig(f, dpi=150); plt.close(fig); files.append(f)
    return files


def summary(card: pd.DataFrame) -> dict:
    total = float(card["payout_brl"].sum())
    risk = float(card["payout_em_risco_brl"].sum())
    return {
        "publishers": len(card),
        "cliques": int(card["cliques"].sum()),
        "conversoes": int(card["conversoes"].sum()),
        "payout": total,
        "risco": risk,
        "pct_risco": risk / total if total else 0.0,
        "bloquear": int((card["status"] == "BLOQUEAR").sum()),
        "revisar": int((card["status"] == "REVISAR").sum()),
    }


def num(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


def brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


TABLE_COLS = ["publisher_id", "inventory_type", "cliques", "conversoes", "taxa_conversao_pct",
              "pct_suspeito", "pct_cliques_rajada", "payout_em_risco_brl", "status"]


def write_markdown(card: pd.DataFrame, cfg: dict, out: Path):
    s = summary(card)
    r, st = cfg["rules"], cfg["status"]
    md = f"""# Relatório de qualidade de tráfego

> Dados fictícios. Gerado em {date.today():%d/%m/%Y}.

| Publishers | Cliques | Conversões | Payout | Payout em risco | Bloquear | Revisar |
|---:|---:|---:|---:|---:|---:|---:|
| {s['publishers']} | {s['cliques']:,} | {s['conversoes']:,} | {brl(s['payout'])} | {brl(s['risco'])} ({s['pct_risco']:.1%}) | {s['bloquear']} | {s['revisar']} |

## Scorecard por publisher

{card[TABLE_COLS].to_markdown(index=False)}

## Regras aplicadas

- CTIT menor que {r['ctit_min_seconds']}s: possível click injection.
- {r['ip_max_conversions']} ou mais conversões no mesmo IP: possível click farm.
- `click_id` duplicado: conversão contada duas vezes.
- País fora de {', '.join(cfg['campaign']['allowed_countries'])}: tráfego fora do geo contratado.
- {r['burst_min_clicks']} ou mais cliques do mesmo IP: rajada de cliques (click spamming).
- Taxa de conversão {r['cr_high_multiplier']:.0f}x acima da mediana: alerta.

Status: `REVISAR` a partir de {st['review_pct']:.0%} de conversões suspeitas ou {st['burst_review_pct']:.0%} de cliques em rajada; `BLOQUEAR` a partir de {st['block_pct']:.0%}.

![Qualidade de tráfego](pct_suspeito_por_publisher.png)

![Payout em risco](payout_em_risco.png)

![Sinais de fraude](sinais_de_fraude.png)
"""
    (out / "report.md").write_text(md, encoding="utf-8")


def _img(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def write_html(card: pd.DataFrame, cfg: dict, charts: list, out_file: Path):
    s = summary(card)
    rows = []
    for _, r in card.iterrows():
        rows.append(
            f"<tr><td class='mono'>{html.escape(r['publisher_id'])}</td>"
            f"<td>{html.escape(r['inventory_type'])}</td>"
            f"<td class='n'>{num(r['cliques'])}</td><td class='n'>{num(r['conversoes'])}</td>"
            f"<td class='n'>{r['taxa_conversao_pct']:.2f}%</td>"
            f"<td class='n'>{r['pct_suspeito']*100:.1f}%</td><td class='n'>{r['pct_cliques_rajada']*100:.1f}%</td>"
            f"<td class='n'>{brl(r['payout_em_risco_brl'])}</td>"
            f"<td><span class='pill {r['status'].lower()}'>{r['status']}</span></td></tr>")
    imgs = "".join(f"<figure><img src='{_img(p)}' alt='{p.stem}'></figure>" for p in charts)
    page = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Affiliate Traffic Quality · Dashboard</title>
<style>
:root{{--bg:#05080f;--panel:#0b1220;--line:#1e3a5f;--tx:#e6edf7;--mut:#7d8ba5;--cy:#22d3ee;--gn:#34d399;--yl:#fbbf24;--rd:#f87171}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
background-image:linear-gradient(var(--panel) 1px,transparent 1px),linear-gradient(90deg,var(--panel) 1px,transparent 1px);background-size:44px 44px}}
.wrap{{max-width:1100px;margin:0 auto;padding:40px 20px}}
.mono,code{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
.path{{color:var(--mut);font-size:13px}}.path b{{color:var(--cy);font-weight:400}}
h1{{font-size:34px;margin:8px 0 4px}}.sub{{color:var(--mut);margin:0 0 28px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:12px;margin-bottom:28px}}
.kpi{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;border-left:4px solid var(--cy)}}
.kpi .k{{color:var(--mut);font-size:12px;font-family:ui-monospace,monospace}}.kpi .v{{white-space:nowrap;font-size:22px;font-weight:700;font-family:ui-monospace,monospace}}
.kpi.red{{border-left-color:var(--rd)}}.kpi.red .v{{color:var(--rd)}}.kpi.yl{{border-left-color:var(--yl)}}.kpi.yl .v{{color:var(--yl)}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;margin-bottom:24px;overflow:hidden}}
.card h2{{margin:0;padding:12px 18px;font-size:14px;font-family:ui-monospace,monospace;color:var(--mut);border-bottom:1px solid var(--line);background:#111a2e}}
.card h2::before{{content:"● ● ●  ";color:var(--rd);letter-spacing:-2px}}
.scroll{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-size:14px}}
th,td{{padding:10px 14px;border-bottom:1px solid #13213a;text-align:left;white-space:nowrap}}th{{color:var(--mut);font-weight:500;font-size:12px}}
td.n{{text-align:right;font-family:ui-monospace,monospace}}
.pill{{padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;font-family:ui-monospace,monospace}}
.pill.ok{{background:#0f2e24;color:var(--gn)}}.pill.revisar{{background:#33270a;color:var(--yl)}}.pill.bloquear{{background:#3a1414;color:var(--rd)}}
figure{{margin:0;padding:16px;background:#fff;border-bottom:1px solid var(--line)}}figure img{{width:100%;display:block}}
ul{{margin:0;padding:16px 36px;color:var(--tx)}}li{{margin:6px 0}}
footer{{color:var(--mut);font-size:13px;margin-top:30px}}a{{color:var(--cy)}}
</style></head><body><div class="wrap">
<div class="path mono">~/affiliate-traffic-quality/<b>dashboard</b></div>
<h1>Affiliate Traffic Quality</h1>
<p class="sub">Performance e detecção de fraude por publisher · {html.escape(cfg['campaign']['name'])} · dados fictícios</p>
<div class="kpis">
<div class="kpi"><div class="k">publishers</div><div class="v">{s['publishers']}</div></div>
<div class="kpi"><div class="k">cliques</div><div class="v">{num(s['cliques'])}</div></div>
<div class="kpi"><div class="k">conversões</div><div class="v">{num(s['conversoes'])}</div></div>
<div class="kpi"><div class="k">payout</div><div class="v">R$ {num(s['payout'])}</div></div>
<div class="kpi red"><div class="k">em risco</div><div class="v">{s['pct_risco']*100:.1f}%</div></div>
<div class="kpi red"><div class="k">bloquear</div><div class="v">{s['bloquear']}</div></div>
<div class="kpi yl"><div class="k">revisar</div><div class="v">{s['revisar']}</div></div>
</div>
<div class="card"><h2>scorecard.csv</h2><div class="scroll"><table>
<tr><th>publisher</th><th>inventário</th><th>cliques</th><th>conversões</th><th>CR</th><th>% suspeito</th><th>% rajada</th><th>payout em risco</th><th>status</th></tr>
{''.join(rows)}
</table></div></div>
<div class="card"><h2>charts/</h2>{imgs}</div>
<div class="card"><h2>rules.yaml</h2><ul>
<li><b>CTIT</b> menor que {cfg['rules']['ctit_min_seconds']}s: click injection.</li>
<li><b>{cfg['rules']['ip_max_conversions']}+</b> conversões no mesmo IP: click farm.</li>
<li><b>click_id</b> duplicado: conversão contada duas vezes.</li>
<li>País fora de <b>{', '.join(cfg['campaign']['allowed_countries'])}</b>: tráfego fora do geo contratado.</li>
<li><b>{cfg['rules']['burst_min_clicks']}+</b> cliques do mesmo IP: click spamming.</li>
<li>Taxa de conversão <b>{cfg['rules']['cr_high_multiplier']:.0f}x</b> acima da mediana: alerta.</li>
</ul></div>
<footer>Gerado automaticamente por <code>python -m traffic_quality</code> em {date.today():%d/%m/%Y} ·
<a href="https://github.com/wwwmarkels/affiliate-traffic-quality">código no GitHub</a> ·
Maria Eduarda Oliveira Costa</footer>
</div></body></html>"""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(page, encoding="utf-8")
