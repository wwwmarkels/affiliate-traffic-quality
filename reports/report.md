# Relatório de qualidade de tráfego

> Dados fictícios. Gerado em 28/11/2026.

| Publishers | Cliques | Conversões | Payout | Payout em risco | Bloquear | Revisar |
|---:|---:|---:|---:|---:|---:|---:|
| 9 | 9,415 | 466 | R$ 5.592,00 | R$ 1.296,00 (23.2%) | 3 | 2 |

## Scorecard por publisher

| publisher_id   | inventory_type   |   cliques |   conversoes |   taxa_conversao_pct |   pct_suspeito |   pct_cliques_rajada |   payout_em_risco_brl | status   |
|:---------------|:-----------------|----------:|-------------:|---------------------:|---------------:|---------------------:|----------------------:|:---------|
| PID_1008       | app              |       715 |          118 |                16.5  |          0.492 |                0.043 |                   696 | BLOQUEAR |
| PID_1006       | app              |       800 |           76 |                 9.5  |          0.408 |                0     |                   372 | BLOQUEAR |
| PID_1007       | programatica     |      1500 |           36 |                 2.4  |          0.417 |                0     |                   180 | BLOQUEAR |
| PID_1004       | comparador       |       700 |           38 |                 5.43 |          0.105 |                0     |                    48 | REVISAR  |
| PID_1009       | rede_de_apps     |      1600 |            9 |                 0.56 |          0     |                0.532 |                     0 | REVISAR  |
| PID_1001       | cashback         |      1400 |           83 |                 5.93 |          0     |                0     |                     0 | OK       |
| PID_1002       | cupons           |      1200 |           61 |                 5.08 |          0     |                0     |                     0 | OK       |
| PID_1003       | conteudo         |       900 |           29 |                 3.22 |          0     |                0     |                     0 | OK       |
| PID_1005       | influenciador    |       600 |           16 |                 2.67 |          0     |                0     |                     0 | OK       |

## Regras aplicadas

- CTIT menor que 10s: possível click injection.
- 3 ou mais conversões no mesmo IP: possível click farm.
- `click_id` duplicado: conversão contada duas vezes.
- País fora de BR, MX: tráfego fora do geo contratado.
- 10 ou mais cliques do mesmo IP: rajada de cliques (click spamming).
- Taxa de conversão 2x acima da mediana: alerta.

Status: `REVISAR` a partir de 5% de conversões suspeitas ou 15% de cliques em rajada; `BLOQUEAR` a partir de 20%.

![Qualidade de tráfego](pct_suspeito_por_publisher.png)

![Payout em risco](payout_em_risco.png)

![Sinais de fraude](sinais_de_fraude.png)
