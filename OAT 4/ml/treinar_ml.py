#!/usr/bin/env python3
"""
Etapa 5 da OAT 4 — Feature Engineering, Modelos Tradicionais de Machine Learning
e Comparação Rigorosa frente aos 7 Modelos Baseline.

Implementa:
  1. Engenharia de atributos temporais sem vazamento de dados (zero data leakage).
  2. Treinamento e avaliação Walk-Forward (expanding window, out-of-sample 1 passo à frente)
     de três modelos tradicionais de regressão:
       - Árvore de Regressão (DecisionTreeRegressor)
       - Random Forest (RandomForestRegressor)
       - XGBoost (XGBRegressor)
  3. Avaliação progressiva (MAE e MSE) nas 4 partições cumulativas (1/4, 2/4, 3/4, 4/4)
     para Requisições com Sucesso (2xx) e Requisições com Erro (4xx/5xx).
  4. Comparação numérica e visual frente aos 7 baselines (incluindo comparação pareada em P4).
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

from avaliar_baselines import evaluate_all_baselines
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

ML_MODELS_ORDER = [
    "Árvore de Regressão",
    "Random Forest",
    "XGBoost",
]


def make_model(model_name: str):
    """Instancia o regressor tradicional com hiperparâmetros adequados para séries curtas (<= 72h)."""
    if model_name == "Árvore de Regressão":
        return DecisionTreeRegressor(
            max_depth=4,
            min_samples_leaf=2,
            random_state=42,
        )
    if model_name == "Random Forest":
        return RandomForestRegressor(
            n_estimators=150,
            max_depth=6,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=1,
        )
    if model_name == "XGBoost":
        return XGBRegressor(
            n_estimators=120,
            max_depth=3,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=1,
            verbosity=0,
        )
    raise ValueError(f"Modelo desconhecido: {model_name}")


def build_features(df: pd.DataFrame, target_col: str) -> tuple[pd.DataFrame, list[str]]:
    """
    Constrói atributos temporais, autorregressivos, estatísticos e de tendência
    estritamente causais (todos os lags e janelas usam apenas valores <= t-1).
    """
    feat = pd.DataFrame(index=df.index)
    ts = df["timestamp"]
    y = df[target_col]

    # 1. Atributos de calendário e codificação cíclica da hora do dia
    hora = ts.dt.hour.astype(float)
    feat["hora"] = hora
    feat["hora_sin"] = np.sin(2.0 * np.pi * hora / 24.0)
    feat["hora_cos"] = np.cos(2.0 * np.pi * hora / 24.0)
    feat["dia_semana"] = ts.dt.day_of_week.astype(float)
    feat["eh_fim_de_semana"] = (ts.dt.day_of_week >= 5).astype(float)
    feat["eh_horario_comercial"] = ((hora >= 8) & (hora <= 18)).astype(float)

    # Período do dia: 0=Madrugada (0-5h), 1=Manhã (6-11h), 2=Tarde (12-17h), 3=Noite (18-23h)
    feat["periodo_dia"] = (ts.dt.hour // 6).astype(float)

    # 2. Defasagens (lags) estritamente passadas do próprio alvo
    feat["lag_1h"] = y.shift(1)
    feat["lag_2h"] = y.shift(2)
    feat["lag_3h"] = y.shift(3)

    # 3. Estatísticas em janela deslizante de 3h (com shift(1) para zero leakage)
    hist_1 = y.shift(1)
    feat["media_movel_3h"] = hist_1.rolling(window=3, min_periods=3).mean()
    feat["desvio_movel_3h"] = hist_1.rolling(window=3, min_periods=3).std(ddof=0)
    feat["amplitude_movel_3h"] = (
        hist_1.rolling(window=3, min_periods=3).max()
        - hist_1.rolling(window=3, min_periods=3).min()
    )

    # 4. Tendências e aceleração entre horas consecutivas
    feat["tendencia_1h"] = feat["lag_1h"] - feat["lag_2h"]
    feat["desvio_da_media_3h"] = feat["lag_1h"] - feat["media_movel_3h"]

    # 5. Contexto cruzado da hora anterior (volume total e taxa de erro em t-1)
    total_lag1 = (df["sucesso"] + df["erro"]).shift(1)
    erro_lag1 = df["erro"].shift(1)
    feat["volume_total_lag1h"] = total_lag1
    feat["taxa_erro_lag1h"] = erro_lag1 / total_lag1.clip(lower=1.0)

    feature_cols = list(feat.columns)
    return feat, feature_cols


def walk_forward_predict(
    part_df: pd.DataFrame,
    target_col: str,
    model_name: str,
    min_train_samples: int = 6,
) -> tuple[pd.Series, list[str], object | None]:
    """
    Executa validação temporal Walk-Forward (expanding window, out-of-sample):
      Para cada instante t com features válidas e pelo menos min_train_samples
      observações anteriores válidas, treina usando somente [0..t-1] e prevê t.

    Retorna:
      - série de previsões out-of-sample alinhada ao índice de part_df;
      - lista das features utilizadas;
      - último modelo ajustado (com toda a partição válida) para extrair importâncias.
    """
    X_all, feature_cols = build_features(part_df, target_col)
    y_all = part_df[target_col]

    valid_row_mask = X_all.notna().all(axis=1) & y_all.notna()
    valid_indices = list(part_df.index[valid_row_mask])

    preds = pd.Series(np.nan, index=part_df.index, dtype=float)
    if len(valid_indices) <= min_train_samples:
        return preds, feature_cols, None

    for pos in range(min_train_samples, len(valid_indices)):
        test_idx = valid_indices[pos]
        train_idx = valid_indices[:pos]

        model = make_model(model_name)
        model.fit(X_all.loc[train_idx, feature_cols], y_all.loc[train_idx])
        pred_val = float(model.predict(X_all.loc[[test_idx], feature_cols])[0])
        preds.loc[test_idx] = max(0.0, pred_val)

    # Ajusta modelo final com todas as linhas válidas da partição para análise de importância
    final_model = make_model(model_name)
    final_model.fit(X_all.loc[valid_indices, feature_cols], y_all.loc[valid_indices])
    return preds, feature_cols, final_model


def evaluate_ml_models(
    df: pd.DataFrame,
    min_train_samples: int = 6,
) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """
    Avalia os 3 modelos tradicionais de ML nas 4 partições cumulativas para sucesso e erro.
    Retorna:
      - DataFrame de métricas (MAE, MSE, RMSE, n_validos);
      - Dicionário com previsões da P4 para gráficos comparativos;
      - DataFrame de importância das features na P4.
    """
    partitions = get_cumulative_partitions(df)
    p4_label = partitions[-1][0]

    metric_rows: list[dict] = []
    p4_predictions: dict[tuple[str, str], pd.Series] = {}
    importance_rows: list[dict] = []

    for target_col, target_label in TARGETS:
        for model_name in ML_MODELS_ORDER:
            # Como as partições são cumulativas (P1 ⊂ P2 ⊂ P3 ⊂ P4) e o Walk-Forward
            # em t usa apenas [0..t-1], basta executar uma única passada na série completa
            # e fatiar as previsões por partição (resultado matematicamente idêntico).
            full_preds, feature_cols, final_model = walk_forward_predict(
                df,
                target_col,
                model_name,
                min_train_samples=min_train_samples,
            )

            for part_label, part_df in partitions:
                part_preds = full_preds.iloc[: len(part_df)]
                metrics = compute_regression_metrics(part_df[target_col], part_preds)
                metric_rows.append(
                    {
                        "alvo": target_col,
                        "alvo_descricao": target_label,
                        "particao": part_label,
                        "n_particao": len(part_df),
                        "modelo": model_name,
                        "tipo": "ML Tradicional",
                        "n_validos": metrics["n_validos"],
                        "mae": metrics["mae"],
                        "mse": metrics["mse"],
                        "rmse": metrics["rmse"],
                    }
                )

                if part_label == p4_label:
                    p4_predictions[(target_col, model_name)] = full_preds
                    if final_model is not None and hasattr(final_model, "feature_importances_"):
                        for fname, fval in zip(feature_cols, final_model.feature_importances_):
                            importance_rows.append(
                                {
                                    "alvo": target_col,
                                    "modelo": model_name,
                                    "feature": fname,
                                    "importancia": float(fval),
                                }
                            )

    return pd.DataFrame(metric_rows), p4_predictions, pd.DataFrame(importance_rows)


def compute_paired_p4_comparison(
    df: pd.DataFrame,
    p4_ml_preds: dict[tuple[str, str], pd.Series],
) -> pd.DataFrame:
    """
    Compara todos os 10 modelos (7 baselines + 3 ML) exatamente sobre a MESMA interseção
    de instantes válidos na P4 (t >= 24 quando há >= 25h, eliminando viés de warm-up).
    """
    rows: list[dict] = []
    for target_col, target_label in TARGETS:
        base_preds = build_baseline_predictions(df[target_col])
        all_models = {**base_preds}
        for ml_name in ML_MODELS_ORDER:
            all_models[ml_name] = p4_ml_preds[(target_col, ml_name)]

        # Interseção de todos os pontos onde todos os modelos possuem previsão
        common_mask = df[target_col].notna()
        for pred_s in all_models.values():
            common_mask &= pred_s.notna()

        n_common = int(common_mask.sum())
        if n_common == 0:
            continue

        for model_name, pred_s in all_models.items():
            metrics = compute_regression_metrics(
                df.loc[common_mask, target_col],
                pred_s.loc[common_mask],
            )
            rows.append(
                {
                    "alvo": target_col,
                    "alvo_descricao": target_label,
                    "modelo": model_name,
                    "tipo": "ML Tradicional" if model_name in ML_MODELS_ORDER else "Baseline",
                    "n_pareado": n_common,
                    "mae_pareado": metrics["mae"],
                    "mse_pareado": metrics["mse"],
                    "rmse_pareado": metrics["rmse"],
                }
            )

    return pd.DataFrame(rows)


def plot_ml_vs_baselines_bars(
    combined_df: pd.DataFrame,
    p4_label: str,
    output_dir: Path,
) -> None:
    """Gráfico comparativo de MAE e MSE na 4ª Partição (7 Baselines vs 3 Modelos ML)."""
    sub_p4 = combined_df[combined_df["particao"] == p4_label].copy()

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    specs = [
        ("sucesso", "Requisições com Sucesso (2xx)", "mae", "MAE (req/h)"),
        ("sucesso", "Requisições com Sucesso (2xx)", "mse", "MSE"),
        ("erro", "Requisições com Erro (4xx e 5xx)", "mae", "MAE (req/h)"),
        ("erro", "Requisições com Erro (4xx e 5xx)", "mse", "MSE"),
    ]

    for ax, (target_col, target_label, metric_col, metric_ylabel) in zip(axes.flat, specs):
        df_plot = sub_p4[sub_p4["alvo"] == target_col].sort_values(metric_col, ascending=True)
        colors = [
            "#1b9e77" if t == "ML Tradicional" else "#6c8ebf" for t in df_plot["tipo"]
        ]
        bars = ax.barh(df_plot["modelo"], df_plot[metric_col], color=colors, edgecolor="#333333", linewidth=0.5)
        ax.invert_yaxis()
        ax.set_title(f"{target_label} — {metric_col.upper()} na {p4_label}")
        ax.set_xlabel(metric_ylabel)

        max_val = df_plot[metric_col].max()
        ax.set_xlim(0, max_val * 1.18)
        for bar, val in zip(bars, df_plot[metric_col]):
            ax.text(
                val + max_val * 0.015,
                bar.get_y() + bar.get_height() / 2,
                f"{val:,.1f}",
                va="center",
                fontsize=8.5,
            )

    from matplotlib.patches import Patch

    legend_handles = [
        Patch(facecolor="#1b9e77", edgecolor="#333333", label="ML Tradicional (Feature Engineering)"),
        Patch(facecolor="#6c8ebf", edgecolor="#333333", label="Baseline de Referência"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.995))
    plt.tight_layout(rect=[0, 0, 1, 0.965])
    fig.savefig(output_dir / "07_comparacao_ml_vs_baselines_p4.png")
    plt.close(fig)


def plot_partition_evolution_ml_vs_best_baselines(
    combined_df: pd.DataFrame,
    output_dir: Path,
) -> None:
    """Evolução do MAE por partição: 3 Modelos ML vs principais Baselines (Lag 1h, Lag 24h, SMA 3h)."""
    selected = ["Lag 1h", "Lag 24h", "Média Móvel 3h"] + ML_MODELS_ORDER
    colors = {
        "Lag 1h": "#7f7f7f",
        "Lag 24h": "#d62728",
        "Média Móvel 3h": "#bcbd22",
        "Árvore de Regressão": "#ff7f0e",
        "Random Forest": "#1f77b4",
        "XGBoost": "#1b9e77",
    }
    styles = {
        "Lag 1h": "--",
        "Lag 24h": "--",
        "Média Móvel 3h": ":",
        "Árvore de Regressão": "-",
        "Random Forest": "-",
        "XGBoost": "-",
    }

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    for ax, (target_col, target_label) in zip(axes, TARGETS):
        sub = combined_df[combined_df["alvo"] == target_col]
        part_order = list(dict.fromkeys(sub["particao"]))
        for m in selected:
            m_df = sub[sub["modelo"] == m].set_index("particao").reindex(part_order)
            ax.plot(
                part_order,
                m_df["mae"],
                label=m,
                color=colors[m],
                linestyle=styles[m],
                marker="o",
                linewidth=2.2 if m in ML_MODELS_ORDER else 1.7,
            )
        ax.set_title(f"Evolução do MAE: ML vs Baselines ({target_label})")
        ax.set_xlabel("Partição Cumulativa")
        ax.set_ylabel("MAE (requisições/hora)")
        ax.tick_params(axis="x", rotation=12)
        ax.legend(loc="best", fontsize=8.5)

    plt.tight_layout()
    fig.savefig(output_dir / "08_evolucao_mae_ml_vs_baselines.png")
    plt.close(fig)


def plot_ml_forecast_p4(
    df: pd.DataFrame,
    combined_df: pd.DataFrame,
    p4_ml_preds: dict[tuple[str, str], pd.Series],
    p4_label: str,
    output_dir: Path,
) -> None:
    """Plota série real vs melhor modelo ML vs melhor baseline ao longo das 72h."""
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

    for ax, (target_col, target_label), real_color in zip(
        axes, TARGETS, ["#1b9e77", "#d95f02"]
    ):
        sub_p4 = combined_df[
            (combined_df["alvo"] == target_col) & (combined_df["particao"] == p4_label)
        ]
        best_base_row = (
            sub_p4[sub_p4["tipo"] == "Baseline"].dropna(subset=["mae"]).sort_values("mae").iloc[0]
        )
        best_ml_row = (
            sub_p4[sub_p4["tipo"] == "ML Tradicional"].dropna(subset=["mae"]).sort_values("mae").iloc[0]
        )

        best_base_name = best_base_row["modelo"]
        best_ml_name = best_ml_row["modelo"]
        base_pred = build_baseline_predictions(df[target_col])[best_base_name]
        ml_pred = p4_ml_preds[(target_col, best_ml_name)]

        ax.plot(df["timestamp"], df[target_col], label="Real Observado", color=real_color, linewidth=2.2)
        ax.plot(
            df["timestamp"],
            base_pred,
            label=f"Melhor Baseline: {best_base_name} (MAE={best_base_row['mae']:.1f})",
            color="#7f7f7f",
            linestyle="--",
            linewidth=1.7,
        )
        ax.plot(
            df["timestamp"],
            ml_pred,
            label=f"Melhor ML: {best_ml_name} (MAE={best_ml_row['mae']:.1f})",
            color="#1f77b4",
            linewidth=2.0,
        )
        ax.set_title(f"Previsão Out-of-Sample (Walk-Forward) na 4ª Partição — {target_label}")
        ax.set_ylabel("Requisições / Hora")
        ax.legend(loc="upper right", fontsize=9)

    axes[-1].set_xlabel("Data / Hora (America/Bahia)")
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
    fig.autofmt_xdate(rotation=30)
    plt.tight_layout()
    fig.savefig(output_dir / "09_ml_vs_baseline_serie_p4.png")
    plt.close(fig)


def plot_feature_importance(imp_df: pd.DataFrame, output_dir: Path) -> None:
    """Plota as top-10 features mais importantes (Random Forest e XGBoost) para sucesso e erro."""
    if imp_df.empty:
        return

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    for ax, (target_col, target_label) in zip(axes, TARGETS):
        sub = imp_df[(imp_df["alvo"] == target_col) & (imp_df["modelo"] == "Random Forest")]
        if sub.empty:
            sub = imp_df[imp_df["alvo"] == target_col]
        top = sub.sort_values("importancia", ascending=True).tail(10)
        ax.barh(top["feature"], top["importancia"], color="#2b8cbe", edgecolor="#333333", linewidth=0.5)
        ax.set_title(f"Top 10 Atributos Mais Relevantes (Random Forest)\n{target_label}")
        ax.set_xlabel("Importância Relativa")

    plt.tight_layout()
    fig.savefig(output_dir / "10_feature_importance.png")
    plt.close(fig)


def print_comparison_report(
    combined_df: pd.DataFrame,
    paired_df: pd.DataFrame,
    p4_label: str,
) -> None:
    """Imprime relatório numérico comparando os 3 modelos ML frente aos 7 baselines."""
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 150)
    pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

    all_order = BASELINE_ORDER + ML_MODELS_ORDER

    for target_col, target_label in TARGETS:
        sub = combined_df[combined_df["alvo"] == target_col]
        part_order = list(dict.fromkeys(sub["particao"]))
        mae_tbl = sub.pivot(index="modelo", columns="particao", values="mae").reindex(
            index=all_order, columns=part_order
        )
        mse_tbl = sub.pivot(index="modelo", columns="particao", values="mse").reindex(
            index=all_order, columns=part_order
        )

        print("\n" + "=" * 95)
        print(f"COMPARAÇÃO COMPLETA (7 BASELINES + 3 ML) — ALVO: {target_label}")
        print("-" * 95)
        print("MAE por Modelo e Partição:")
        print(mae_tbl)
        print("\nMSE por Modelo e Partição:")
        print(mse_tbl)

        if not paired_df.empty:
            sub_paired = paired_df[paired_df["alvo"] == target_col].sort_values("mae_pareado")
            print(f"\nComparação Pareada Estrita na {p4_label} (mesmos {int(sub_paired['n_pareado'].iloc[0])} instantes válidos):")
            print(sub_paired[["modelo", "tipo", "mae_pareado", "mse_pareado", "rmse_pareado"]].to_string(index=False))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Etapa 5: Feature Engineering, Modelos Tradicionais de ML e Comparação com Baselines."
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
    parser.add_argument(
        "--min-train",
        type=int,
        default=6,
        help="Mínimo de amostras válidas iniciais para treino Walk-Forward (padrão: 6).",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    df = load_series(args.input)
    partitions = get_cumulative_partitions(df)
    p4_label = partitions[-1][0]

    print(f"[INFO] Série carregada: {len(df)} registros ({df['timestamp'].min()} -> {df['timestamp'].max()})")

    # Avalia os 7 baselines e os 3 modelos tradicionais de ML nas mesmas 4 partições
    base_df = evaluate_all_baselines(df)
    base_df["tipo"] = "Baseline"

    ml_df, p4_ml_preds, imp_df = evaluate_ml_models(df, min_train_samples=args.min_train)
    combined_df = pd.concat([base_df, ml_df], ignore_index=True)

    paired_df = compute_paired_p4_comparison(df, p4_ml_preds)

    # Exporta CSVs consolidados
    combined_df.to_csv(args.output_dir / "comparacao_completa_baselines_e_ml.csv", index=False)
    paired_df.to_csv(args.output_dir / "comparacao_pareada_p4.csv", index=False)
    imp_df.to_csv(args.output_dir / "feature_importance_ml.csv", index=False)

    # Gera os gráficos da Etapa 5
    plot_ml_vs_baselines_bars(combined_df, p4_label, args.output_dir)
    plot_partition_evolution_ml_vs_best_baselines(combined_df, args.output_dir)
    plot_ml_forecast_p4(df, combined_df, p4_ml_preds, p4_label, args.output_dir)
    plot_feature_importance(imp_df, args.output_dir)

    print_comparison_report(combined_df, paired_df, p4_label)
    print(f"\n[OK] Resultados e gráficos da Etapa 5 salvos em: {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
