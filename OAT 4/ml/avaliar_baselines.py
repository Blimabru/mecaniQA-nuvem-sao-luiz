#!/usr/bin/env python3
"""
Etapa 4 da OAT 4 — Motor Preditivo Baseline (7 Modelos) e Avaliação Progressiva.

Avalia os 7 modelos de referência (Lags 1h, 3h, 12h, 24h e Médias Móveis 3h, 12h, 24h)
sobre as 4 partições cumulativas (1/4, 2/4, 3/4 e 4/4 dos 3 dias), calculando MAE e MSE
separadamente para requisições com sucesso (2xx) e requisições com erro (4xx/5xx).

Gera tabelas CSV e gráficos em alta resolução (300 DPI) em ml/outputs/.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from common import (
    BASELINE_ORDER,
    DEFAULT_DATASET_PATH,
    DEFAULT_OUTPUT_DIR,
    TARGETS,
    build_baseline_predictions,
    compute_regression_metrics,
    get_cumulative_partitions,
    load_series,
)


plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 10,
    }
)


def evaluate_all_baselines(df: pd.DataFrame) -> pd.DataFrame:
    """Executa a avaliação progressiva dos 7 baselines nas 4 partições para sucesso e erro."""
    partitions = get_cumulative_partitions(df)
    rows: list[dict] = []

    for target_col, target_label in TARGETS:
        for part_label, part_df in partitions:
            preds = build_baseline_predictions(part_df[target_col])
            for model_name in BASELINE_ORDER:
                metrics = compute_regression_metrics(part_df[target_col], preds[model_name])
                rows.append(
                    {
                        "alvo": target_col,
                        "alvo_descricao": target_label,
                        "particao": part_label,
                        "n_particao": len(part_df),
                        "modelo": model_name,
                        "n_validos": metrics["n_validos"],
                        "mae": metrics["mae"],
                        "mse": metrics["mse"],
                        "rmse": metrics["rmse"],
                    }
                )

    return pd.DataFrame(rows)


def export_pivot_tables(results_df: pd.DataFrame, output_dir: Path) -> None:
    """Salva tabelas consolidadas e pivoteadas (modelo x partição) para apresentação."""
    results_df.to_csv(output_dir / "baselines_metricas_detalhadas.csv", index=False)

    for target_col, _ in TARGETS:
        sub = results_df[results_df["alvo"] == target_col].copy()
        part_order = list(dict.fromkeys(sub["particao"]))

        mae_pivot = sub.pivot(index="modelo", columns="particao", values="mae").reindex(
            index=BASELINE_ORDER, columns=part_order
        )
        mse_pivot = sub.pivot(index="modelo", columns="particao", values="mse").reindex(
            index=BASELINE_ORDER, columns=part_order
        )

        mae_pivot.columns = [f"MAE | {c}" for c in mae_pivot.columns]
        mse_pivot.columns = [f"MSE | {c}" for c in mse_pivot.columns]
        combined = pd.concat([mae_pivot, mse_pivot], axis=1)
        combined.to_csv(output_dir / f"baselines_pivoteado_{target_col}.csv")


def plot_collected_series(df: pd.DataFrame, output_dir: Path) -> None:
    """Gera o gráfico da série temporal coletada (sucesso vs erro)."""
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(
        df["timestamp"],
        df["sucesso"],
        label="Requisições com Sucesso (2xx)",
        color="#1b9e77",
        linewidth=2.0,
        marker="o",
        markersize=3,
    )
    ax.plot(
        df["timestamp"],
        df["erro"],
        label="Requisições com Erro (4xx e 5xx)",
        color="#d95f02",
        linewidth=2.0,
        marker="s",
        markersize=3,
    )

    # Marca as fronteiras das 4 partições cumulativas com folga no topo
    y_min, y_max = ax.get_ylim()
    ax.set_ylim(y_min, y_max * 1.10)
    partitions = get_cumulative_partitions(df)
    for idx, (_, part_df) in enumerate(partitions[:-1], start=1):
        boundary_ts = part_df["timestamp"].iloc[-1]
        ax.axvline(boundary_ts, color="#555555", linestyle="--", alpha=0.6, linewidth=1.1)
        ax.text(
            boundary_ts,
            y_max * 1.03,
            f" Fim P{idx}",
            fontsize=8.5,
            color="#333333",
            verticalalignment="top",
        )

    ax.set_title("Série Temporal Horária Coletada (3 Dias / 72h) — API MecâniQA", pad=26)
    ax.set_xlabel("Data / Hora (America/Bahia)")
    ax.set_ylabel("Requisições por Hora")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
    fig.autofmt_xdate(rotation=30)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    plt.tight_layout()
    fig.savefig(output_dir / "01_serie_temporal_coletada.png")
    plt.close(fig)


def plot_baseline_metric_evolution(
    results_df: pd.DataFrame,
    target_col: str,
    target_label: str,
    metric_col: str,
    filename: str,
    output_dir: Path,
) -> None:
    """Plota a evolução progressiva de MAE ou MSE dos 7 baselines nas 4 partições."""
    sub = results_df[results_df["alvo"] == target_col].copy()
    part_order = list(dict.fromkeys(sub["particao"]))

    fig, ax = plt.subplots(figsize=(11, 5.5))
    palette = [
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
    ]
    markers = ["o", "s", "^", "D", "v", "P", "X"]

    for idx, model_name in enumerate(BASELINE_ORDER):
        model_rows = sub[sub["modelo"] == model_name].set_index("particao").reindex(part_order)
        ax.plot(
            part_order,
            model_rows[metric_col],
            label=model_name,
            color=palette[idx],
            marker=markers[idx],
            linewidth=2.0,
            markersize=6,
        )

    metric_upper = metric_col.upper()
    ax.set_title(f"Evolução do {metric_upper} por Partição — 7 Baselines ({target_label})")
    ax.set_xlabel("Partição Cumulativa")
    ax.set_ylabel(f"{metric_upper} (requisições/hora)" if metric_col == "mae" else f"{metric_upper}")
    ax.legend(ncol=2, loc="best", frameon=True)
    plt.tight_layout()
    fig.savefig(output_dir / filename)
    plt.close(fig)


def plot_best_baselines_p4(
    df: pd.DataFrame,
    results_df: pd.DataFrame,
    output_dir: Path,
) -> None:
    """Plota série real vs melhor baseline (menor MAE na P4) para Sucesso e Erro."""
    p4_label = get_cumulative_partitions(df)[-1][0]
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

    for ax, (target_col, target_label), real_color in zip(
        axes, TARGETS, ["#1b9e77", "#d95f02"]
    ):
        sub_p4 = results_df[
            (results_df["alvo"] == target_col) & (results_df["particao"] == p4_label)
        ].dropna(subset=["mae"])
        best_model = sub_p4.sort_values("mae").iloc[0]["modelo"]
        best_mae = sub_p4.sort_values("mae").iloc[0]["mae"]

        preds = build_baseline_predictions(df[target_col])[best_model]
        ax.plot(
            df["timestamp"],
            df[target_col],
            label="Real Observado",
            color=real_color,
            linewidth=2.0,
        )
        ax.plot(
            df["timestamp"],
            preds,
            label=f"Melhor Baseline: {best_model} (MAE={best_mae:.2f})",
            color="#1f77b4",
            linestyle="--",
            linewidth=1.8,
        )
        ax.set_title(f"4ª Partição (72h) — Real vs Melhor Baseline ({target_label})")
        ax.set_ylabel("Requisições / Hora")
        ax.legend(loc="upper right")

    axes[-1].set_xlabel("Data / Hora (America/Bahia)")
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    fig.savefig(output_dir / "06_baselines_comparacao_p4.png")
    plt.close(fig)


def print_summary_tables(results_df: pd.DataFrame) -> None:
    """Imprime no terminal as tabelas de MAE e MSE por modelo e partição."""
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 140)
    pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

    for target_col, target_label in TARGETS:
        sub = results_df[results_df["alvo"] == target_col].copy()
        part_order = list(dict.fromkeys(sub["particao"]))
        mae_tbl = sub.pivot(index="modelo", columns="particao", values="mae").reindex(
            index=BASELINE_ORDER, columns=part_order
        )
        mse_tbl = sub.pivot(index="modelo", columns="particao", values="mse").reindex(
            index=BASELINE_ORDER, columns=part_order
        )

        print("\n" + "=" * 90)
        print(f"ALVO: {target_label}")
        print("-" * 90)
        print("MAE por Modelo e Partição (NaN = histórico menor que janela de 24h):")
        print(mae_tbl)
        print("\nMSE por Modelo e Partição:")
        print(mse_tbl)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Etapa 4: Avalia os 7 modelos baseline nas 4 partições cumulativas."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="CSV consolidado da série temporal.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Diretório de saída para tabelas e gráficos.",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    df = load_series(args.input)
    print(f"[INFO] Série carregada: {len(df)} registros de {df['timestamp'].min()} até {df['timestamp'].max()}")

    results_df = evaluate_all_baselines(df)
    export_pivot_tables(results_df, args.output_dir)

    plot_collected_series(df, args.output_dir)
    plot_baseline_metric_evolution(
        results_df,
        "sucesso",
        "Requisições com Sucesso (2xx)",
        "mae",
        "02_baselines_mae_sucesso.png",
        args.output_dir,
    )
    plot_baseline_metric_evolution(
        results_df,
        "sucesso",
        "Requisições com Sucesso (2xx)",
        "mse",
        "03_baselines_mse_sucesso.png",
        args.output_dir,
    )
    plot_baseline_metric_evolution(
        results_df,
        "erro",
        "Requisições com Erro (4xx e 5xx)",
        "mae",
        "04_baselines_mae_erro.png",
        args.output_dir,
    )
    plot_baseline_metric_evolution(
        results_df,
        "erro",
        "Requisições com Erro (4xx e 5xx)",
        "mse",
        "05_baselines_mse_erro.png",
        args.output_dir,
    )
    plot_best_baselines_p4(df, results_df, args.output_dir)

    print_summary_tables(results_df)
    print(f"\n[OK] Tabelas e gráficos da Etapa 4 salvos em: {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
