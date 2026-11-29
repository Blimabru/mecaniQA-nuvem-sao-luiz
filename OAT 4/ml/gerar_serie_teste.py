#!/usr/bin/env python3
"""
Gerador de série sintética de 72 horas APENAS para validação técnica do pipeline
antes do término dos 3 dias reais no Prometheus.

Reproduz o perfil horário do script scripts/gerar_trafego.py e salva em
data/serie_temporal_teste_72h.csv (nunca sobrescreve data/serie_temporal_3dias.csv).
"""

import math
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd


def main() -> None:
    random.seed(42)
    start = datetime(2026, 11, 29, 10, 0, 0)
    rows = []

    for h in range(72):
        ts = start + timedelta(hours=h)
        hour_float = float(ts.hour)

        daily_wave = 0.5 * (1.0 + math.sin(2.0 * math.pi * (hour_float - 7.0) / 24.0))
        morning_peak = math.exp(-0.5 * ((hour_float - 10.0) / 2.0) ** 2)
        afternoon_peak = math.exp(-0.5 * ((hour_float - 15.0) / 2.2) ** 2)

        intensity_rps = 0.3 + 1.8 * daily_wave + 1.2 * morning_peak + 1.0 * afternoon_peak
        total_req = intensity_rps * 3600.0 * random.uniform(0.90, 1.10)

        err_rate = 0.10 + 0.18 * daily_wave + 0.08 * afternoon_peak + random.uniform(-0.02, 0.02)
        if random.random() < 0.05:
            err_rate = min(0.55, err_rate + 0.20)

        erro = round(total_req * err_rate, 2)
        sucesso = round(total_req - erro, 2)
        rows.append(
            {
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "timestamp_unix": int(ts.timestamp()),
                "sucesso": sucesso,
                "erro": erro,
                "total": round(sucesso + erro, 2),
            }
        )

    out_path = Path(__file__).resolve().parent.parent / "data" / "serie_temporal_teste_72h.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_path, index=False)
    print(f"[OK] Série sintética de validação (72h) salva em: {out_path}")


if __name__ == "__main__":
    main()
