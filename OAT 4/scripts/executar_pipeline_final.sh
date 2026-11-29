#!/usr/bin/env bash
set -euo pipefail

# Executa o pipeline completo após a coleta de 72h no Prometheus:
#   1. Extrai a série temporal de 3 dias (72h) via API HTTP do Prometheus -> data/serie_temporal_3dias.csv
#   2. Avalia os 7 modelos baseline nas 4 partições cumulativas -> ml/outputs/
#   3. Executa Feature Engineering, treina os 3 modelos ML (Walk-Forward) e compara -> ml/outputs/

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OAT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$OAT_DIR"

PYTHON_ML="$OAT_DIR/ml/.venv/bin/python"
if [ ! -x "$PYTHON_ML" ]; then
  echo "[ERRO] Ambiente virtual não encontrado em $PYTHON_ML"
  echo "       Siga as instruções de instalação em ml/README.md antes de executar."
  exit 1
fi

echo "=================================================================="
echo " MecâniQA — OAT 4: Pipeline Completo Pós-Coleta (72h)"
echo "=================================================================="

echo ""
echo "[1/3] Coletando série temporal de 3 dias do Prometheus..."
python3 scripts/coletar_dados.py --prom-url "${PROM_URL:-http://localhost:9090}"

echo ""
echo "[2/3] Avaliando os 7 modelos baseline nas 4 partições (MAE e MSE)..."
MPLCONFIGDIR=/tmp/mpl "$PYTHON_ML" ml/avaliar_baselines.py

echo ""
echo "[3/3] Executando Feature Engineering e modelos ML (Walk-Forward)..."
OMP_NUM_THREADS=1 MPLCONFIGDIR=/tmp/mpl "$PYTHON_ML" ml/treinar_ml.py

echo ""
echo "[CONCLUÍDO] Todos os CSVs e gráficos oficiais (300 DPI) foram salvos em:"
echo "            $OAT_DIR/ml/outputs"
