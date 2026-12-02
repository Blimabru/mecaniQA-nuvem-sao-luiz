# MecâniQA – OAT 4: Observabilidade em Nuvem e Predição de Carga e Falhas

> **Como usar este arquivo:**
> Cada seção abaixo corresponde a **1 slide** da apresentação, mapeado diretamente sobre os layouts do modelo oficial [mecaniQA_oat4_sao_luiz.pptx](mecaniQA_oat4_sao_luiz.pptx).
> Este Markdown é o roteiro-fonte: copie daqui os textos para montar os slides no modelo oficial. As seções finais de resultados detalhados e arguição são material de apoio, não precisam ser copiadas integralmente para os slides.
> Os textos principais estão dimensionados para caber nos slides com a fonte **Poppins** (`32pt`/`36pt` para títulos e `12pt`–`16pt` para conteúdo), prontos para **Ctrl+C / Ctrl+V**.
>
> - **Rodapé padrão (em todos os slides de conteúdo):** `MecâniQA – OAT 4: Observabilidade em Nuvem e Predição de Carga e Falhas`
> - **Numeração de página (`‹#›`):** manter visível no canto inferior direito de todos os slides.
> - **Resultados desta versão:** roteiro preenchido com a execução de 02/12/2026 e os arquivos em `ml/outputs/`. Se a pipeline for executada novamente, atualize as datas, métricas e gráficos a partir dos CSVs/PNGs novos.
> - **Natureza dos dados:** `gerar_trafego.py` envia requisições HTTP reais à API Django em execução. A view processa cada chamada e incrementa os contadores, que o Prometheus raspa de `/metrics`; portanto, a telemetria é real da API sob carga efetivamente processada. O perfil de volume e a seleção probabilística de respostas 2xx/4xx/5xx são artificiais/controlados — não são tráfego orgânico de clientes nem falhas espontâneas de produção.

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
    Implantar observabilidade contínua com Prometheus e Grafana, coletar 72h de telemetria real da API Django em execução, alimentada por requisições HTTP geradas/controladas, e construir um motor preditivo capaz de estimar carga e respostas de erro.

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
  Pilha Docker Compose (API Django + Prometheus + Grafana) com scraping de 5s. O gerador enviou requisições HTTP ao endpoint da API durante a janela; a série é telemetria real dos contadores da aplicação sob essa carga efetiva, embora o padrão de volume e os status tenham sido gerados/controlados, não originados por clientes.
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
  • Janela analisada: 29/11/2026 13:33:55 até 02/12/2026 12:33:55 (America/Bahia), com 72 pontos horários consecutivos e 0 valores ausentes.
  • Os timestamps extremos distam 71h porque são 72 observações inclusivas, espaçadas por 1h; cada observação representa o aumento estimado na janela anterior de 1h.
  • Os contadores somaram 304.780,35 sucessos e 112.382,10 erros. Valores decimais são esperados porque Prometheus extrapola `increase()` entre scrapes.
  • O tráfego é simulado pelo gerador; a coleta é feita das métricas expostas pela API e armazenadas no Prometheus.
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
- **Resumo numérico real da P4 (requisições por hora):**
  | Modelo Baseline | Sucesso P1 MAE | Sucesso P4 MAE | Sucesso P4 MSE | Erro P4 MAE | Erro P4 MSE |
  | :--- | :---: | :---: | :---: | :---: | :---: |
  | Lag 1h | 504,23 | 586,87 | 483.630,87 | 307,43 | 152.671,86 |
  | Lag 3h | 1.477,52 | 1.696,68 | 3.955.331,63 | 794,30 | 1.260.677,65 |
  | Lag 12h | 4.363,89 | 4.474,03 | 23.560.525,69 | 2.731,46 | 6.863.950,46 |
  | Lag 24h | NaN | 80,45 | 10.621,58 | 29,85 | 1.833,11 |
  | Média Móvel 3h | 1.005,64 | 1.138,32 | 1.790.376,37 | 538,06 | 571.075,69 |
  | Média Móvel 12h | 1.664,34 | 2.735,23 | 9.587.471,33 | 810,21 | 2.693.038,04 |
  | Média Móvel 24h | NaN | 2.237,31 | 5.970.674,44 | 1.220,72 | 1.816.819,84 |
- **Nota técnica para a fala:**
  ```text
  • Na P1 (18h), Lag 24h e SMA 24h ficam sem previsões válidas (representadas por NaN), pois exigem 24 observações anteriores.
  • Lag 24h é o melhor baseline na P4: ele compara a mesma hora em dias consecutivos e acompanha a sazonalidade diária simulada.
  • Lag 12h tem o maior erro nas quatro partições: desloca a previsão em meio ciclo, aproximando picos diurnos dos vales da madrugada.
  • O MSE está em (requisições/hora)²; seu valor numérico é maior e amplifica erros grandes, portanto não se compara diretamente à escala do MAE.
  ```
- **Para explicar os gráficos:** `02` e `04` mostram evolução do MAE; `03` e `05` mostram evolução do MSE. `06_baselines_comparacao_p4.png` compara a série observada com o melhor baseline na P4. Os valores completos de todos os modelos, partições e duas métricas estão no apêndice deste roteiro e nos CSVs `baselines_metricas_detalhadas.csv` e `baselines_pivoteado_*.csv`.

---

## Slide 11 — Feature Engineering e Validação Temporal
- **Layout do modelo:** `Slide 4` + gráfico de importância à direita (estilo Slide 6 da OAT 2)
- **Título da Página:**
  ```text
  Feature Engineering e Validação Walk-Forward
  ```
- **Texto à esquerda (Itens para discussão):**
  - **17 atributos sem uso de valores futuros do alvo:**
    - *Calendário e ciclicidade:* `hora`, `hora_sin`, `hora_cos`, `periodo_dia`, `dia_semana`, `eh_fim_de_semana`, `eh_horario_comercial`.
    - *Lags e Janela Móvel 3h:* `lag_1h`, `lag_2h`, `lag_3h`, `media_movel_3h`, `desvio_movel_3h`, `amplitude_movel_3h`.
    - *Tendência e Contexto (`t-1`):* `tendencia_1h`, `desvio_da_media_3h`, `volume_total_lag1h`, `taxa_erro_lag1h`.
    - *Precisão temporal:* as features de calendário usam o timestamp `t`, conhecido no instante da previsão; lags, tendências e janelas estatísticas usam apenas valores observados até `t-1`.
  - **Validação *Walk-Forward* (*Out-of-Sample*):**
    Cada hora $t$ é prevista treinando exclusivamente com $[0 \dots t-1]$, eliminando *data leakage*.
- **Imagem à direita:**
  - `ml/outputs/10_feature_importance.png`
- **Como interpretar a importância:** `eh_horario_comercial` foi a feature de maior importância nos três modelos para ambos os alvos. Em Random Forest, por exemplo, `hora_cos` também se destacou para sucesso (0,3674) e `volume_total_lag1h` para erro (0,3730). Importância de árvore indica contribuição para as divisões do modelo, não causalidade nem garantia de que o atributo será sempre mais importante em outra amostra.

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
- **Resumo numérico real da comparação pareada da P4 (48 mesmos instantes para todos os modelos):**
  ```text
  • Modelos treinados: Árvore de Regressão (DecisionTree), Random Forest (Bagging) e XGBoost (Gradient Boosting).
  • Melhor ML — Sucesso: XGBoost, MAE=113,39 e MSE=21.626,69. Melhor baseline: Lag 24h, MAE=80,45 e MSE=10.621,58.
  • Melhor ML — Erro: XGBoost, MAE=73,76 e MSE=16.461,38. Melhor baseline: Lag 24h, MAE=29,85 e MSE=1.833,11.
  • Conclusão: neste conjunto curto, o ML não superou o melhor baseline; o Lag 24h foi superior nos dois alvos na comparação justa sobre os mesmos 48 instantes.
  ```
- **Distinção importante para a fala:** as métricas por partição na tabela geral avaliam cada modelo nos instantes em que ele tem previsão (por exemplo, 63 previsões ML contra 48 do Lag 24h em P4). Como as amostras diferem, compare modelos pela tabela `comparacao_pareada_p4.csv`, calculada nos mesmos 48 instantes.
- **Interpretação do gráfico `07`:** mostra MAE e MSE da P4 usando os pontos válidos próprios de cada modelo; não é a comparação pareada. O gráfico `08` mostra a evolução do MAE de três baselines selecionados (`Lag 1h`, `Lag 24h`, `Média Móvel 3h`) e dos três modelos ML, não de todos os sete baselines.

---

## Slide 13 — Previsão na Prática: Série Observada vs Baseline vs ML (72h)
- **Layout do modelo:** `Slide 6`
- **Título da Página:**
  ```text
  Aderência Temporal: Observado vs Baseline vs ML (72h)
  ```
- **Imagem para inserir (centralizada em alta resolução):**
  - `ml/outputs/09_ml_vs_baseline_serie_p4.png`
- **Legenda curta abaixo da imagem:**
  ```text
  Previsões out-of-sample (Walk-Forward) e métricas da telemetria real coletada da API durante 72 horas de requisições HTTP geradas/controladas. A previsão só aparece depois do período de aquecimento. O erro do ML cai de P1 a P4 para o alvo sucesso, mas essa tendência não ocorre em todos os modelos/partições de erro; avalie as métricas em vez de generalizar.
  ```
- **Leitura crítica:** em sucesso, o XGBoost reduz o MAE de 905,08 (P1) para 278,24 (P4); em erro, seu MAE é 428,07 (P1), 307,74 (P2), 221,73 (P3) e 166,31 (P4). Ainda assim, na P4 pareada o Lag 24h tem menor erro para os dois alvos. Os valores do gráfico não demonstram por si só superioridade estatística.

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
  - **Observabilidade:** API instrumentada e scraping Prometheus a cada 5s; apresentar evidências do target `UP` e dos dois dashboards no Grafana.
  - **Dados:** 72 pontos horários contínuos de métricas da API sob tráfego gerado pelo simulador; a carga não representa requisições reais de oficinas.
  - **Rigor experimental:** 7 baselines e 3 modelos de ML avaliados progressivamente (`P1`–`P4`) sem usar valores futuros do alvo; comparação pareada justa na P4.
  - **Resultado e limitação:** Lag 24h superou os modelos ML nesta série curta. São necessários mais dias e tráfego representativo para verificar estabilidade, generalização e utilidade operacional antes de automatizar escalonamento.

---

## Slide 15 — Referências
- **Layout do modelo:** `Slide 8`
- **Título da Página:**
  ```text
  Referências
  ```

---

## Apêndice de resultados — tabelas completas para consulta e cópia

> Estas tabelas reproduzem os resultados da execução apresentada em 02/12/2026. Não é necessário colocar todas em um único slide: use-as como slides de apoio ou consulte-as durante a arguição. MAE está em requisições/hora; MSE está em (requisições/hora)². `—` significa que não houve nenhuma previsão válida naquela partição, não que o erro foi zero.

### A. Baselines de sucesso (`2xx`): MAE e MSE nas quatro partições

| Modelo | MAE P1 | MAE P2 | MAE P3 | MAE P4 | MSE P1 | MSE P2 | MSE P3 | MSE P4 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lag 1h | 504,23 | 569,28 | 573,10 | 586,87 | 336.771,80 | 439.231,43 | 459.408,71 | 483.630,87 |
| Lag 3h | 1.477,52 | 1.708,10 | 1.651,78 | 1.696,68 | 2.752.844,22 | 3.768.245,61 | 3.724.715,33 | 3.955.331,63 |
| Lag 12h | 4.363,89 | 4.462,70 | 4.456,29 | 4.474,03 | 21.889.676,48 | 23.537.001,95 | 23.332.661,79 | 23.560.525,69 |
| Lag 24h | — | 69,26 | 87,65 | 80,45 | — | 8.491,46 | 12.349,03 | 10.621,58 |
| Média Móvel 3h | 1.005,64 | 1.141,54 | 1.107,83 | 1.138,32 | 1.287.181,42 | 1.701.952,27 | 1.694.238,11 | 1.790.376,37 |
| Média Móvel 12h | 1.664,34 | 2.709,94 | 2.581,04 | 2.735,23 | 3.865.124,81 | 9.304.282,82 | 8.795.751,07 | 9.587.471,33 |
| Média Móvel 24h | — | 1.977,67 | 2.180,86 | 2.237,31 | — | 4.726.505,16 | 5.698.072,75 | 5.970.674,44 |

### B. Baselines de erro (`4xx` e `5xx`): MAE e MSE nas quatro partições

| Modelo | MAE P1 | MAE P2 | MAE P3 | MAE P4 | MSE P1 | MSE P2 | MSE P3 | MSE P4 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lag 1h | 260,89 | 318,16 | 320,80 | 307,43 | 127.813,34 | 162.430,56 | 165.298,34 | 152.671,86 |
| Lag 3h | 794,30 | 973,63 | 922,42 | 913,15 | 1.119.662,25 | 1.376.365,08 | 1.274.560,70 | 1.260.677,65 |
| Lag 12h | 2.731,46 | 2.354,31 | 2.409,23 | 2.364,22 | 8.525.998,62 | 6.819.737,39 | 7.058.544,49 | 6.863.950,46 |
| Lag 24h | — | 29,79 | 34,85 | 29,85 | — | 1.689,77 | 2.459,51 | 1.833,11 |
| Média Móvel 3h | 538,06 | 648,94 | 625,14 | 611,46 | 510.433,30 | 622.663,23 | 592.621,70 | 571.075,69 |
| Média Móvel 12h | 810,21 | 1.499,35 | 1.424,21 | 1.467,21 | 942.686,84 | 2.768.811,22 | 2.577.621,80 | 2.693.038,04 |
| Média Móvel 24h | — | 1.292,76 | 1.267,37 | 1.220,72 | — | 2.078.430,65 | 2.010.874,16 | 1.816.819,84 |

### C. Modelos tradicionais de ML: resultados por partição

Os três modelos são avaliados sobre os mesmos `n_validos` dentro de cada partição: P1 = 9, P2 = 27, P3 = 45 e P4 = 63 previsões. O aquecimento inicial ocorre porque as features precisam de histórico e o treinamento exige pelo menos seis amostras válidas antes de começar a prever.

**Sucesso (`2xx`) — MAE**

| Modelo | P1 | P2 | P3 | P4 |
| :--- | ---: | ---: | ---: | ---: |
| Árvore de Regressão | 1.164,99 | 836,60 | 634,36 | 501,63 |
| Random Forest | 926,62 | 706,20 | 514,03 | 399,67 |
| XGBoost | 905,08 | 510,15 | 351,14 | 278,24 |

**Sucesso (`2xx`) — MSE**

| Modelo | P1 | P2 | P3 | P4 |
| :--- | ---: | ---: | ---: | ---: |
| Árvore de Regressão | 2.837.025,21 | 1.410.594,55 | 917.210,81 | 673.502,08 |
| Random Forest | 1.275.374,07 | 948.136,68 | 600.920,15 | 435.736,37 |
| XGBoost | 2.650.800,85 | 1.027.950,62 | 624.992,39 | 450.972,05 |

**Erro (`4xx`/`5xx`) — MAE**

| Modelo | P1 | P2 | P3 | P4 |
| :--- | ---: | ---: | ---: | ---: |
| Árvore de Regressão | 159,98 | 282,77 | 231,16 | 182,00 |
| Random Forest | 303,18 | 338,21 | 257,63 | 201,34 |
| XGBoost | 428,07 | 307,74 | 221,73 | 166,31 |

**Erro (`4xx`/`5xx`) — MSE**

| Modelo | P1 | P2 | P3 | P4 |
| :--- | ---: | ---: | ---: | ---: |
| Árvore de Regressão | 36.001,76 | 135.004,83 | 104.088,18 | 76.037,43 |
| Random Forest | 173.855,61 | 190.514,72 | 130.563,26 | 95.784,52 |
| XGBoost | 783.832,63 | 374.878,25 | 232.813,30 | 166.765,75 |

### D. Comparação pareada da P4 — todos avaliados nos mesmos 48 instantes

Esta comparação remove o viés de comparar previsões feitas em horários diferentes. É a tabela correta para responder “qual modelo foi melhor na P4?”.

**Sucesso (`2xx`)**

| Modelo | MAE pareado | MSE pareado |
| :--- | ---: | ---: |
| Lag 24h | 80,45 | 10.621,58 |
| XGBoost | 113,39 | 21.626,69 |
| Random Forest | 173,47 | 50.548,23 |
| Árvore de Regressão | 294,50 | 153.459,78 |
| Lag 1h | 586,25 | 482.411,66 |
| Média Móvel 3h | 1.116,43 | 1.732.497,29 |
| Lag 3h | 1.658,60 | 3.823.470,54 |
| Média Móvel 24h | 2.237,31 | 5.970.674,44 |
| Média Móvel 12h | 2.700,86 | 9.329.351,45 |
| Lag 12h | 4.474,30 | 23.534.697,62 |

**Erro (`4xx`/`5xx`)**

| Modelo | MAE pareado | MSE pareado |
| :--- | ---: | ---: |
| Lag 24h | 29,85 | 1.833,11 |
| XGBoost | 73,76 | 16.461,38 |
| Random Forest | 138,19 | 48.446,66 |
| Árvore de Regressão | 139,98 | 44.962,83 |
| Lag 1h | 306,80 | 152.362,74 |
| Média Móvel 3h | 598,85 | 554.499,56 |
| Lag 3h | 896,87 | 1.224.915,10 |
| Média Móvel 24h | 1.220,72 | 1.816.819,84 |
| Média Móvel 12h | 1.508,88 | 2.803.803,22 |
| Lag 12h | 2.366,04 | 6.868.354,77 |

### E. Como explicar a saída do terminal e os artefatos

1. **`Pontos coletados: 72 / 72` e `Valores ausentes: 0`:** houve 72 carimbos de tempo horários e cada um tem valores para sucesso e erro. Os timestamps são separados por 3.600 segundos. Como o primeiro e o último ponto são ambos incluídos, eles distam 71h; são 72 observações, não 73.
2. **Somas de sucesso e erro:** são as somas das 72 estimativas horárias de `increase(...[1h])`. O valor pode ser decimal porque Prometheus estima/extrapola o aumento do contador entre scrapes. Isso não significa fração de requisição atendida.
3. **Partições:** para 72 linhas, P1/P2/P3/P4 contêm 18/36/54/72 linhas, respectivamente. São cumulativas: P2 inclui P1, P3 inclui P2 e P4 inclui as anteriores.
4. **Período de aquecimento dos baselines:** na P4, `n_validos` é 71 para Lag 1h, 69 para Lag 3h/SMA 3h, 60 para Lag 12h/SMA 12h e 48 para Lag 24h/SMA 24h. As primeiras observações não têm histórico suficiente para prever; métricas são calculadas apenas nos pontos válidos.
5. **`NaN` em P1 para modelos de 24h:** P1 só tem 18 observações, portanto não existe qualquer instante avaliável com 24 horas completas de histórico. A partir de P2 há 12 previsões válidas; P3 tem 30; P4 tem 48.
6. **MAE e MSE:** MAE é o desvio absoluto médio, na unidade de requisições/hora. MSE é a média dos desvios ao quadrado, em (requisições/hora)²; penaliza muito mais picos e valores extremos. Não compare a magnitude numérica do MSE diretamente com a do MAE.
7. **Por que Lag 24h vence nesta série:** o gerador introduz forte padrão horário diário; o Lag 24h reutiliza o valor da mesma hora do dia anterior. O resultado é válido para este período, mas não prova que esse baseline sempre vencerá com outras cargas ou em períodos mais longos.
8. **Por que ML tem menos previsões válidas:** as features autorregressivas precisam de três horas anteriores, e o Walk-Forward espera seis linhas válidas de treinamento. Por isso, as previsões ML começam após nove observações da série; a P4 tem 63 previsões por modelo.
9. **Comparação geral vs pareada:** o CSV `comparacao_completa_baselines_e_ml.csv` mede cada modelo nos próprios instantes disponíveis. Para uma comparação direta, `comparacao_pareada_p4.csv` restringe todos os dez modelos à interseção dos mesmos 48 horários disponíveis para Lag 24h e todos os outros.
10. **Importância de features:** `feature_importance_ml.csv` registra importância calculada pelos modelos de árvore ajustados ao histórico da P4. `eh_horario_comercial` lidera nos três modelos para ambos os alvos. Em Random Forest, para sucesso, `hora_cos` tem importância 0,3674; para erro, `volume_total_lag1h` tem 0,3730. Essa medida descreve as divisões do modelo; não demonstra causalidade.
11. **Arquivos de imagem:** `01` mostra as duas séries e as fronteiras das partições; `02`–`05` mostram MAE/MSE dos baselines por alvo; `06` mostra real vs melhor baseline na P4; `07` compara todos os 10 modelos na P4 com os pontos válidos próprios de cada um; `08` mostra evolução do MAE de três baselines selecionados e três modelos ML; `09` compara valores reais, melhor baseline e melhor ML; `10` mostra importância de atributos.
12. **Limitação experimental:** embora as métricas venham do Prometheus/API, o gerador é um simulador sazonal. Assim, os resultados validam o pipeline e o comportamento sob o padrão gerado, não a capacidade de prever tráfego real de oficinas. A janela de três dias também é pequena para afirmar generalização.

### F. Perguntas prováveis da banca — respostas curtas e tecnicamente defensáveis

1. **Os dados são reais ou sintéticos?**
   - As amostras são telemetria real coletada pelo Prometheus da API em execução. `gerar_trafego.py` faz chamadas HTTP reais ao endpoint; a view atende cada chamada e incrementa os contadores. O gerador controla o volume e o parâmetro de erro, e a view sorteia os status 2xx/4xx/5xx. Logo, o serviço e as medições são reais, mas a carga é sintética/controlada, não tráfego orgânico de oficinas nem falhas espontâneas.
2. **Por que os dados têm casas decimais se contam requisições?**
   - As consultas usam `increase(counter[1h])`. O Prometheus estima o crescimento e extrapola entre scrapes para cobrir a janela; por isso, o resultado pode ser decimal mesmo que o contador incremente por números inteiros.
3. **Por que são 72 pontos, mas o intervalo entre primeiro e último timestamp é 71 horas?**
   - Há 72 marcas horárias, incluindo o primeiro e o último ponto. Entre 72 observações consecutivas existem 71 intervalos; cada observação representa o aumento estimado em uma janela de uma hora. Não há lacuna na série.
4. **O que representam as quatro partições?**
   - São prefixos cronológicos cumulativos da mesma série: P1 usa as primeiras 18 observações, P2 as primeiras 36, P3 as primeiras 54 e P4 todas as 72. Isso permite observar como as métricas mudam com mais histórico; as partições não são quatro grupos independentes.
5. **Por que Lag 24h e média móvel 24h não têm resultado na P1?**
   - P1 tem 18 pontos e ambos os preditores requerem 24 observações passadas. Não há qualquer previsão válida, logo MAE/MSE são `NaN`; imputar um valor inventado ou recorrer a dados futuros seria incorreto.
6. **Como são calculadas as previsões dos baselines?**
   - Lag `k` usa `y[t-k]`. A média móvel de janela `w` usa a média de `y[t-w]` até `y[t-1]`, implementada por `.shift(1).rolling(w, min_periods=w).mean()`. O `shift(1)` exclui a resposta atual e evita vazamento do alvo.
7. **Por que o Lag 12h erra tanto?**
   - A carga HTTP gerada/controlada tem padrão diário. Doze horas deslocam uma previsão para aproximadamente a fase oposta do ciclo, relacionando horários comerciais com madrugada; o Lag 24h, por sua vez, compara horas equivalentes de dias consecutivos.
8. **Qual a diferença entre MAE e MSE?**
   - MAE é o erro absoluto médio e mantém a unidade de requisições/hora. MSE calcula a média dos erros ao quadrado, fica em unidades ao quadrado e penaliza muito erros extremos. Um MSE numericamente maior não significa que a unidade seja a mesma ou que possa ser comparado diretamente ao MAE.
9. **Por que os modelos ML não têm 72 previsões?**
   - O Walk-Forward só prediz depois de haver features válidas e seis exemplos para treino. Com as features que precisam de três lags, as primeiras nove horas são período de aquecimento; restam 9 previsões em P1 e 63 em P4.
10. **O Walk-Forward usa o valor observado da hora anterior quando prevê a próxima?**
   - Sim. A simulação prevê um passo à frente: após a hora `t` ser observada, ela pode entrar no histórico para prever `t+1`. Para cada previsão, o treino contém apenas dados disponíveis antes do instante previsto, nunca observações futuras.
11. **Por que fazer comparação pareada e por que são 48 pontos?**
   - Cada modelo tem um período de aquecimento diferente. Na P4, Lag 24h é o mais restritivo e tem 48 previsões válidas; restringir todos os modelos a esses mesmos instantes evita comparar horários distintos. Por isso, use `comparacao_pareada_p4.csv` para concluir qual modelo vence.
12. **Qual foi o melhor modelo?**
   - Na comparação pareada da P4, Lag 24h foi o melhor no sucesso (MAE 80,45; MSE 10.621,58) e no erro (MAE 29,85; MSE 1.833,11). O melhor ML foi XGBoost, mas ficou atrás do Lag 24h nos dois alvos. Portanto, apresentamos o resultado como evidência de forte sazonalidade e não como vitória do ML.
13. **O ML melhorou à medida que a partição cresceu?**
   - Para sucesso, o MAE dos três modelos caiu de P1 a P4. Para erro, a tendência não é monotônica em todos os modelos: por exemplo, a Árvore foi de MAE 159,98 em P1 para 282,77 em P2 antes de cair. A leitura correta é analisar cada série/modelo, não afirmar melhora uniforme.
14. **O que a importância de features permite concluir?**
   - `eh_horario_comercial` foi dominante nos três modelos e nos dois alvos nessa amostra; `hora_cos` também teve importância alta para sucesso e `volume_total_lag1h` para erros no Random Forest. A importância descreve como as árvores dividiram os dados de treino; não demonstra causalidade nem garante o mesmo ranking em outros períodos.
15. **O resultado prova que podemos escalar a infraestrutura com essas previsões?**
   - Não. É uma prova de conceito do pipeline e da avaliação temporal com telemetria real da API sob tráfego HTTP gerado/controlado. Três dias e uma carga sintética não bastam para validar generalização, definir limites de escala ou acionar autoescalonamento em produção.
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
