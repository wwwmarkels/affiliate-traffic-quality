<div align="center">

# Affiliate Traffic Quality

**Performance e detecção de fraude em programas de afiliados, com Python e SQL.**

[![CI](https://github.com/wwwmarkels/affiliate-traffic-quality/actions/workflows/ci.yml/badge.svg)](https://github.com/wwwmarkels/affiliate-traffic-quality/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-22D3EE)

[**Ver o dashboard ao vivo →**](https://wwwmarkels.github.io/affiliate-traffic-quality/)

</div>

---

Em programas de afiliados, uma conversão fraudulenta custa duas vezes: no payout
pago ao publisher e na decisão errada de escalar aquele tráfego. Este projeto
automatiza a checagem que costuma ser feita à mão, em planilha, no fechamento do mês.

Ele lê eventos de clique e conversão, calcula a performance de cada publisher com
**SQL**, aplica **regras de detecção de fraude** em **Python** e entrega um
scorecard com status `OK`, `REVISAR` ou `BLOQUEAR`, o **payout em risco** e um
**dashboard HTML** publicado automaticamente.

> Todos os dados são **fictícios**, gerados por script. Nenhum publisher, IP ou
> valor é real.

![Qualidade de tráfego por publisher](reports/pct_suspeito_por_publisher.png)

## Resultado no dataset de exemplo

| Publisher | Inventário | % conversões suspeitas | % cliques em rajada | Payout em risco | Status |
|---|---|---:|---:|---:|:---:|
| PID_1008 | app | 49,2% | 4,3% | R$ 696,00 | 🔴 BLOQUEAR |
| PID_1006 | app | 40,8% | 0,0% | R$ 372,00 | 🔴 BLOQUEAR |
| PID_1007 | programática | 41,7% | 0,0% | R$ 180,00 | 🔴 BLOQUEAR |
| PID_1004 | comparador | 10,5% | 0,0% | R$ 48,00 | 🟡 REVISAR |
| PID_1009 | rede de apps | 0,0% | 53,2% | R$ 0,00 | 🟡 REVISAR |
| PID_1001, 1002, 1003, 1005 | cashback, cupons, conteúdo, influenciador | 0,0% | 0,0% | R$ 0,00 | 🟢 OK |

**23,2% do payout do mês estava em risco**, concentrado em 3 publishers.
O relatório completo está em [`reports/report.md`](reports/report.md).

## O que ele detecta

| Sinal | Regra (configurável) | O que costuma indicar |
|---|---|---|
| CTIT muito curto | conversão menos de 10s após o clique | click injection |
| IP concentrado | 3 ou mais conversões no mesmo IP | click farm |
| `click_id` duplicado | o mesmo clique convertendo de novo | conversão duplicada |
| Geo fora da campanha | país fora dos geos contratados | tráfego incentivado ou proxy |
| Rajada de cliques | 10 ou mais cliques do mesmo IP | click spamming |
| Conversão fora da curva | taxa 2x acima da mediana | tráfego a investigar |

Os limites ficam em [`config.yaml`](config.yaml): dá para ajustar por campanha sem
mexer no código.

![Sinais de fraude](reports/sinais_de_fraude.png)

## Como funciona

```mermaid
flowchart LR
    A[events.csv<br/>cliques e conversões] --> B[(SQLite)]
    B -->|queries.sql| C[Performance<br/>por publisher]
    A --> D[rules.py<br/>6 regras de fraude]
    E[config.yaml] --> D
    C --> F[scoring.py<br/>scorecard + status]
    D --> F
    F --> G[CSV + Markdown]
    F --> H[Gráficos PNG]
    F --> I[Dashboard HTML<br/>GitHub Pages]
```

## Como rodar

```bash
git clone https://github.com/wwwmarkels/affiliate-traffic-quality.git
cd affiliate-traffic-quality
pip install -e ".[dev]"

python -m traffic_quality                    # analisa data/events.csv
python -m traffic_quality --input meu.csv    # analisa outro arquivo
python -m traffic_quality --generate-sample  # recria o dataset fictício
pytest -v                                    # roda os 12 testes
```

O CSV de entrada precisa das colunas `click_id`, `publisher_id`, `inventory_type`,
`click_time`, `conversion_time`, `ip`, `device`, `country` e `payout_brl`.

## Estrutura

```
├── config.yaml                  # limites das regras e geos da campanha
├── data/events.csv              # dataset fictício (9 publishers, ~9.400 cliques)
├── sql/queries.sql              # 6 consultas de performance e fraude
├── src/traffic_quality/
│   ├── sample_data.py           # gera o dataset com padrões de fraude simulados
│   ├── rules.py                 # uma função por regra de fraude
│   ├── scoring.py               # junta SQL + regras e decide o status
│   ├── report.py                # gráficos, markdown e dashboard HTML
│   └── cli.py                   # linha de comando
├── tests/                       # testes unitários e de ponta a ponta (pytest)
├── reports/                     # scorecard, relatório e gráficos
├── docs/index.html              # dashboard publicado no GitHub Pages
└── .github/workflows/ci.yml     # testes automáticos a cada push
```

## Decisões de projeto

- **Cada regra é uma função pequena e testável.** Facilita explicar para o time
  de operação por que um publisher foi bloqueado.
- **Limites em YAML, não no código.** Cada anunciante tem uma tolerância diferente.
- **SQL para agregação, Python para regras.** As consultas rodam igual em qualquer
  banco relacional; as regras evoluem sem mexer no SQL.
- **Payout em risco em reais.** A pergunta que o financeiro faz não é "quantos
  cliques suspeitos", e sim "quanto dinheiro está em jogo".

## Próximos passos

- [ ] Ler postbacks direto de uma API em vez de CSV.
- [ ] Alerta por e-mail ou Telegram quando um publisher passar para `BLOQUEAR`.
- [ ] Detecção de anomalia estatística (z-score) por hora do dia e por dispositivo.
- [ ] Histórico diário do scorecard em banco.

---

### English

**Affiliate Traffic Quality** reads click and conversion events, computes
per-publisher performance with SQL, applies six configurable fraud-detection rules
in Python (short click-to-install time, IP concentration, duplicated click IDs,
out-of-geo conversions, click bursts and outlier conversion rates) and outputs a
scorecard with `OK` / `REVIEW` / `BLOCK` status, payout at risk, charts and an
HTML dashboard. Tested with pytest and GitHub Actions. All data is synthetic.

---

<div align="center">

Feito por **Maria Eduarda Oliveira Costa**: marketing analytics, automação e
afiliados, cursando Ciência da Computação na FIAP.

[LinkedIn](https://www.linkedin.com/in/maria-e-b74769244) ·
[Portfólio](https://wwwmarkels.github.io/portf-lio)

</div>
