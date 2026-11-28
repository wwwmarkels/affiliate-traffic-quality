"""
Gera um dataset FICTÍCIO de cliques e conversões de afiliados.

Nenhum dado é real: publishers, IPs e valores são simulados. Alguns
publishers recebem padrões de fraude de propósito, para o analisador
ter o que encontrar:

  PID_1006  click injection   parte das conversões segundos após o clique
  PID_1008  click farm        parte das conversões vindas dos mesmos IPs
  PID_1009  click spamming    rajadas de cliques do mesmo IP, quase sem conversão
  PID_1007  geo fora da campanha  parte das conversões de países não contratados
  PID_1004  caso limítrofe    pouco tráfego suspeito, para revisão

Os publishers bons também têm um pouco de ruído, como na vida real.
"""

import random
from datetime import datetime, timedelta

import pandas as pd

PUBLISHERS = {
    # publisher_id: (tipo de inventário, cliques, taxa de conversão)
    "PID_1001": ("cashback", 1400, 0.060),
    "PID_1002": ("cupons", 1200, 0.055),
    "PID_1003": ("conteudo", 900, 0.035),
    "PID_1004": ("comparador", 700, 0.045),
    "PID_1005": ("influenciador", 600, 0.030),
    "PID_1006": ("app", 800, 0.110),
    "PID_1007": ("programatica", 1500, 0.025),
    "PID_1008": ("app", 700, 0.150),
    "PID_1009": ("rede_de_apps", 1600, 0.008),
}

INJECTION_RATE = {"PID_1006": 0.45, "PID_1004": 0.08}
FARM_RATE = {"PID_1008": 0.40}
GEO_RATE = {"PID_1007": 0.30}
BURST_RATE = {"PID_1009": 0.55}

COUNTRIES = ["BR", "BR", "BR", "BR", "MX"]
OUT_OF_GEO = ["IN", "VN", "ID", "PK"]
DEVICES = ["android", "android", "ios", "desktop"]
PAYOUT_BRL = 12.00
START = datetime(2026, 11, 1)


def _ip(rng: random.Random) -> str:
    return ".".join(str(rng.randint(1, 254)) for _ in range(4))


def generate(seed: int = 42) -> pd.DataFrame:
    """Devolve um DataFrame com um evento por clique."""
    rng = random.Random(seed)
    farm_ips = [_ip(rng) for _ in range(6)]
    burst_ips = [_ip(rng) for _ in range(25)]
    rows, seq = [], 0

    for pid, (inventory, n_clicks, cr) in PUBLISHERS.items():
        for _ in range(n_clicks):
            seq += 1
            click_time = START + timedelta(seconds=rng.randint(0, 29 * 24 * 3600))
            ip = rng.choice(burst_ips) if rng.random() < BURST_RATE.get(pid, 0) else _ip(rng)
            country = rng.choice(COUNTRIES)
            conversion_time = None

            if rng.random() < cr:
                fast = rng.random() < INJECTION_RATE.get(pid, 0.01)
                delay = rng.randint(2, 9) if fast else rng.randint(60, 3 * 24 * 3600)
                conversion_time = click_time + timedelta(seconds=delay)
                if rng.random() < FARM_RATE.get(pid, 0):
                    ip = rng.choice(farm_ips)
                if rng.random() < GEO_RATE.get(pid, 0):
                    country = rng.choice(OUT_OF_GEO)

            rows.append({
                "click_id": f"clk_{seq:06d}",
                "publisher_id": pid,
                "inventory_type": inventory,
                "click_time": click_time.isoformat(sep=" "),
                "conversion_time": conversion_time.isoformat(sep=" ") if conversion_time else "",
                "ip": ip,
                "device": rng.choice(DEVICES),
                "country": country,
                "payout_brl": PAYOUT_BRL if conversion_time else 0.0,
            })

    # click_ids duplicados no PID_1008: a mesma conversão enviada duas vezes
    dupes = [r for r in rows if r["publisher_id"] == "PID_1008" and r["conversion_time"]][:15]
    rows.extend(dict(r) for r in dupes)
    return pd.DataFrame(rows)
