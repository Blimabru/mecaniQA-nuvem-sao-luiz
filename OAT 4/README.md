# MecâniQA Automotive Tech — OAT 4 (API Django + Prometheus + Grafana)

Repositório base da **OAT 4 integrada** das disciplinas de **Computação em Nuvem** e **Modelos de Aprendizagem de Máquina**.

Este projeto fornece:
- Uma **API Django** já instrumentada com contadores do **Prometheus** (`/api/manutencoes/` e `/metrics`).
- **Dockerfiles** e `docker-compose.yml` para subir a **API Django**, o **Prometheus** e o **Grafana** (com o datasource Prometheus já conectado).
- Um **script gerador de tráfego** (`scripts/gerar_trafego.py`) e um **script de inicialização** (`run.sh`) que sobem o ambiente e disparam requisições contínuas gerando respostas aleatórias `2xx` (sucesso) e `4xx`/`5xx` (erro) com padrão sazonal diário.
- Scripts para extrair uma janela de 72 pontos horários do Prometheus (`scripts/coletar_dados.py`) e executar a avaliação de baselines e modelos de ML (`scripts/executar_pipeline_final.sh`).

> **Natureza dos dados:** `scripts/gerar_trafego.py` envia requisições HTTP reais ao endpoint da API Django em execução; a view processa cada chamada, escolhe respostas 2xx/4xx/5xx e incrementa os contadores Prometheus, que são raspados de `/metrics`. Portanto, o CSV contém telemetria real desta API sob carga efetivamente processada. O que é artificial é o perfil de carga e a geração probabilística dos status: não são chamadas orgânicas de clientes nem falhas espontâneas de produção.
>
> **Dashboards:** os JSONs dos dois dashboards estão em `grafana/dashboards/`, mas o Grafana não os provisiona automaticamente. Importe-os manualmente seguindo a seção [Dashboards no Grafana](#dashboards-no-grafana).

---

## Estrutura do Repositório

```text
app-monitoring/
├── api/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   └── mecaniqa_api/
│       ├── settings.py
│       ├── urls.py
│       ├── views.py          # Endpoints /api/manutencoes/, /metrics e /health/
│       └── wsgi.py
├── prometheus/
│   ├── Dockerfile
│   └── prometheus.yml        # Scrape da API Django a cada 5s
├── grafana/
│   ├── Dockerfile
│   └── provisioning/
│       └── datasources/
│           └── prometheus.yml
├── scripts/
│   ├── gerar_trafego.py      # Gera tráfego contínuo (2xx, 4xx, 5xx)
│   ├── coletar_dados.py      # Extrai os últimos pontos horários do Prometheus
│   └── executar_pipeline_final.sh # Coleta e executa as etapas de ML
├── grafana/dashboards/       # JSONs para importação manual no Grafana
├── ml/                       # Baselines, feature engineering, ML e resultados
├── data/                     # CSV da série oficial e CSV sintético de teste
├── docker-compose.yml
└── run.sh                    # Sobe a pilha e inicia o gerador de tráfego
```

---

## Pré-requisitos

- **Docker** e **Docker Compose** (`docker compose`)
- **Python 3** (para executar `scripts/gerar_trafego.py` — utiliza apenas biblioteca padrão, sem dependências extras)
- Para o pipeline de análise, crie `ml/.venv` e instale `ml/requirements.txt` seguindo o [guia de ML](ml/README.md#4-tutorial-de-instalação-e-execução-linux-e-windows).

---

## Como Executar

### Opção 1 — Script único (recomendado)
```bash
chmod +x run.sh
./run.sh
```

Esse comando:
1. Constrói e sobe os containers `mecaniqa-api`, `mecaniqa-prometheus` e `mecaniqa-grafana`;
2. Aguarda a API responder em `http://localhost:8001/health/`;
3. Inicia o script `scripts/gerar_trafego.py` para gerar a série temporal contínua de respostas `2xx`, `4xx` e `5xx`.

O host usa a porta `8001` porque a porta `8000` já pode estar ocupada. A aplicação continua escutando na porta `8000` dentro da rede Docker; o Prometheus acessa `http://api:8000/metrics`.
Para usar outra porta publicada, edite o mapeamento em `docker-compose.yml` e defina `API_URL` ao executar `run.sh`, por exemplo `API_URL=http://localhost:8010 ./run.sh`.

### Opção 2 — Passo a passo manual
```bash
# 1. Subir os serviços
docker compose up -d --build

# 2. Iniciar o gerador de tráfego (mantenha-o ativo durante as 72h)
python3 scripts/gerar_trafego.py --url http://localhost:8001
```

Para parar os containers posteriormente:
```bash
docker compose down
```
*(Para apagar também os dados persistidos nos volumes do Prometheus e Grafana, use `docker compose down -v`.)*
O gerador é um processo separado; interrompa-o com `Ctrl+C` ou encerre somente o processo iniciado por você.

---

## Endpoints e Serviços

| Serviço | URL | Credenciais / Detalhes |
| :--- | :--- | :--- |
| Endpoint monitorado | `http://localhost:8001/api/manutencoes/` | Retorna aleatoriamente `2xx`, `4xx` ou `5xx` |
| Métricas Prometheus | `http://localhost:8001/metrics` | Exposto no formato Prometheus |
| Healthcheck | `http://localhost:8001/health/` | Retorna `200 OK` |
| Prometheus UI | `http://localhost:9090` | Retenção configurada para `15d` |
| Grafana UI | `http://localhost:3000` | Usuário: `admin` \| Senha: `admin` |

> Altere as credenciais padrão do Grafana antes de expor a interface fora de um ambiente local/controlado.

---

## Dashboards no Grafana

O datasource Prometheus é provisionado automaticamente. Os dashboards versionados no repositório, porém, precisam ser importados:

1. Abra `http://localhost:3000` e entre no Grafana (`admin` / `admin` na configuração padrão).
2. Selecione **Dashboards → New → Import**.
3. Faça upload de `grafana/dashboards/dashboard_requisicoes_sucesso.json`; selecione o datasource **Prometheus** se solicitado e confirme a importação.
4. Repita com `grafana/dashboards/dashboard_requisicoes_erro.json`.
5. Selecione o período **Last 3 days** ou **Last 6 hours**, conforme a evidência que deseja apresentar.

O dashboard de sucesso monitora contagens `2xx`, volume por hora, taxa por minuto e distribuição por código. O dashboard de erro apresenta volume `4xx`/`5xx`, taxa e quebras por classe/código HTTP.

---

## Coleta de 72 horas e execução da análise

Mantenha o gerador de tráfego e o Prometheus ativos durante a janela de observação. O Prometheus faz *scrape* da API a cada 5 segundos e retém as amostras por 15 dias. A série usada pelos modelos é horária e contém `timestamp`, `sucesso` e `erro`; as consultas são:

```promql
sum(increase(mecaniqa_api_requests_success_total[1h]))
sum(increase(mecaniqa_api_requests_error_total[1h]))
```

Depois que houver pelo menos 72 horas de observação, execute na raiz do projeto:

```bash
bash scripts/executar_pipeline_final.sh
```

O script coleta a janela mais recente via `http://localhost:9090`, grava `data/serie_temporal_3dias.csv` e executa os 7 baselines e os modelos tradicionais. A execução sobrescreve esse CSV e atualiza `ml/outputs/`; preserve uma cópia antes de rodar novamente se precisar manter resultados anteriores.

Antes de apresentar os resultados, confira no terminal do coletor `Pontos coletados: 72 / 72` e `Valores ausentes: 0`. A janela contém 72 observações consecutivas, cada uma calculada para um intervalo de 1h. Como o primeiro e o último carimbo de tempo são incluídos, eles ficam separados por 71h (72 pontos produzem 71 intervalos entre timestamps).

**Saídas principais:**

- `data/serie_temporal_3dias.csv`: série temporal de sucesso/erro usada nas análises.
- `ml/outputs/baselines_metricas_detalhadas.csv`: MAE, MSE, RMSE e número de previsões válidas por alvo, partição e baseline.
- `ml/outputs/comparacao_completa_baselines_e_ml.csv`: métricas dos 7 baselines e 3 modelos ML nas quatro partições.
- `ml/outputs/comparacao_pareada_p4.csv`: comparação dos dez modelos nos mesmos instantes válidos da P4.
- `ml/outputs/feature_importance_ml.csv`: importância de atributos dos modelos de árvore.
- `ml/outputs/*.png`: gráficos da série, métricas e comparações.

As consultas `increase()` podem produzir valores decimais: o Prometheus estima/extrapola o crescimento do contador entre scrapes. Isso é normal e não indica frações literais de requisição.

Para a documentação detalhada dos baselines, MAE/MSE/RMSE, features, hiperparâmetros, modelos, partições e interpretação dos resultados, consulte [ml/README.md](ml/README.md). O roteiro de apresentação com os resultados desta execução está em [docs/apresentacao/apresentacao_oat4.md](docs/apresentacao/apresentacao_oat4.md).

---

## Métricas Expostas no Prometheus

| Métrica | Tipo | Labels | Descrição |
| :--- | :--- | :--- | :--- |
| `mecaniqa_api_requests_success_total` | Counter | `endpoint`, `status_code` | Total acumulado de requisições com sucesso (`2xx`) |
| `mecaniqa_api_requests_error_total` | Counter | `endpoint`, `status_code`, `error_class` | Total acumulado de requisições com erro (`4xx` e `5xx`) |
| `mecaniqa_api_requests_total` | Counter | `endpoint`, `status_code`, `status_class` | Total acumulado geral por classe de status (`2xx`, `4xx`, `5xx`) |

Um **Counter** é um contador cumulativo: cresce à medida que chegam requisições e pode reiniciar se o processo da API for reiniciado. `sum(...)` agrega as séries que diferem pelos labels; `increase(counter[1h])` estima o volume adicionado na última hora e `rate(counter[5m])` estima a taxa média por segundo na janela de cinco minutos. Multiplicar `rate` por `60` converte para requisições por minuto. Como o Prometheus extrapola entre *scrapes*, `increase()` pode resultar em valores decimais.

### Exemplos de consultas PromQL para os Dashboards no Grafana
- **Requisições com sucesso por hora:**
  ```promql
  sum(increase(mecaniqa_api_requests_success_total[1h]))
  ```
- **Requisições com erro por hora:**
  ```promql
  sum(increase(mecaniqa_api_requests_error_total[1h]))
  ```
- **Taxa de sucesso por minuto (tempo real):**
  ```promql
  sum(rate(mecaniqa_api_requests_success_total[5m])) * 60
  ```
- **Taxa de erro por minuto (tempo real):**
  ```promql
  sum(rate(mecaniqa_api_requests_error_total[5m])) * 60
  ```

---

## Exemplo de Coleta dos 3 Dias via API do Prometheus (Python)

Os estudantes podem extrair a série temporal horária diretamente da API HTTP do Prometheus (`/api/v1/query_range`):

```python
import time
import urllib.parse
import urllib.request
import json
import pandas as pd

PROM_URL = "http://localhost:9090/api/v1/query_range"
end = int(time.time())
start = end - 71 * 3600  # 72 pontos horários, incluindo os dois extremos

def fetch_series(promql: str, col_name: str) -> pd.DataFrame:
    params = urllib.parse.urlencode({
        "query": promql,
        "start": start,
        "end": end,
        "step": "1h",
    })
    with urllib.request.urlopen(f"{PROM_URL}?{params}") as resp:
        data = json.loads(resp.read().decode())
    values = data["data"]["result"][0]["values"]
    df = pd.DataFrame(values, columns=["timestamp", col_name])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="s")
    df[col_name] = df[col_name].astype(float)
    return df

df_sucesso = fetch_series("sum(increase(mecaniqa_api_requests_success_total[1h]))", "sucesso")
df_erro = fetch_series("sum(increase(mecaniqa_api_requests_error_total[1h]))", "erro")
df = pd.merge(df_sucesso, df_erro, on="timestamp", how="outer").sort_values("timestamp")
df.to_csv("serie_temporal_3dias.csv", index=False)
```
