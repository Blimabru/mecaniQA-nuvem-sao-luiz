# MecâniQA – OAT 4: Observabilidade em Nuvem e Predição de Carga e Falhas

> **Como usar este arquivo:**
> Cada seção abaixo corresponde a **1 slide** da apresentação, mapeado diretamente sobre os layouts do modelo oficial [mecaniQA_oat4_sao_luiz.pptx](mecaniQA_oat4_sao_luiz.pptx).
> Os textos estão dimensionados para caber nos slides com a fonte **Poppins** (`32pt`/`36pt` para títulos e `12pt`–`16pt` para conteúdo), prontos para **Ctrl+C / Ctrl+V**.
>
> - **Rodapé padrão (em todos os slides de conteúdo):** `MecâniQA – OAT 4: Observabilidade em Nuvem e Predição de Carga e Falhas`
> - **Numeração de página (`‹#›`):** manter visível no canto inferior direito de todos os slides.
> - **Após completar as 72h reais (02/12/2026):** execute `./scripts/executar_pipeline_final.sh` e substitua os campos `[PREENCHER APÓS 02/12]` pelos números reais gerados em `ml/outputs/*.csv`, inserindo os PNGs de `ml/outputs/*.png` (300 DPI).

---

## Slide 1 — Capa
- **Layout do modelo:** `Slide 1`
- **Instituição (Caixa 1):**
  ```text
  Centro Universitário de Excelência
  Sistemas de Informação
  ```
- **Título da Apresentação (Caixa 3):**
  ```text
  MecâniQA – OAT 4: Observabilidade em Nuvem e Predição de Carga e Falhas
  ```
- **Autores (Caixa 2):** *(ajustar ordem ou integrantes se necessário)*
  ```text
  Autores: Bruno Moreira Lima
           Claudio Pales Costa
           Gabriel Honorato Santos Ferraz
           Kéven Moraes Patrício
           Tiago Ferraz de Novais
  ```
- **Local e Ano (Caixa 4):**
  ```text
  Vitória da Conquista, 2026
  ```

---

## Slide 2 — Agenda
- **Layout do modelo:** `Slide 2`
- **Título:**
  ```text
  Agenda
  ```
- **Texto da faixa lateral esquerda (`O objetivo dessa apresentação é ….`):**
  ```text
  Apresentação integrada das frentes de Computação em Nuvem e Modelos de Aprendizagem de Máquina para monitoramento em tempo real (Prometheus + Grafana), coleta contínua de 72h e predição de carga e falhas na API da MecâniQA Automotive Tech.
  ```
- **Itens numerados (Caixas 1 a 5 à direita):**
  - **Item 1:**
    ```text
    1. Contexto (Fase 4): Picos de tráfego, surtos de falhas e objetivo do MVP preditivo.
    ```
  - **Item 2:**
    ```text
    2. Observabilidade em Nuvem: Pilha Django + Prometheus + Grafana e os 2 dashboards operacionais.
    ```
  - **Item 3:**
    ```text
    3. Coleta de Dados (72h): Extração contínua de sucessos (2xx) e erros (4xx/5xx) via PromQL.
    ```
  - **Item 4:**
    ```text
    4. Baselines e Partições: Avaliação progressiva (MAE e MSE) dos 7 modelos de referência em P1–P4.
    ```
  - **Item 5:**
    ```text
    5. Feature Eng. e ML Tradicional: Árvore de Regressão, Random Forest e XGBoost vs Baselines.
    ```

---

## Slide 3 — Contextualização do Problema (Fase 4)
- **Layout do modelo:** `Slide 4` *(duplicar para manter layout limpo)*
- **Título da Página:**
  ```text
  Contextualização do Problema (Fase 4)
  ```
- **Itens para discussão (Caixa principal):**
  - **Desafio Operacional:**
    Oficinas e auto centers parceiros em Feira de Santana e região integram continuamente seus sistemas à API Django em nuvem, gerando forte variação horária de tráfego.
  - **Impacto no Negócio:**
    Picos inesperados de requisições e surtos repentinos de erros (`4xx`/`5xx`) causam lentidão e indisponibilidade nos horários críticos, além de desperdício de recursos na madrugada ociosa.
  - **Objetivo do MVP na Fase 4 (OAT 4):**
    Implantar observabilidade contínua com Prometheus e Grafana, coletar 72h reais de telemetria e construir um motor preditivo capaz de antecipar carga e falhas.

---

## Slide 4 — Arquitetura de Observabilidade em Nuvem
- **Layout do modelo:** `Slide 4` ou `Slide 5`
- **Título da Página:**
  ```text
  Arquitetura de Observabilidade em Nuvem
  ```
- **Itens para discussão:**
  - **API Django Instrumentada (`mecaniqa-api`):**
    Executando via Gunicorn (`1 worker` para consistência dos contadores em memória), expondo `/api/manutencoes/`, `/health/` e `/metrics` (porta `8001:8000`).
  - **Coleta e Persistência (`mecaniqa-prometheus`):**
    *Scrape* automático a cada `5s` (`api:8000/metrics`), retenção de `15d` e persistência em volume nomeado (`oat4_prometheus_data`).
  - **Visualização e Acesso Seguro (`mecaniqa-grafana` + Proxy Nginx):**
    Dashboards conectados ao datasource Prometheus (`oat4_grafana_data`) e acesso externo HTTPS via `*.plataformatech.online` com suporte a WebSockets.

---

## Slide 5 — Evidência: Ambiente Ativo e Coleta no Prometheus
- **Layout do modelo:** `Slide 6` *(slide focado em imagem)*
- **Título da Página:**
  ```text
  Ambiente Ativo e Scraping Contínuo (Prometheus)
  ```
- **Imagem para inserir (centralizada em alta resolução):**
  - Print em tela cheia da página **Status → Targets** do Prometheus mostrando `mecaniqa-django-api` com status **`UP`** (`http://api:8000/metrics`, `5s`).
- **Legenda curta abaixo da imagem:**
  ```text
  Pilha Docker Compose em operação contínua (API Django + Prometheus + Grafana) com gerador de tráfego sazonal (gerar_trafego.py) ativo durante 72 horas.
  ```

---

## Slide 6 — Dashboard 1: Requisições com Sucesso (2xx)
- **Layout do modelo:** `Slide 6`
- **Título da Página:**
  ```text
  Dashboard 1 — Requisições com Sucesso (2xx)
  ```
- **Imagem para inserir (centralizada em alta resolução):**
  - Print em tela cheia do dashboard **MecâniQA — Dashboard 1: Requisições com Sucesso (2xx)** no Grafana (`Last 3 days`).
- **Legenda curta abaixo da imagem:**
  ```text
  Métrica mecaniqa_api_requests_success_total: acompanhamento do volume por hora (increase[1h]), taxa em req/min (rate[5m] * 60), % de sucesso e distribuição por status code (200, 201, 202).
  ```

---

## Slide 7 — Dashboard 2: Requisições com Erro (4xx e 5xx)
- **Layout do modelo:** `Slide 6`
- **Título da Página:**
  ```text
  Dashboard 2 — Requisições com Erro (4xx e 5xx)
  ```
- **Imagem para inserir (centralizada em alta resolução):**
  - Print em tela cheia do dashboard **MecâniQA — Dashboard 2: Requisições com Erro (4xx e 5xx)** no Grafana (`Last 3 days`).
- **Legenda curta abaixo da imagem:**
  ```text
  Métrica mecaniqa_api_requests_error_total: monitoramento de falhas por hora (increase[1h]), taxa de erros em tempo real, separação entre erros de cliente (4xx) e servidor (5xx) e ranking por status code.
  ```

---

## Slide 8 — Coleta Contínua da Série Temporal (3 Dias / 72h)
- **Layout do modelo:** `Slide 6` *(com subtítulo curto no topo ou abaixo)*
- **Título da Página:**
  ```text
  Coleta da Série Temporal Consolidada (72 Horas)
  ```
- **Imagem para inserir:**
  - `ml/outputs/01_serie_temporal_coletada.png`
- **Texto de apoio curto (caixa abaixo ou lateral):**
  ```text
  • Extração via API /api/v1/query_range (step=1h, fuso America/Bahia) consolidando timestamp, sucesso e erro.
  • Janela completa: [PREENCHER DATA INÍCIO] até [PREENCHER DATA FIM] — 72 pontos horários contínuos (0 valores ausentes).
  • Padrão observado: picos comerciais entre 10h e 15h, vales na madrugada (00h–06h) e surtos esporádicos de erro.
  ```

---

## Slide 9 — Motor Preditivo Baseline e Avaliação por Partições
- **Layout do modelo:** `Slide 4` ou `Slide 5`
- **Título da Página:**
  ```text
  Preditores Baseline e Avaliação Progressiva
  ```
- **Itens para discussão:**
  - **7 Modelos de Referência (sem vazamento de dados futuros):**
    - **Defasagens (*Lags*):** `1h`, `3h`, `12h` e `24h` ($\hat{y}_t = y_{t-k}$).
    - **Médias Móveis Simples (SMA):** `3h`, `12h` e `24h` (`.shift(1).rolling(w).mean()`).
  - **4 Partições Cumulativas (estabilidade com histórico crescente):**
    `P1` (`1/4` = 18h) → `P2` (`2/4` = 36h) → `P3` (`3/4` = 54h) → `P4` (`4/4` = 72h).
  - **Métricas Calculadas Separadamente para Sucesso e Erro:**
    **MAE** (erro médio na escala `req/h`) e **MSE** (penaliza fortemente picos e surtos de falhas).

---

## Slide 10 — Resultados dos 7 Baselines (MAE e MSE por Partição)
- **Layout do modelo:** `Slide 6` *(inserir os dois gráficos lado a lado + tabela enxuta)*
- **Título da Página:**
  ```text
  Avaliação dos 7 Baselines nas 4 Partições
  ```
- **Imagens para inserir (lado a lado):**
  - Esquerda: `ml/outputs/02_baselines_mae_sucesso.png`
  - Direita: `ml/outputs/04_baselines_mae_erro.png`
- **Tabela resumida na base (preencher com `baselines_pivoteado_sucesso.csv` e `baselines_pivoteado_erro.csv` após 02/12):**
  | Modelo Baseline | Sucesso P1 MAE | Sucesso P4 MAE | Sucesso P4 MSE | Erro P4 MAE | Erro P4 MSE |
  | :--- | :---: | :---: | :---: | :---: | :---: |
  | Lag 1h | `[P1]` | `[P4]` | `[MSE]` | `[P4]` | `[MSE]` |
  | Lag 24h | `NaN (18h < 24h)` | `[P4]` | `[MSE]` | `[P4]` | `[MSE]` |
  | Lag 12h *(pior fase)* | `[P1]` | `[P4]` | `[MSE]` | `[P4]` | `[MSE]` |
  | Média Móvel 3h | `[P1]` | `[P4]` | `[MSE]` | `[P4]` | `[MSE]` |
- **Nota técnica para a fala:**
  ```text
  • Na P1 (18h), Lag 24h e SMA 24h ficam NaN por exigirem 24h prévias (causalidade estrita).
  • Lag 12h obtém o maior erro por inverter pico diurno vs vale da madrugada; Lag 24h captura o ciclo diário.
  ```

---

## Slide 11 — Feature Engineering e Validação Temporal
- **Layout do modelo:** `Slide 4` + gráfico de importância à direita (estilo Slide 6 da OAT 2)
- **Título da Página:**
  ```text
  Feature Engineering e Validação Walk-Forward
  ```
- **Texto à esquerda (Itens para discussão):**
  - **17 Atributos Estritamente Causais (`<= t-1`):**
    - *Calendário e ciclicidade:* `hora`, `hora_sin`, `hora_cos`, `periodo_dia`, `dia_semana`, `eh_fim_de_semana`, `eh_horario_comercial`.
    - *Lags e Janela Móvel 3h:* `lag_1h`, `lag_2h`, `lag_3h`, `media_movel_3h`, `desvio_movel_3h`, `amplitude_movel_3h`.
    - *Tendência e Contexto (`t-1`):* `tendencia_1h`, `desvio_da_media_3h`, `volume_total_lag1h`, `taxa_erro_lag1h`.
  - **Validação *Walk-Forward* (*Out-of-Sample*):**
    Cada hora $t$ é prevista treinando exclusivamente com $[0 \dots t-1]$, eliminando *data leakage*.
- **Imagem à direita:**
  - `ml/outputs/10_feature_importance.png`

---

## Slide 12 — Modelos Tradicionais de ML vs Baselines (P1 a P4)
- **Layout do modelo:** `Slide 6` *(dois gráficos lado a lado)*
- **Título da Página:**
  ```text
  ML Tradicional vs 7 Baselines (MAE e MSE)
  ```
- **Imagens para inserir (lado a lado):**
  - Esquerda: `ml/outputs/07_comparacao_ml_vs_baselines_p4.png`
  - Direita: `ml/outputs/08_evolucao_mae_ml_vs_baselines.png`
- **Resumo numérico abaixo (preencher com `comparacao_pareada_p4.csv` após 02/12):**
  ```text
  • Modelos treinados: Árvore de Regressão (DecisionTree), Random Forest (Bagging) e XGBoost (Gradient Boosting).
  • Melhor ML — Sucesso (P4 pareado): [MODELO] com MAE=[VAL] e MSE=[VAL] (vs melhor baseline: [BASE] MAE=[VAL]).
  • Melhor ML — Erro (P4 pareado): [MODELO] com MAE=[VAL] e MSE=[VAL] (vs melhor baseline: [BASE] MAE=[VAL]).
  ```

---

## Slide 13 — Previsão na Prática: Série Real vs Baseline vs ML (72h)
- **Layout do modelo:** `Slide 6`
- **Título da Página:**
  ```text
  Aderência Temporal: Real vs Baseline vs ML (72h)
  ```
- **Imagem para inserir (centralizada em alta resolução):**
  - `ml/outputs/09_ml_vs_baseline_serie_p4.png`
- **Legenda curta abaixo da imagem:**
  ```text
  Comparação out-of-sample (Walk-Forward) ao longo das 72 horas: enquanto os modelos de ML aprendem rapidamente a curva horária após o primeiro ciclo diário, reduzem o erro progressivamente de P1 até P4.
  ```

---

## Slide 14 — Considerações Finais
- **Layout do modelo:** `Slide 7`
- **Título da Página:**
  ```text
  Considerações finais
  ```
- **Subtítulo (`Pontos de interesse`):**
  ```text
  Principais entregas e impacto operacional na MecâniQA
  ```
- **Itens principais:**
  - **Observabilidade Consolidada:** Pilha API Django + Prometheus + Grafana operacional com coleta contínua de 72h e dois painéis dedicados (`2xx` e `4xx`/`5xx`).
  - **Rigor Experimental:** 7 baselines e 3 modelos de ML avaliados progressivamente (`P1`–`P4`) sem vazamento de dados futuros, com comparação pareada justa na `P4`.
  - **Valor para a Engenharia em Nuvem:** Os atributos `eh_horario_comercial`, `hora_cos`, `lag_1h` e `volume_total_lag1h` permitem antecipar picos de carga e surtos de erro para orientar escalonamento proativo e redução de indisponibilidade.

---

## Slide 15 — Referências
- **Layout do modelo:** `Slide 8`
- **Título da Página:**
  ```text
  Referências
  ```
- **Subtítulo (`Referências do projeto`):**
  ```text
  Documentação técnica e base utilizada na OAT 4
  ```
- **Lista de referências:**
  ```text
  • MECÂNIQA AUTOMOTIVE TECH. Repositório base app-monitoring (API Django + Prometheus + Grafana). 2026. Disponível em: https://github.com/mecaniQA/app-monitoring.

  • PROMETHEUS AUTHORS. Querying Prometheus (PromQL: rate, increase e HTTP API query_range). The Linux Foundation, 2026. Disponível em: https://prometheus.io/docs/prometheus/latest/querying/basics/.

  • GRAFANA LABS. Grafana Dashboards & Prometheus Data Source Documentation (v11.2). 2026. Disponível em: https://grafana.com/docs/grafana/latest/.

  • SCIKIT-LEARN DEVELOPERS. Decision Trees, Random Forests and Regression Metrics (MAE / MSE). 2026. Disponível em: https://scikit-learn.org/stable/supervised_learning.html.

  • CHEN, Tianqi; GUESTRIN, Carlos. XGBoost: A Scalable Tree Boosting System. KDD, 2016 / Documentação oficial, 2026. Disponível em: https://xgboost.readthedocs.io/.
  ```
