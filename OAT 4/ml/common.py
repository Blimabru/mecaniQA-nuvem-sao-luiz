"""
Utilitários compartilhados entre os experimentos de Baseline (Etapa 4)
e Machine Learning tradicional (Etapa 5) — MecâniQA Automotive Tech (OAT 4).
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "serie_temporal_3dias.csv"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"

TARGETS = [
    ("sucesso", "Requisições com Sucesso (2xx)"),
    ("erro", "Requisições com Erro (4xx e 5xx)"),
]

BASELINE_ORDER = [
    "Lag 1h",
    "Lag 3h",
    "Lag 12h",
    "Lag 24h",
    "Média Móvel 3h",
    "Média Móvel 12h",
    "Média Móvel 24h",
]


def load_series(csv_path: Path) -> pd.DataFrame:
    """
    Carrega a série temporal consolidada a partir do CSV gerado pela Etapa 3,
    ordena cronologicamente e garante tipos numéricos nos alvos.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo de série temporal não encontrado: {csv_path}")

    df = pd.read_csv(csv_path)
    required_cols = {"timestamp", "sucesso", "erro"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes no CSV: {sorted(missing)}")

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["sucesso"] = pd.to_numeric(df["sucesso"], errors="coerce")
    df["erro"] = pd.to_numeric(df["erro"], errors="coerce")
    df = df.dropna(subset=["timestamp", "sucesso", "erro"]).sort_values("timestamp")
    df = df.reset_index(drop=True)

    if df.empty:
        raise ValueError("A série temporal carregada está vazia após limpeza.")

    return df


def get_cumulative_partitions(df: pd.DataFrame) -> list[tuple[str, pd.DataFrame]]:
    """
    Divide a série em 4 partições cumulativas conforme especificação da OAT 4:
      - 1ª Partição: 1/4 dos dados (primeiras 18h em uma coleta de 72h)
      - 2ª Partição: 2/4 dos dados (primeiras 36h)
      - 3ª Partição: 3/4 dos dados (primeiras 54h)
      - 4ª Partição: 4/4 dos dados (todas as 72h / 3 dias completos)
    """
    n = len(df)
    fractions = [
        (1, "1/4"),
        (2, "2/4"),
        (3, "3/4"),
        (4, "4/4"),
    ]
    partitions: list[tuple[str, pd.DataFrame]] = []
    for idx, frac_label in fractions:
        end_idx = max(1, round(n * idx / 4))
        part_df = df.iloc[:end_idx].copy().reset_index(drop=True)
        label = f"P{idx} ({frac_label} - {len(part_df)}h)"
        partitions.append((label, part_df))
    return partitions


def build_baseline_predictions(series: pd.Series) -> dict[str, pd.Series]:
    """
    Constrói os 7 preditores de baseline sem vazamento de dados futuros:
      - Lags de 1h, 3h, 12h e 24h: y_hat(t) = y(t - k)
      - Médias Móveis Simples de 3h, 12h e 24h: média das k horas anteriores (t-1..t-k)
    """
    return {
        "Lag 1h": series.shift(1),
        "Lag 3h": series.shift(3),
        "Lag 12h": series.shift(12),
        "Lag 24h": series.shift(24),
        "Média Móvel 3h": series.shift(1).rolling(window=3, min_periods=3).mean(),
        "Média Móvel 12h": series.shift(1).rolling(window=12, min_periods=12).mean(),
        "Média Móvel 24h": series.shift(1).rolling(window=24, min_periods=24).mean(),
    }


def compute_regression_metrics(
    y_true: pd.Series,
    y_pred: pd.Series,
) -> dict[str, float | int]:
    """
    Calcula MAE, MSE e RMSE apenas sobre os instantes com previsão válida (não-nula).
    Retorna NaN quando a partição ainda é menor que a janela exigida (ex.: 24h em P1=18h).
    """
    valid_mask = y_true.notna() & y_pred.notna()
    n_valid = int(valid_mask.sum())
    if n_valid == 0:
        return {"n_validos": 0, "mae": np.nan, "mse": np.nan, "rmse": np.nan}

    yt = y_true[valid_mask]
    yp = y_pred[valid_mask]
    mae = float(mean_absolute_error(yt, yp))
    mse = float(mean_squared_error(yt, yp))
    return {
        "n_validos": n_valid,
        "mae": mae,
        "mse": mse,
        "rmse": float(np.sqrt(mse)),
    }
