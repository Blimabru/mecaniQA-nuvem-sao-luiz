#!/usr/bin/env python3
"""
Coletor da série temporal de requisições (sucesso e erro) via API do Prometheus (OAT 4).

Consulta o endpoint /api/v1/query_range do Prometheus para extrair, com granularidade
horária (step=1h), o volume de requisições atendidas com sucesso (2xx) e com erro
(4xx e 5xx) ao longo dos 3 dias de monitoramento (72 horas).

Consolida os dados em um único arquivo CSV com timestamp no fuso horário local
(America/Bahia), pronto para alimentar os modelos de baseline e Machine Learning.

Não requer bibliotecas externas (usa apenas a biblioteca padrão do Python).
"""

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


# Fuso horário adotado pela API Django e pelo gerador de tráfego (Feira de Santana - BA)
TZ_LOCAL = ZoneInfo("America/Bahia")


def fetch_range(
    prom_url: str,
    promql: str,
    start_ts: int,
    end_ts: int,
    step: str,
) -> dict[int, float]:
    """
    Consulta a API HTTP /api/v1/query_range do Prometheus para uma expressão PromQL.

    Parâmetros:
      - prom_url: endereço base do Prometheus (ex.: http://localhost:9090).
      - promql: consulta PromQL a ser avaliada em cada passo da janela.
      - start_ts / end_ts: limites da janela em timestamp Unix (segundos).
      - step: intervalo entre pontos consecutivos (ex.: "1h").

    Retorna um dicionário {timestamp_unix: valor_float}.
    """
    base = prom_url.rstrip("/")
    params = urllib.parse.urlencode(
        {
            "query": promql,
            "start": start_ts,
            "end": end_ts,
            "step": step,
        }
    )
    url = f"{base}/api/v1/query_range?{params}"

    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Erro ao consultar Prometheus em {url}: {exc}") from exc

    if payload.get("status") != "success":
        raise RuntimeError(f"Resposta inválida do Prometheus: {payload}")

    results = payload.get("data", {}).get("result", [])
    if not results:
        return {}

    # Converte os pares [timestamp, valor_string] retornados pelo Prometheus
    series: dict[int, float] = {}
    for ts_raw, val_raw in results[0].get("values", []):
        ts_int = int(float(ts_raw))
        val_float = float(val_raw)
        series[ts_int] = val_float
    return series


def parse_step_seconds(step: str) -> int:
    """
    Converte a string de passo (ex.: '1h', '30m', '60s') para segundos inteiros,
    permitindo calcular exatamente o início da janela para N pontos.
    """
    step = step.strip().lower()
    if step.endswith("h"):
        return int(step[:-1]) * 3600
    if step.endswith("m"):
        return int(step[:-1]) * 60
    if step.endswith("s"):
        return int(step[:-1])
    return int(step)


def main() -> int:
    """Ponto de entrada do script: extrai as séries de sucesso/erro e salva o CSV."""
    parser = argparse.ArgumentParser(
        description="Extrai a série temporal de sucesso (2xx) e erro (4xx/5xx) do Prometheus."
    )
    parser.add_argument(
        "--prom-url",
        default="http://localhost:9090",
        help="URL base do Prometheus (padrão: http://localhost:9090)",
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=72,
        help="Quantidade de pontos horários na janela (padrão: 72 = 3 dias completos)",
    )
    parser.add_argument(
        "--step",
        default="1h",
        help="Granularidade da consulta no Prometheus (padrão: 1h)",
    )
    parser.add_argument(
        "--output",
        default="data/serie_temporal_3dias.csv",
        help="Caminho do arquivo CSV de saída (padrão: data/serie_temporal_3dias.csv)",
    )
    parser.add_argument(
        "--align-hour",
        action="store_true",
        help="Alinha o timestamp final para a hora cheia mais recente.",
    )
    args = parser.parse_args()

    # Define a janela [start_ts, end_ts] de modo a obter exatamente args.hours pontos
    step_sec = parse_step_seconds(args.step)
    end_ts = int(time.time())
    if args.align_hour:
        end_ts = end_ts - (end_ts % 3600)

    start_ts = end_ts - (args.hours - 1) * step_sec

    # Expressões PromQL oficiais definidas no README do projeto
    query_sucesso = "sum(increase(mecaniqa_api_requests_success_total[1h]))"
    query_erro = "sum(increase(mecaniqa_api_requests_error_total[1h]))"

    print(f"[INFO] Consultando Prometheus em: {args.prom_url}")
    print(
        "[INFO] Janela solicitada (America/Bahia): "
        f"{datetime.fromtimestamp(start_ts, tz=TZ_LOCAL).strftime('%Y-%m-%d %H:%M:%S')} até "
        f"{datetime.fromtimestamp(end_ts, tz=TZ_LOCAL).strftime('%Y-%m-%d %H:%M:%S')} "
        f"(step={args.step}, alvo={args.hours} pontos)"
    )

    # Coleta separada das séries de sucesso (2xx) e erro (4xx/5xx)
    sucesso_map = fetch_range(args.prom_url, query_sucesso, start_ts, end_ts, args.step)
    erro_map = fetch_range(args.prom_url, query_erro, start_ts, end_ts, args.step)

    # União ordenada dos timestamps garante alinhamento temporal mesmo se faltar algum ponto
    all_ts = sorted(set(sucesso_map.keys()) | set(erro_map.keys()))
    if not all_ts:
        print(
            "[AVISO] Nenhum dado retornado pelo Prometheus para essa janela. "
            "Verifique se o gerador de tráfego está ativo.",
            file=sys.stderr,
        )
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows_written = 0
    missing_values = 0
    total_sucesso = 0.0
    total_erro = 0.0

    # Consolidação e escrita do CSV final ordenado cronologicamente
    with output_path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["timestamp", "timestamp_unix", "sucesso", "erro", "total"])

        for ts in all_ts:
            dt_local = datetime.fromtimestamp(ts, tz=TZ_LOCAL)
            suc = sucesso_map.get(ts)
            err = erro_map.get(ts)

            if suc is None or err is None:
                missing_values += 1

            suc_val = round(suc, 4) if suc is not None else ""
            err_val = round(err, 4) if err is not None else ""
            tot_val = (
                round(suc + err, 4) if (suc is not None and err is not None) else ""
            )

            if suc is not None:
                total_sucesso += suc
            if err is not None:
                total_erro += err

            writer.writerow(
                [
                    dt_local.strftime("%Y-%m-%d %H:%M:%S"),
                    ts,
                    suc_val,
                    err_val,
                    tot_val,
                ]
            )
            rows_written += 1

    first_dt = datetime.fromtimestamp(all_ts[0], tz=TZ_LOCAL).strftime("%Y-%m-%d %H:%M:%S")
    last_dt = datetime.fromtimestamp(all_ts[-1], tz=TZ_LOCAL).strftime("%Y-%m-%d %H:%M:%S")

    print(f"[OK] Arquivo salvo em: {output_path.resolve()}")
    print(f"[RESUMO] Pontos coletados : {rows_written} / {args.hours} esperados")
    print(f"[RESUMO] Primeiro registro: {first_dt}")
    print(f"[RESUMO] Último registro  : {last_dt}")
    print(f"[RESUMO] Valores ausentes : {missing_values}")
    print(f"[RESUMO] Soma sucesso     : {total_sucesso:.2f}")
    print(f"[RESUMO] Soma erro        : {total_erro:.2f}")

    if rows_written < args.hours:
        print(
            f"[AVISO] Ainda existem apenas {rows_written} pontos (faltam {args.hours - rows_written} "
            "para completar a janela solicitada). Re-execute este script ao completar as 72 horas."
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
