# MecâniQA Automotive Tech — Motor Preditivo (OAT 4)

Este diretório centraliza todo o pipeline de **Análise de Séries Temporais, Modelos Baseline, Engenharia de Atributos (*Feature Engineering*) e Machine Learning Tradicional** da **OAT 4 integrada** (Computação em Nuvem + Modelos de Aprendizagem de Máquina).

---

## 1. Estrutura da Pasta `ml/`

```text
ml/
├── README.md                  # Documentação técnica completa e guias de execução
├── requirements.txt           # Dependências Python isoladas para ciência de dados e ML
├── .venv/                     # Ambiente virtual Python (ignorado pelo .gitignore)
├── common.py                  # Módulo compartilhado: carga de dados, partições, métricas e baselines
├── avaliar_baselines.py       # Etapa 4: avaliação progressiva dos 7 baselines + tabelas e gráficos
├── treinar_ml.py              # Etapa 5: Feature Engineering + 3 modelos ML + comparação rigorosa
├── gerar_serie_teste.py       # Script auxiliar: gera 72h sintéticas apenas para validar o código
├── outputs/                   # Resultados da telemetria Prometheus coletada da API sob carga HTTP sintética/controlada
└── testes/outputs/            # Saídas temporárias geradas apenas durante validação técnica
```

**Integração com o restante do repositório `OAT 4/`:**
- A coleta de telemetria em nuvem é feita pelo **Prometheus** (`http://localhost:9090`), raspando a API Django a cada `5s`.
- O script [../scripts/coletar_dados.py](../scripts/coletar_dados.py) extrai a série consolidada de 3 dias (72 horas) e gera o arquivo `../data/serie_temporal_3dias.csv`.
- O script [../scripts/executar_pipeline_final.sh](../scripts/executar_pipeline_final.sh) executa em sequência a coleta no Prometheus + Etapa 4 + Etapa 5 após uma janela de 72h de observação.
- Os scripts desta pasta `ml/` leem `../data/serie_temporal_3dias.csv` por padrão e salvam todos os resultados analíticos e gráficos em `ml/outputs/`.

> **Origem e natureza da carga:** `scripts/gerar_trafego.py` envia requisições HTTP reais ao endpoint da API Django em execução. A view processa cada chamada e incrementa os contadores conforme o status retornado; o Prometheus raspa `/metrics`, e o coletor consulta essas séries reais. Assim, os dados são telemetria real da API sob carga efetivamente processada. O perfil de volume e a escolha probabilística dos status 2xx/4xx/5xx são artificiais e controlados pelo projeto: não representam tráfego orgânico de clientes nem falhas espontâneas de produção.

---

## 2. Origem, Granularidade e Tratamento dos Dados

### 2.1 Por que os contadores do Prometheus geram valores decimais?
Na extração via `/api/v1/query_range` com `step=1h`, utilizam-se as consultas oficiais definidas no README principal:
- **Sucesso (`2xx`):** `sum(increase(mecaniqa_api_requests_success_total[1h]))`
- **Erro (`4xx` e `5xx`):** `sum(increase(mecaniqa_api_requests_error_total[1h]))`

Embora os contadores na API Django incrementem de 1 em 1 (inteiros), o Prometheus calcula `increase(metric[1h])` extrapolando a taxa observada entre o primeiro e o último *scrape* dentro da janela de 1 hora para cobrir exatamente 3.600 segundos, além de compensar eventuais *counter resets* se o container da API reiniciar. Por isso, o valor consolidado no CSV é `float` (ponto flutuante), mantendo fidelidade estatística ao comportamento do TSDB do Prometheus.

### 2.2 Alinhamento de Fuso Horário (`America/Bahia`)
Tanto a API Django (`settings.py`) quanto o gerador de tráfego simulam o comportamento de oficinas mecânicas em Feira de Santana – BA (**UTC-03:00**), com:
- **Horário comercial (08h–18h):** alta demanda, com picos por volta de **10h** e **15h**;
- **Madrugada (00h–06h):** baixo volume de requisições;
- **Surtos esporádicos de falha:** picos repentinos de erro (`4xx`/`5xx`) simulando degradação/indisponibilidade.

Por isso, `scripts/coletar_dados.py` converte os timestamps Unix para `America/Bahia` antes de gravar o CSV. Se fossem mantidos em UTC, os picos comerciais ficariam deslocados em +3 horas (aparecendo às 13h e 18h), prejudicando a interpretabilidade temporal na apresentação.

---

## 3. Fundamentação Matemática — Etapa 4 (7 Baselines e 4 Partições)

### 3.1 O que são Defasagens (*Lags*) e Médias Móveis Simples (*SMA*)?

Antes das fórmulas, vale entender conceitualmente os dois mecanismos usados nos 7 baselines:

- **O que é uma Defasagem (*Lag*):**
  Em séries temporais, um *lag* de $k$ passos significa usar o valor observado **$k$ horas atrás** como previsão para a hora atual ($\hat{y}_t = y_{t-k}$). Na prática, testa o grau de **autocorrelação temporal** da série — isto é, o quanto o comportamento passado recente ou do mesmo horário anterior se repete agora:
  - **`Lag 1h` (curtíssimo prazo):** assume que a próxima hora será igual à hora imediatamente anterior. Funciona bem quando o tráfego varia suavemente de hora em hora (alta inércia), mas erra quando há viradas bruscas (ex.: início do expediente às 08h) ou picos/surtos isolados.
  - **`Lag 3h` (deslocamento de quarto de turno):** projeta o que aconteceu 3 horas atrás. Já sofre defasagem considerável nos períodos de subida rápida da manhã (07h → 10h) e queda do fim da tarde (16h → 19h).
  - **`Lag 12h` (oposição de fase de meio dia):** projeta o movimento de 12 horas antes. Em sistemas com ciclo diário de 24h, 12h é exatamente meio período — compara pico comercial (ex.: 14h) com madrugada (ex.: 02h), gerando o maior erro entre todos os baselines.
  - **`Lag 24h` (sazonalidade diária):** projeta exatamente o mesmo horário do dia anterior (10h de ontem para prever 10h de hoje). Em séries com forte padrão diário de funcionamento comercial, tende a ser o baseline mais assertivo quando há histórico suficiente.

- **O que é uma Média Móvel Simples (*SMA — Simple Moving Average*):**
  Em vez de olhar apenas **um único ponto** no passado (como o *lag*), a Média Móvel Simples calcula a **média aritmética das últimas $w$ horas anteriores** ($t-1$ até $t-w$). Ela funciona como um **filtro passa-baixa** que suaviza oscilações aleatórias (ruído), porém paga um preço conforme a janela $w$ aumenta:
  - **`SMA 3h` (janela curta — alta reatividade):** reage rapidamente às mudanças de tendência da curva (subida da manhã ou queda da noite), suavizando pequenos ruídos pontuais sem perder completamente o formato do dia. Ainda assim, chega ligeiramente "atrasada" nos picos e vales.
  - **`SMA 12h` (janela intermediária — suavização forte):** mistura metade de um ciclo diário (ex.: toda a madrugada + início da manhã, ou todo o horário comercial + início da noite). Achata fortemente os picos e eleva os vales, gerando subestimação sistemática nos horários de maior movimento e superestimação na madrugada.
  - **`SMA 24h` (janela de ciclo completo — média diária):** calcula a média de um dia inteiro (24 horas). Em uma onda periódica de 24h, a média das últimas 24h produz uma linha quase constante próxima à média global do dia — ou seja, **ignora completamente o horário do dia**, acertando apenas nos momentos de transição em que o tráfego cruza a média diária.

### 3.2 Definição Formal dos 7 Preditores Baseline

Seja $y_t$ o total de requisições (de sucesso ou de erro) observado na hora $t$. Todos os modelos previstos em `common.py` respeitam estritamente a **causalidade temporal** (proibição total de vazamento de dados futuros / *data leakage*):

1. **Baselines de Defasagem (*Lags*):**
   $$\hat{y}_t^{(k)} = y_{t-k}, \quad k \in \{1, 3, 12, 24\}$$

2. **Baselines de Média Móvel Simples (*Simple Moving Average — SMA*):**
   $$\hat{y}_t^{(w)} = \frac{1}{w} \sum_{i=1}^{w} y_{t-i}, \quad w \in \{3, 12, 24\}$$
   - Implementado em Pandas como `series.shift(1).rolling(window=w, min_periods=w).mean()`.
   - **Detalhe técnico crítico (`shift(1)`):** deslocar a série em 1 hora *antes* de aplicar `.rolling(w)` garante que $y_t$ nunca faça parte da média que tenta prever $y_t$. Sem o `.shift(1)`, haveria *data leakage* direto.
   - **Detalhe técnico crítico (`min_periods=w`):** exige a janela completa de $w$ observações anteriores antes de emitir previsão. Usar `min_periods=1` faria com que uma "Média Móvel de 24h" previsse a hora 2 usando apenas 1 hora de dado, distorcendo a definição do modelo.

### 3.3 Partições Cumulativas (Avaliação Progressiva)

Os 3 dias completos ($N = 72$ horas) são divididos em **4 partições cumulativas** para avaliar a evolução e a estabilidade do erro à medida que o histórico cresce:

| Partição | Fração | Registros (em 72h) | Objetivo Analítico |
| :--- | :---: | :---: | :--- |
| **P1** | `1/4` | Primeiras `18h` | Avaliar comportamento com menos de 1 ciclo diário completo |
| **P2** | `2/4` | Primeiras `36h` | Início do segundo dia; viabiliza modelos com janela de `24h` |
| **P3** | `3/4` | Primeiras `54h` | Mais de dois ciclos diários acumulados |
| **P4** | `4/4` | Todas as `72h` | 3 dias completos para consolidação e comparação final |

### 3.4 Por que `Lag 24h` e `Média Móvel 24h` ficam `NaN` na 1ª Partição (`P1`)?
Na partição `P1`, existem apenas **18 horas** disponíveis ($t \in \{0, 1, \dots, 17\}$). Para calcular uma previsão com `Lag 24h` ou `Média Móvel 24h`, é matematicamente necessário dispor de ao menos **24 observações passadas** ($t \ge 24$).

Como $18 < 24$, o número de previsões válidas em `P1` é `n_validos = 0`, resultando intencionalmente em `NaN`.
- **Isso NÃO é um erro de código** — é a garantia de respeito à causalidade temporal dentro da partição `P1`.
- A partir da `P2 (36h)`, esses dois modelos passam a ter $36 - 24 = 12$ pontos avaliáveis; na `P3 (54h)`, $30$ pontos; e na `P4 (72h)`, $48$ pontos.
- Para transparência total, a coluna `n_validos` é registrada para cada modelo e partição no arquivo `baselines_metricas_detalhadas.csv`.

### 3.5 Métricas de Avaliação: MAE, MSE (e RMSE) e Siglas Importantes

Resumo das siglas utilizadas na OAT 4:
- **SMA (*Simple Moving Average*):** Média Móvel Simples (preditor baseline).
- **MAE (*Mean Absolute Error* — Erro Médio Absoluto):** métrica linear de erro.
- **MSE (*Mean Squared Error* — Erro Médio Quadrático):** métrica quadrática de erro.
- **RMSE (*Root Mean Squared Error* — Raiz do Erro Médio Quadrático):** $\sqrt{\text{MSE}}$ (registrado como métrica complementar para facilitar leitura na mesma unidade que o MAE).

Para os $m$ instantes válidos em cada partição:

$$\text{MAE} = \frac{1}{m} \sum_{i=1}^{m} \left| y_i - \hat{y}_i \right| \qquad \text{MSE} = \frac{1}{m} \sum_{i=1}^{m} \left( y_i - \hat{y}_i \right)^2 \qquad \text{RMSE} = \sqrt{\text{MSE}}$$

**Diferença prática entre MAE e MSE (com exemplo):**
- **MAE** trata todos os erros de forma **proporcional (linear)** e é expresso diretamente em **requisições/hora**. Se um modelo tem `MAE = 390`, significa que ele erra, em média, `390` requisições por hora.
- **MSE** eleva cada erro ao **quadrado** (`req²/h²`), penalizando desproporcionalmente desvios grandes (*outliers*, picos inesperados e surtos de falhas).
- *Exemplo ilustrativo:* se em duas horas diferentes um modelo erra `100` req/h e na terceira hora ocorre um surto em que ele erra `1.000` req/h:
  - No **MAE**, o erro de `1.000` pesa `10x` mais que o de `100` ($\text{MAE} = (100+100+1000)/3 = 400$).
  - No **MSE**, o erro de `1.000` pesa **`100x` mais** que o de `100` ($1000^2 = 1.000.000$ vs $100^2 = 10.000$, resultando em $\text{MSE} = 340.000$).
  - Por isso, na MecâniQA (onde o problema crítico são **picos de tráfego e surtos súbitos de falhas**), analisar **MAE + MSE em conjunto** revela tanto o erro típico diário (MAE) quanto a vulnerabilidade do modelo a eventos extremos (MSE).

### 3.6 Resultados observados dos baselines nesta execução

Os resultados concretos estão em `ml/outputs/baselines_metricas_detalhadas.csv`. Na execução de 02/12/2026, o arquivo tinha 72 pontos horários consecutivos, de `29/11/2026 13:33:55` a `02/12/2026 12:33:55` (America/Bahia), sem valores ausentes. O primeiro e o último timestamp distam 71h porque 72 pontos inclusivos formam 71 intervalos; cada ponto representa a variação estimada de um contador em uma janela de uma hora. As somas foram `304.780,35` sucessos e `112.382,10` erros; são decimais devido à extrapolação do `increase()` entre scrapes.

Na P4, o `Lag 24h` teve o menor MAE e MSE entre os baselines para sucesso (MAE `80,45`; MSE `10.621,58`) e erro (MAE `29,85`; MSE `1.833,11`). Na comparação pareada, sobre os mesmos 48 instantes, o melhor ML (XGBoost) teve MAE/MSE `113,39`/`21.626,69` para sucesso e `73,76`/`16.461,38` para erro. O `Lag 12h` teve os maiores erros baseline nos dois alvos, coerente com a oposição de fase em uma carga com padrão diário.

Esse resultado descreve esta amostra de 72 horas de telemetria real da API sob carga HTTP sintética/controlada; não é uma garantia de que o Lag 24h vencerá em outros períodos ou sob tráfego orgânico de clientes. Como o Lag 24h tem apenas 48 previsões válidas na P4, compare modelos diferentes pela análise pareada da seção 7.2, não somente pelas métricas calculadas sobre os pontos válidos próprios de cada modelo.

---

## 4. Tutorial de Instalação e Execução (Linux e Windows)

### 4.1 Ambiente no Linux (Debian / Ubuntu)

1. **Instalar suporte a ambiente virtual (necessário apenas uma vez no sistema):**
   ```bash
   sudo apt update && sudo apt install -y python3-venv python3-pip
   ```
   *(No Debian 13 / Python 3.13, caso solicite versão específica, use `python3.13-venv`.)*

2. **Criar e ativar a `.venv` dentro de `OAT 4/ml`:**
   ```bash
   cd "/srv/stacks/mecaniQA/mecaniQA-nuvem-sao-luiz/OAT 4/ml"
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Instalar as dependências:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Executar os scripts (no Linux):**
   - **Coletar telemetria real do Prometheus/API, gerada por requisições HTTP controladas (executar na raiz `OAT 4/`):**
     ```bash
     cd "/srv/stacks/mecaniQA/mecaniQA-nuvem-sao-luiz/OAT 4"
     python3 scripts/coletar_dados.py
     ```
   - **Rodar avaliação dos 7 baselines sobre a série coletada (`data/serie_temporal_3dias.csv`):**
     ```bash
     cd "/srv/stacks/mecaniQA/mecaniQA-nuvem-sao-luiz/OAT 4"
     ml/.venv/bin/python ml/avaliar_baselines.py
     ```
   - *(Opcional — caso `~/.config/matplotlib` não tenha permissão de escrita em ambiente restrito, defina `MPLCONFIGDIR=/tmp/mpl`:)*
     ```bash
     MPLCONFIGDIR=/tmp/mpl ml/.venv/bin/python ml/avaliar_baselines.py
     ```

---

### 4.2 Ambiente no Windows (PowerShell / CMD)

> **Pré-requisito:** Python 3.11+ instalado (marcar *"Add Python to PATH"* durante a instalação).

1. **Abrir o PowerShell na pasta `OAT 4\ml`:**
   ```powershell
   cd "C:\caminho\para\mecaniQA-nuvem-sao-luiz\OAT 4\ml"
   ```

2. **Criar e ativar a `.venv`:**
   - **No PowerShell:**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
     *(Se o PowerShell bloquear scripts de ativação, execute uma vez: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.)*
   - **No Prompt de Comando (CMD):**
     ```cmd
     python -m venv .venv
     .venv\Scripts\activate.bat
     ```

3. **Instalar as dependências:**
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Executar os scripts (no Windows, com a `.venv` ativada na raiz `OAT 4\`):**
   ```powershell
   cd ..
   python scripts\coletar_dados.py --prom-url http://10.100.2.101:9090
   python ml\avaliar_baselines.py
   ```
   *(Se estiver rodando via SSH port-forward ou Prometheus local na porta `9090`, use `--prom-url http://localhost:9090`; se estiver fora da VPN com proxy configurado, pode apontar para `--prom-url https://prometheus.plataformatech.online`.)*

---

### 4.3 Validação Técnica Antes de Completar 72 Horas Reais

Enquanto o Prometheus acumula a janela de observação, é possível validar o funcionamento do código usando o gerador sintético de teste (que **nunca** altera `data/serie_temporal_3dias.csv` nem `ml/outputs/`):

- **Linux:**
  ```bash
  cd "/srv/stacks/mecaniQA/mecaniQA-nuvem-sao-luiz/OAT 4"
  ml/.venv/bin/python ml/gerar_serie_teste.py
  ml/.venv/bin/python ml/avaliar_baselines.py --input data/serie_temporal_teste_72h.csv --output-dir ml/testes/outputs
  ```
- **Windows:**
  ```powershell
  python ml\gerar_serie_teste.py
  python ml\avaliar_baselines.py --input data\serie_temporal_teste_72h.csv --output-dir ml\testes\outputs
  ```

---

## 5. Artefatos Gerados pela Etapa 4 (`ml/outputs/`)

Ao rodar `avaliar_baselines.py` sobre a série oficial, serão gerados:

- **Tabelas CSV:**
  - `baselines_metricas_detalhadas.csv` — métricas (`mae`, `mse`, `rmse`, `n_validos`, `n_particao`) por alvo, partição e modelo.
  - `baselines_pivoteado_sucesso.csv` — matriz Modelo × Partição (MAE e MSE) para **Sucesso (`2xx`)**.
  - `baselines_pivoteado_erro.csv` — matriz Modelo × Partição (MAE e MSE) para **Erro (`4xx`/`5xx`)**.
- **Gráficos em Alta Resolução (300 DPI):**
  - `01_serie_temporal_coletada.png` — Série temporal de 72h com marcação das fronteiras P1, P2 e P3.
  - `02_baselines_mae_sucesso.png` e `03_baselines_mse_sucesso.png` — Evolução de MAE e MSE nas 4 partições (Sucesso).
  - `04_baselines_mae_erro.png` e `05_baselines_mse_erro.png` — Evolução de MAE e MSE nas 4 partições (Erro).
  - `06_baselines_comparacao_p4.png` — Comparação visual observado vs melhor baseline na 4ª partição (72h).

---

## 6. Pontos-Chave para a Arguição Técnica (Perguntas Frequentes da Banca)

1. **"Por que há `NaN` na tabela da 1ª partição?"**
   - Porque `P1` contém apenas 18 horas e não é possível calcular `Lag 24h` ou `Média Móvel 24h` sem 24 horas de histórico prévio. Preencher esses valores com média global ou olhar horas seguintes violaria a causalidade (*data leakage*).
2. **"Qual a diferença de usar `.shift(1)` antes de `.rolling(w)` na Média Móvel?"**
   - Garante que o valor real $y_t$ não entre no cálculo da própria previsão $\hat{y}_t$. Sem `.shift(1)`, o modelo usaria o alvo como entrada, gerando métricas artificialmente baixas e inválidas em produção.
3. **"Por que o `Lag 12h` tem um erro tão alto em comparação com `Lag 1h` e `Lag 24h`?"**
   - Porque a demanda das oficinas tem ciclo de 24 horas. Deslocar 12 horas coloca picos diurnos (10h–15h) contra vales da madrugada (22h–03h), maximizando o erro absoluto e quadrático.
4. **"Por que os valores de MSE são numericamente maiores que os de MAE?"**
   - As métricas têm unidades diferentes: MAE está em requisições/hora e MSE em (requisições/hora)². O MSE eleva cada desvio ao quadrado, então erros grandes, como picos ou surtos, pesam desproporcionalmente. Não se deve comparar diretamente o valor numérico de MSE com o MAE.
5. **"Por que `n_validos` difere entre `Lag 1h` e `Lag 24h` dentro de uma mesma partição?"**
   - Cada preditor possui seu próprio período de aquecimento (*warm-up*) igual ao seu maior deslocamento temporal ($k$ ou $w$). Em `P4` (72h), `Lag 1h` avalia 71 pontos e `Lag 24h` avalia 48 pontos. Esse detalhe também será levado em conta na comparação justa com os modelos de ML na Etapa 5.

---

## 7. Fundamentação Técnica — Etapa 5 (Feature Engineering e ML Tradicional)

### 7.1 Engenharia de Atributos (*Feature Engineering*)

O script [treinar_ml.py](treinar_ml.py) constrói 17 atributos sem usar valores futuros observados do alvo para prever $y_t$. As features de calendário usam o timestamp $t$, que é conhecido no instante da previsão; lags, tendências, janelas e contexto de tráfego usam somente valores até $t-1$:

| Categoria | Atributos Criados | Justificativa Técnica no Domínio MecâniQA |
| :--- | :--- | :--- |
| **Calendário e Ciclicidade** | `hora`, `hora_sin`, `hora_cos`, `periodo_dia`, `dia_semana`, `eh_fim_de_semana`, `eh_horario_comercial` | Captura a sazonalidade diária das oficinas (abertura ~08h, picos ~10h e ~15h, vale na madrugada). A transformação trigonométrica ($\sin/\cos$) preserva a continuidade circular entre 23h e 00h. |
| **Defasagens (*Lags*)** | `lag_1h`, `lag_2h`, `lag_3h` | Captura a inércia de curto prazo e a autocorrelação imediata da carga da API. |
| **Estatísticas Móveis (3h)** | `media_movel_3h`, `desvio_movel_3h`, `amplitude_movel_3h` | Calculadas sobre $y_{t-1..t-3}$ (`shift(1)` obrigatório). Medem o nível médio recente e a volatilidade/dispersão (útil para detectar instabilidade antes de surtos). |
| **Tendência / Derivada** | `tendencia_1h`, `desvio_da_media_3h` | `lag_1h - lag_2h` indica se o tráfego está subindo (manhã) ou caindo (fim da tarde); `lag_1h - media_movel_3h` mede aceleração em relação à média recente. |
| **Contexto Cruzado (t-1)** | `volume_total_lag1h`, `taxa_erro_lag1h` | Como as falhas são proporcionais à carga somada à taxa de erro recente, observar o volume total e a proporção de erros da hora anterior fornece sinal valioso sem vazamento de dados. |

### 7.2 Validação *Walk-Forward* (*Expanding Window Out-of-Sample*)

Em séries temporais, embaralhar observações via validação cruzada tradicional (`KFold` com `shuffle=True`) ou `train_test_split` aleatório **é metodologicamente inválido**, pois vaza dados do futuro para o treino.

Por isso, `treinar_ml.py` adota **Validação Walk-Forward com Janela Expansiva (1 passo à frente)**:
1. Dentro de cada partição ($P_1, P_2, P_3, P_4$), após um histórico mínimo inicial (`--min-train 6` observações válidas), para cada instante $t$:
   - O modelo é **treinado apenas com $[0 \dots t-1]$**;
   - O modelo gera a previsão **fora da amostra (*out-of-sample*)** $\hat{y}_t$;
   - Em seguida, $t$ passa a integrar o histórico para prever $t+1$.
2. Assim, as métricas MAE e MSE reportadas para ML são previsões fora da amostra segundo o protocolo *Walk-Forward*. Elas não são automaticamente comparáveis às métricas dos baselines calculadas sobre quantidades diferentes de instantes.
3. Para uma comparação direta, `comparacao_pareada_p4.csv` avalia os 10 modelos (7 baselines + 3 ML) exatamente sobre **a mesma interseção de 48 instantes válidos na P4**, eliminando a diferença de período de *warm-up* (`Lag 24h` vs `Lag 1h` vs ML).

### 7.3 Modelos Tradicionais de Regressão Aplicados e Diferenças Entre Eles

Na Etapa 5, treinamos e comparamos os **três algoritmos de regressão baseados em árvores** indicados nas instruções, todos usando exatamente os mesmos 17 atributos e o mesmo protocolo *Walk-Forward* para previsões de **Sucesso (`2xx`)** e **Erro (`4xx`/`5xx`)**:

1. **Árvore de Regressão (`DecisionTreeRegressor`):**
   - **Como funciona:** divide recursivamente os dados em regras de decisão binárias do tipo *"se `eh_horario_comercial == 1` e `lag_1h > X`, então preveja a média desse nó"*, escolhendo em cada divisão o corte que mais reduz o **MSE (variância)** dentro das folhas resultantes.
   - **Hiperparâmetros adotados:** `max_depth=4`, `min_samples_leaf=2` (limitamos a profundidade máxima a 4 níveis e exigimos pelo menos 2 amostras por folha para evitar que uma árvore única decore o conjunto curto de treino).
   - **Pontos fortes e fracos:** é altamente interpretável e rápida, porém sofre de **alta variância** (pequenas mudanças nos dados mudam bastante a árvore gerada) e produz saídas em "degraus" discretos (média constante dentro de cada folha).

2. **Random Forest (`RandomForestRegressor`):**
   - **Como funciona (*Bagging — Bootstrap Aggregating*):** treina um comitê (*ensemble*) de **`150` árvores de regressão independentes em paralelo**, onde cada árvore vê uma amostra aleatória com reposição (*bootstrap*) dos dados e considera apenas um subconjunto aleatório de atributos em cada corte. A previsão final é a **média aritmética** das 150 árvores.
   - **Hiperparâmetros adotados:** `n_estimators=150`, `max_depth=6`, `min_samples_leaf=2`.
   - **Pontos fortes e fracos:** ao combinar dezenas de árvores diversas, **reduz drasticamente a variância (overfitting)** da árvore única e suaviza a curva de previsão. Por outro lado, como todas as árvores recebem peso igual e não aprendem sequencialmente umas com as outras, tende a puxar extremos (picos muito altos) levemente em direção à média quando há poucos dados.

3. **XGBoost (`XGBRegressor` — *eXtreme Gradient Boosting*):**
   - **Como funciona (*Gradient Boosting*):** constrói **`120` árvores rasas de forma sequencial**, onde cada nova árvore não prevê $y_t$ diretamente — ela aprende a prever o **erro residual** ($y_t - \hat{y}_t$) deixado pelas árvores anteriores, somando sua correção multiplicada pela taxa de aprendizado (`learning_rate=0.08`) e aplicando regularização L2 nos pesos das folhas (`reg_lambda=1.0`).
   - **Hiperparâmetros adotados:** `n_estimators=120`, `max_depth=3`, `learning_rate=0.08`, `subsample=0.85`, `colsample_bytree=0.85`, `reg_lambda=1.0`.
   - **Pontos fortes e fracos:** pode capturar relações não lineares entre atributos e reduzir viés/variância com regularização. Em apenas 72 pontos, porém, o resultado depende bastante do padrão observado; nesta execução o XGBoost foi o melhor ML, mas o Lag 24h ainda foi melhor na comparação pareada da P4.

| Aspecto | Árvore de Regressão | Random Forest | XGBoost |
| :--- | :--- | :--- | :--- |
| **Paradigma** | Árvore única | *Ensemble* por **Bagging** | *Ensemble* por **Gradient Boosting** |
| **Construção** | 1 árvore determinística | 150 árvores **independentes** | 120 árvores **sequenciais** (corrigem resíduos) |
| **Combinação final** | Valor médio da folha | Média das previsões | Soma ponderada + regularização |
| **Foco principal** | Simplicidade e regras explícitas | Redução de **variância** | Redução de **viés + variância** |
| **Comportamento em `P1` (poucos dados)** | Mais estável por ser rasa (`max_depth=4`) | Precisa de diversidade de amostras | Sensível a regimes nunca vistos (ex.: 1ª madrugada) |
| **Resultado observado nesta execução** | P4 pareada: MAE `294,50` sucesso / `139,98` erro | P4 pareada: MAE `173,47` sucesso / `138,19` erro | Melhor ML pareado na P4: MAE `113,39` sucesso / `73,76` erro |

**Leitura correta do comparativo:** XGBoost foi o melhor dos três modelos de ML na P4 pareada, mas não superou o baseline Lag 24h (MAE `80,45` em sucesso e `29,85` em erro, nos mesmos 48 instantes). Apresente isso como um resultado da amostra e discuta o padrão diário, o tamanho curto do histórico e o fato de a carga HTTP ser gerada/controlada, embora processada pela API real.

### 7.4 Explicação Completa de Todas as Análises Executadas no Pipeline

Para ter clareza total na apresentação sobre **o que** cada análise produz e **por que** ela existe:

1. **Análise Exploratória da Série Coletada (`01_serie_temporal_coletada.png`):** inspeciona visualmente a sazonalidade diária (picos diurnos vs vales noturnos), a variação conjunta dos volumes `2xx` e `4xx`/`5xx`, possíveis surtos de erro e as fronteiras das quatro partições (`P1` a `P4`). O gráfico permite observação visual, mas não calcula um coeficiente estatístico de correlação.
2. **Avaliação Progressiva dos 7 Baselines por Partição (`02` a `06` + `baselines_pivoteado_*.csv`):** verifica como o MAE e o MSE de modelos puramente baseados em defasagens/médias evoluem à medida que o histórico passa de `18h` → `36h` → `54h` → `72h`, identificando o efeito do ciclo de 24h (`Lag 24h` vs `Lag 12h`).
3. **Evolução do MAE de modelos selecionados (`08_evolucao_mae_ml_vs_baselines.png`):** compara três baselines (`Lag 1h`, `Lag 24h`, `Média Móvel 3h`) e os três modelos ML. Para sucesso, os três modelos ML reduzem o MAE de P1 a P4; para erro, a evolução não é monotônica em todos os casos. O gráfico não inclui todos os sete baselines e não apresenta MSE.
4. **Comparação na P4 (`07_comparacao_ml_vs_baselines_p4.png` e `comparacao_pareada_p4.csv`):** o PNG `07` compara os 10 modelos com cada um usando seus próprios instantes válidos; não é pareado. O CSV compara todos sobre os mesmos 48 instantes e é a referência para uma conclusão justa entre modelos.
5. **Série observada e previsões (`09_ml_vs_baseline_serie_p4.png`):** coloca a telemetria real da API (requisições HTTP sintéticas/controladas processadas pelo serviço), o melhor baseline e o melhor ML. As previsões ausentes no início são o período de aquecimento; a visualização é descritiva, não uma prova de superioridade estatística.
6. **Importância dos atributos (`10_feature_importance.png`):** apresenta as importâncias estimadas pelos modelos de árvore ajustados na P4. `eh_horario_comercial` é a feature de maior importância nos três modelos e nos dois alvos nesta execução. Importância não é causalidade; os rankings dependem dos dados e do modelo.

### 7.5 Como Executar a Etapa 5

- **Série horária real do Prometheus/API (sob requisições HTTP geradas e controladas):**
  - Linux:
    ```bash
    cd "/srv/stacks/mecaniQA/mecaniQA-nuvem-sao-luiz/OAT 4"
    MPLCONFIGDIR=/tmp/mpl ml/.venv/bin/python ml/treinar_ml.py
    ```
  - Windows (com `.venv` ativada na raiz `OAT 4\`):
    ```powershell
    python ml\treinar_ml.py
    ```
- **Validação técnica (série sintética de teste):**
  ```bash
  MPLCONFIGDIR=/tmp/mpl ml/.venv/bin/python ml/treinar_ml.py --input data/serie_temporal_teste_72h.csv --output-dir ml/testes/outputs
  ```

### 7.6 Artefatos Gerados pela Etapa 5
- `comparacao_completa_baselines_e_ml.csv` — MAE, MSE e RMSE dos 10 modelos nas 4 partições (sucesso e erro).
- `comparacao_pareada_p4.csv` — comparação estritamente pareada nos mesmos instantes válidos da P4.
- `feature_importance_ml.csv` — importância dos atributos nos modelos baseados em árvore na P4.
- `07_comparacao_ml_vs_baselines_p4.png` — ranking horizontal de MAE e MSE (Baselines vs ML) na P4.
- `08_evolucao_mae_ml_vs_baselines.png` — evolução do MAE nas 4 partições (ML vs principais Baselines).
- `09_ml_vs_baseline_serie_p4.png` — comparação visual da telemetria real observada na API (sob carga HTTP sintética/controlada) vs melhor baseline vs melhor ML na P4.
- `10_feature_importance.png` — Top 10 atributos mais relevantes para Sucesso e Erro.

---

## 8. Execução Unificada Após Completar as 72 Horas (Dia 02/12/2026)

Depois de pelo menos **72 horas de observação contínua** com o Prometheus e o gerador ativos, execute no Linux:

```bash
cd "/srv/stacks/mecaniQA/mecaniQA-nuvem-sao-luiz/OAT 4"
./scripts/executar_pipeline_final.sh
```

Esse script executa automaticamente:
1. `scripts/coletar_dados.py` → gera `data/serie_temporal_3dias.csv` com os 72 pontos horários mais recentes do Prometheus;
2. `ml/avaliar_baselines.py` → gera tabelas e gráficos `01` a `06` em `ml/outputs/`;
3. `ml/treinar_ml.py` → gera tabelas comparativas e gráficos `07` a `10` em `ml/outputs/`.

*(No Windows com `.venv` ativada na raiz `OAT 4\`, rode em sequência: `python scripts\coletar_dados.py --prom-url https://prometheus.plataformatech.online`, `python ml\avaliar_baselines.py` e `python ml\treinar_ml.py`.)*

---

## 9. Matriz de Rastreabilidade Completa — Instruções da OAT 4 e Barema (10,0 pts)

Referência oficial: [Instruções da OAT 4 - Observabilidade em Nuvem e Predição de Requisições.md](../docs/Instru%C3%A7%C3%B5es%20da%20OAT%204%20-%20Observabilidade%20em%20Nuvem%20e%20Predi%C3%A7%C3%A3o%20de%20Requisi%C3%A7%C3%B5es.md).

| Critério do Barema | Pts | Requisito Exigido nas Instruções | Onde Foi Implementado e Como Comprovar na Apresentação |
| :--- | :---: | :--- | :--- |
| **1. Ambiente Prometheus-Grafana** | `1,0` | Subir API Django + Prometheus + Grafana, garantindo scraping contínuo das métricas. | [../docker-compose.yml](../docker-compose.yml) (API publicada em `8001:8000`, Prometheus `9090`, Grafana `3000`), [../prometheus/prometheus.yml](../prometheus/prometheus.yml) (`scrape_interval: 5s`) e tráfego via `gerar_trafego.py`. **Print obrigatório:** página Targets do Prometheus mostrando o alvo da API `UP`. |
| **2. Dashboards no Grafana** | `1,0` | Dashboard 1 (Requisições com Sucesso `2xx`) e Dashboard 2 (Requisições com Erro `4xx` e `5xx`). | [../grafana/dashboards/dashboard_requisicoes_sucesso.json](../grafana/dashboards/dashboard_requisicoes_sucesso.json) e [../grafana/dashboards/dashboard_requisicoes_erro.json](../grafana/dashboards/dashboard_requisicoes_erro.json). **Prints obrigatórios:** tela cheia dos 2 dashboards mostrando séries temporais, taxas e quebras por status/classe. |
| **3. Coleta de Dados (3 dias)** | `1,0` | Coleta contínua de 3 dias (72h) consolidada em timestamp, sucesso e erro. | [../scripts/coletar_dados.py](../scripts/coletar_dados.py) → `../data/serie_temporal_3dias.csv` + gráfico `ml/outputs/01_serie_temporal_coletada.png` (com amostra da tabela e resumo de 72 pontos horários sem lacunas). |
| **4. Preditores de Baseline (1 a 7)** | `1,5` | 7 baselines (Lags 1h, 3h, 12h, 24h e Médias Móveis 3h, 12h, 24h) para sucesso e erro. | `build_baseline_predictions()` em [common.py](common.py) e [avaliar_baselines.py](avaliar_baselines.py). Explicar causalidade (`.shift(1)` antes de `.rolling()`) e `min_periods=w`. |
| **5. Avaliação por Partições (MAE e MSE)** | `1,5` | Divisão em 4 partições (`1/4`=18h, `2/4`=36h, `3/4`=54h, `4/4`=72h) com MAE e MSE por modelo/partição. | `get_cumulative_partitions()` em [common.py](common.py) → `baselines_pivoteado_sucesso.csv`, `baselines_pivoteado_erro.csv` e gráficos `02` a `06` em `ml/outputs/`. |
| **6. Feature Engineering** | `1,0` | Atributos temporais relevantes (hora, período, dia da semana, lags, médias/desvios móveis, tendências). | `build_features()` em [treinar_ml.py](treinar_ml.py) (17 atributos sem uso de valores futuros do alvo; atributos de calendário usam o timestamp previsto) + gráfico `10_feature_importance.png`. |
| **7. Modelo Tradicional de ML e Comparação** | `1,0` | Aplicar Regression Tree, Random Forest ou XGBoost para sucesso e erro e comparar aos 7 baselines. | [treinar_ml.py](treinar_ml.py) aplica **todos os 3 modelos** com validação *Walk-Forward out-of-sample* → `comparacao_completa_baselines_e_ml.csv`, `comparacao_pareada_p4.csv` e gráficos `07`, `08`, `09`. |
| **8. Apresentação, Domínio e Participação** | `1,0` | Clareza, respostas à arguição e participação efetiva de todos os membros da equipe. | Roteiro com divisão entre os membros (Seção 11) + Banco de Arguição (Seção 12). |
| **9. Material — Fontes, títulos, nº de páginas** | `0,25` | Seguir rigorosamente o modelo de slides da disciplina. | Modelo [../docs/apresentacao/mecaniQA_oat4_sao_luiz.pptx](../docs/apresentacao/mecaniQA_oat4_sao_luiz.pptx): fonte **Poppins**, títulos `32pt`/`36pt`, corpo `12pt`–`16pt`, numeração visível em todos os slides. |
| **10. Material — Resolução e tamanho de imagens** | `0,25` | Imagens nítidas, legíveis, sem corte nem distorção. | Gráficos gerados em **300 DPI** (`ml/outputs/*.png`) e capturas em tela cheia do Grafana/Prometheus em monitor HD/Full HD. |
| **11. Material — Agenda** | `0,25` | Slide de Agenda estruturado logo após a capa. | Slide 2 do modelo PPTX (objetivo na faixa lateral esquerda + tópicos numerados à direita). |
| **12. Material — Contextualização MecâniQA Fase 4** | `0,25` | Contexto do produto MecâniQA e objetivo do MVP na Fase 4 (OAT 4). | Slide 3 dedicado a picos inesperados, surtos de falhas em oficinas de Feira de Santana e previsão proativa de carga/erros. |

---

## 10. Resumo Técnico de Observabilidade em Nuvem (Para Computação em Nuvem)

Para defender com segurança a parte de infraestrutura e nuvem:

1. **Arquitetura de Contêineres (VM 201 — `10.100.2.101`):**
   - `mecaniqa-api`: Gunicorn + Django, expondo `/api/manutencoes/`, `/metrics` e `/health/` na porta interna `8000` e publicada no host como `8001` (`8001:8000`).
   - `mecaniqa-prometheus`: realiza *pull/scrape* HTTP em `http://api:8000/metrics` a cada `5s` (`scrape_interval: 5s`), retenção configurada para `15d`, persistindo os blocos TSDB no volume Docker declarado como `prometheus_data`.
   - `mecaniqa-grafana`: conectado automaticamente ao datasource `Prometheus` (`http://prometheus:9090`), persistindo os dados no volume Docker declarado como `grafana_data`. Os JSONs dos dashboards precisam ser importados manualmente; somente o datasource é provisionado.
2. **Persistência e Continuidade:**
   - Os volumes declarados no Compose sobrevivem a `docker compose down`, `restart` e reconstruções (`up -d --build`); `docker compose down -v` também os remove. O nome físico pode receber o prefixo do projeto Compose.
   - O gerador de tráfego usa a URL host `http://localhost:8001`. Para manter a observação por 72 horas, deve permanecer ativo junto com a API e o Prometheus. `run.sh` mantém o gerador no primeiro plano; execução com `nohup` ou `crontab` é uma opção operacional externa, não configurada pelo Compose.
3. **Acesso Externo Seguro via Proxy Reverso (VM 102 — `10.100.1.101`):**
   - Nginx UI com wildcard `*.plataformatech.online` + SSL encaminhando para `10.100.2.101`:
     - **Grafana:** `https://grafana.plataformatech.online` → `10.100.2.101:3000` (com suporte a `Upgrade`/`Connection "upgrade"` para WebSockets do Grafana Live)
     - **Prometheus:** `https://prometheus.plataformatech.online` → `10.100.2.101:9090`
     - **API MecâniQA:** `https://api-mecaniqa.plataformatech.online` → `10.100.2.101:8001`
   - Preserva os cabeçalhos `Host`, `X-Real-IP`, `X-Forwarded-For` e `X-Forwarded-Proto`.
4. **Consultas PromQL dos Dashboards:**
   - **Por hora (séries usadas nos modelos):** `sum(increase(mecaniqa_api_requests_success_total[1h]))` e `sum(increase(mecaniqa_api_requests_error_total[1h]))` — `increase()` calcula o delta acumulado do contador na janela de `1h` tratando automaticamente reinícios de contador.
   - **Em tempo real (taxa por minuto):** `sum(rate(mecaniqa_api_requests_success_total[5m])) * 60` e `sum(rate(mecaniqa_api_requests_error_total[5m])) * 60` — `rate()` calcula a taxa média por segundo nos últimos 5 minutos; multiplicar por 60 converte para `req/min`.
   - **Detalhamento operacional:** quebra por `status_code` (`200/201/202`, `400/404/422/429/500/502/503`) e por `error_class` (`4xx` erros de cliente vs `5xx` erros internos de servidor).

---

## 11. Roteiro da Apresentação Seguindo o Modelo `mecaniQA_oat4_sao_luiz.pptx`

O template [../docs/apresentacao/mecaniQA_oat4_sao_luiz.pptx](../docs/apresentacao/mecaniQA_oat4_sao_luiz.pptx) usa fonte **Poppins** (`36pt`/`32pt` para títulos, `12pt`–`16pt` para texto), rodapé com título da apresentação e numeração de página. Os textos completos prontos para copiar e colar em cada slide estão em **[../docs/apresentacao/apresentacao_oat4.md](../docs/apresentacao/apresentacao_oat4.md)** (15 slides alinhados ao modelo oficial e divididos entre os integrantes):

| Slide | Layout do Modelo | Título Sugerido | Conteúdo & Evidência Visual | Fala Sugerida |
| :---: | :--- | :--- | :--- | :--- |
| **1** | Slide 1 (Capa) | MecâniQA — OAT 4: Observabilidade em Nuvem e Predição de Carga | UNEX, Sistemas de Informação, nomes completos de todos os integrantes, Feira de Santana, 2026 | Integrante 1 |
| **2** | Slide 2 (Agenda) | Agenda | Objetivo da apresentação à esquerda + 6 tópicos numerados à direita (Contexto, Arquitetura/Dashboards, Coleta 72h, 7 Baselines & Partições, Feature Eng. & ML, Conclusões) | Integrante 1 |
| **3** | Slide 4/5 (Tópicos) | Contextualização do Problema (Fase 4) | Oficinas parceiras em operação contínua na nuvem; problema de picos inesperados, surtos de falhas e ociosidade; objetivo do MVP preditivo integrado (Nuvem + ML) | Integrante 1 |
| **4** | Slide 4/5 (Tópicos) | Arquitetura de Observabilidade em Nuvem | Fluxo API Django (`/metrics`) → Prometheus (`scrape 5s`) → Grafana + Proxy Nginx (`*.plataformatech.online`) + persistência em volumes Docker | Integrante 2 |
| **5** | Slide 6 (Imagem) | Evidência: Ambiente Ativo e Scraping | Print em alta resolução do Prometheus Targets (`mecaniqa-django-api UP`) + resumo do `docker compose ps` | Integrante 2 |
| **6** | Slide 6 (Imagem) | Dashboard 1 — Requisições com Sucesso (`2xx`) | Print nítido em tela cheia do Dashboard 1 no Grafana + destaque das expressões PromQL (`increase[1h]`, `rate[5m]*60`) | Integrante 2 |
| **7** | Slide 6 (Imagem) | Dashboard 2 — Requisições com Erro (`4xx` e `5xx`) | Print nítido em tela cheia do Dashboard 2 no Grafana destacando separação `4xx` vs `5xx` e status codes | Integrante 3 |
| **8** | Slide 6 (Imagem) | Coleta de Dados Contínua (3 Dias / 72h) | Explicação do `coletar_dados.py` (`/api/v1/query_range`, fuso `America/Bahia`) + gráfico `01_serie_temporal_coletada.png` com fronteiras P1–P4 | Integrante 3 |
| **9** | Slide 4/5 + Tabela | Motor Preditivo Baseline (7 Modelos) | Definição dos 7 modelos (Lags 1h, 3h, 12h, 24h; SMA 3h, 12h, 24h), `.shift(1)` anti-leakage e definição das 4 partições (18h, 36h, 54h, 72h) | Integrante 4 |
| **10** | Slide 6 (Gráficos) | Avaliação Progressiva dos Baselines (MAE e MSE) | Tabelas resumidas de MAE/MSE + gráficos `02_baselines_mae_sucesso.png` e `04_baselines_mae_erro.png` (explicar `NaN` em P1 e por que `Lag 24h` vence `Lag 12h`) | Integrante 4 |
| **11** | Slide 4/5 (Tópicos) | Feature Engineering para Séries Temporais | Os 17 atributos (calendário cíclico `sin/cos`, lags, janelas móveis 3h, tendências, contexto cruzado), sem usar valores futuros do alvo, + gráfico `10_feature_importance.png` | Integrante 5 |
| **12** | Slide 6 (Gráficos) | Machine Learning Tradicional vs Baselines | Árvore de Regressão, Random Forest e XGBoost avaliados via *Walk-Forward* + gráficos `07_comparacao_ml_vs_baselines_p4.png` e `08_evolucao_mae_ml_vs_baselines.png` | Integrante 5 |
| **13** | Slide 6 (Imagem) | Previsões: Série Observada vs Baseline vs ML | `09_ml_vs_baseline_serie_p4.png`; explicar que a telemetria é real da API e que a carga HTTP foi gerada/controlada; período de aquecimento | Integrante 5 |
| **14** | Slide 7 (Considerações) | Considerações Finais e Impacto para a MecâniQA | Resultado real da comparação pareada, limitações do conjunto curto/simulado e próximos passos; não alegar que ML venceu Lag 24h | Todos / Líder |
| **15** | Slide 8 (Referências) | Referências | Documentação oficial Django, Prometheus, Grafana, Scikit-Learn, XGBoost e repositório base da disciplina | — |

> **Dica do Barema (itens 9 e 10):** Ao inserir os PNGs de `ml/outputs/` e os prints do Grafana no PowerPoint, **nunca estique uma imagem apenas por uma borda** (use sempre os cantos mantendo proporção) e garanta que rótulos e números dos eixos fiquem legíveis à distância.

---

## 12. Guia Definitivo de Arguição — Perguntas que o Professor Pode Fazer

### Bloco A — Computação em Nuvem & Observabilidade
1. **"Por que o Dockerfile da API Django usa `--workers 1` no Gunicorn?"**
   - Porque a biblioteca `prometheus_client` mantém os contadores em memória por processo. Com múltiplos workers sem multiprocess mode configurado, cada scrape em `/metrics` atingiria um worker diferente e os valores oscilariam ou subcontariam requisições.
2. **"Qual a diferença entre `Counter`, `rate()` e `increase()` no Prometheus?"**
   - `Counter` é uma métrica cumulativa monotônica (só sobe, ou zera no restart). `rate(m[5m])` retorna a taxa média por segundo na janela (útil para gráficos em tempo real `req/min` multiplicando por 60). `increase(m[1h])` estima o incremento total absoluto na janela de 1 hora (ideal para obter o volume horário de requisições na série temporal).
3. **"O que acontece com os dados se o container da API reiniciar durante os 3 dias?"**
   - O histórico raspado pelo Prometheus permanece no volume declarado como `prometheus_data`. Quando a API reinicia, seu contador em memória volta a zero; `increase()` e `rate()` tratam reset de contador ao calcular a variação nas janelas que contêm esse reinício.
4. **"Por que não usaram `docker compose down -v` e onde ficam os dados?"**
   - Porque a flag `-v` remove os volumes declarados no Compose (`prometheus_data` e `grafana_data`, com prefixo físico determinado pelo projeto). Sem `-v`, os dados permanecem nos volumes gerenciados pelo Docker.
5. **"Por que habilitar WebSockets e `X-Forwarded-*` no proxy reverso do Nginx para o Grafana?"**
   - O Grafana Live utiliza WebSockets (`/api/live/ws`), que exigem HTTP/1.1 com cabeçalhos `Upgrade` e `Connection "upgrade"`. Já `Host` e `X-Forwarded-Proto` informam domínio e HTTPS originais após terminação SSL no Nginx, evitando falhas de validação de origem e redirecionamentos quebrados.

### Bloco B — Séries Temporais, Baselines & Partições
6. **"Por que `Lag 24h` e `Média Móvel 24h` aparecem como `NaN` na 1ª Partição (18h)?"**
   - Porque a 1ª partição tem apenas 18 horas de dados ($t = 0 \dots 17$). Calcular um deslocamento ou média de 24 horas exige pelo menos 24 pontos passados ($t \ge 24$). Preencher na marra ou usar horas futuras violaria a causalidade.
7. **"Por que `Lag 12h` tem o pior erro entre todos os modelos?"**
   - Porque o tráfego das oficinas tem período de 24h (pico de dia, vale de madrugada). Um lag de 12h coloca o sistema em oposição de fase de $180^\circ$, tentando prever o pico das 14h com o movimento das 02h da madrugada.
8. **"Como vocês garantiram que a Média Móvel Simples não tem vazamento de dados?"**
   - Aplicando `.shift(1)` antes do `.rolling(window=w, min_periods=w).mean()`. Assim, a previsão para a hora $t$ usa exclusivamente $[t-w \dots t-1]$, jamais incluindo $y_t$.
9. **"Por que avaliar MAE e MSE juntos? Qual a diferença prática para a MecâniQA?"**
   - O MAE mostra o erro médio linear na mesma unidade (requisições/hora), fácil de traduzir em capacidade de atendimento. O MSE eleva erros ao quadrado, penalizando muito mais os grandes desvios (picos inesperados de tráfego e surtos de falhas `4xx`/`5xx`). Na série de erros, um único surto não previsto faz o MSE disparar proporcionalmente muito mais que o MAE.
10. **"A avaliação entre `Lag 1h`, `Lag 24h` e ML é justa se eles têm quantidades diferentes de pontos válidos (`n_validos`)?"**
    - Excelente observação: cada modelo tem um *warm-up* diferente na partição completa (`Lag 1h` avalia 71 pontos, `Lag 24h` avalia 48, e o ML com `min_train=6` avalia ~63). Por isso, além da métrica de cada partição, implementamos em `treinar_ml.py` a **comparação pareada estrita na P4** (`comparacao_pareada_p4.csv`), avaliando todos os 10 modelos exatamente sobre os mesmos 48 instantes finais.

### Bloco C — Feature Engineering & Machine Learning Tradicional
11. **"Por que codificar a hora com `hora_sin` e `hora_cos` se já existe a coluna `hora` (0–23)?"**
    - Na representação numérica linear (`0..23`), `23h` e `00h` parecem estar à distância máxima (23 unidades), embora na realidade sejam horas adjacentes separadas por apenas 1 hora. A projeção circular $(\sin(2\pi h/24), \cos(2\pi h/24))$ preserva a proximidade cíclica da meia-noite e facilita cortes suaves de ciclo diário.
12. **"Por que vocês usaram validação *Walk-Forward* em vez de `train_test_split` ou `KFold`?"**
    - Porque séries temporais têm dependência sequencial. `KFold` ou split aleatório treinam o modelo com horas futuras para prever horas passadas (*look-ahead bias / data leakage*), gerando métricas otimistas irreais. No *Walk-Forward* (janela expansiva), cada ponto $\hat{y}_t$ é previsto estritamente *out-of-sample* usando apenas o histórico $[0 \dots t-1]$ disponível até aquele momento.
13. **"Os modelos de ML melhoram sempre da P1 até a P4?"**
    - Não necessariamente. Para sucesso, o MAE dos três modelos caiu de P1 a P4. Para erro, a Árvore e a Random Forest tiveram MAE maior em P2 do que em P1, antes de cair. As partições são cumulativas, mas adicionam períodos com regimes diferentes; avalie as métricas de cada alvo e modelo sem presumir uma queda monotônica.
14. **"Por que um baseline simples como `Lag 24h` foi melhor que o ML nesta execução?"**
    - A série tem apenas 72 horas e o gerador introduz um padrão diário forte. O Lag 24h reaproveita o valor da mesma hora do dia anterior; nesse conjunto, ele teve menor erro do que os modelos ML. Na comparação pareada da P4 (48 mesmos instantes), para sucesso o Lag 24h teve MAE `80,45` e MSE `10.621,58`, contra `113,39` e `21.626,69` do melhor ML (XGBoost). Para erro, foram `29,85` e `1.833,11`, contra `73,76` e `16.461,38` do XGBoost. Isso não prova que o Lag 24h sempre vencerá; mais dados e cargas realistas são necessários para avaliar generalização.
15. **"Qual atributo foi mais importante para prever Sucesso vs Erro?"**
    - Nesta execução, `eh_horario_comercial` teve a maior importância nos três modelos de árvore para os dois alvos. No Random Forest, `hora_cos` também foi relevante para sucesso (importância `0,3674`) e `volume_total_lag1h` para erro (`0,3730`). Importância não comprova causalidade; indica como o modelo aproveitou os atributos nesta amostra.

---

## 13. Comparativos Consolidados entre Técnicas, Modelos e Métodos de Validação

### 13.1 Comparativo entre Famílias de Predição (Baselines vs Machine Learning)

| Família / Técnica | Como Constrói a Previsão | O que Captura Bem | Limitações Principais | Desempenho Esperado na MecâniQA |
| :--- | :--- | :--- | :--- | :--- |
| **Lags Curtos (`1h`, `3h`)** | Repete um valor recente ($y_{t-1}$ ou $y_{t-3}$) | Inércia imediata entre horas vizinhas | Chega atrasado nas viradas de turno (08h e 18h); sofre em surtos | `Lag 1h` é bom no curto prazo; `Lag 3h` perde bastante precisão |
| **Lag de Oposição (`12h`)** | Repete o valor de meio dia atrás ($y_{t-12}$) | Ciclos de 12 horas (inexistente aqui) | Inverte dia e madrugada ($180^\circ$ fora de fase) | Pior MAE e MSE de todos os modelos |
| **Lag Sazonal (`24h`)** | Repete exatamente a mesma hora de ontem ($y_{t-24}$) | Periodicidade diária exata de 24h | Não existe em `P1` (<24h); copia surtos pontuais de ontem para hoje; ignora tendência recente | Melhor baseline na `P4`, mas rígido frente a mudanças de tendência |
| **Médias Móveis (`3h`, `12h`, `24h`)** | Média simples das últimas $w$ horas anteriores | Nível médio recente e remoção de ruído (`3h`) | Janelas longas (`12h`/`24h`) achatam picos e vales, prevendo próximo à média global | `SMA 3h` razoável; `SMA 12h/24h` erram fortemente nos horários extremos |
| **ML Tradicional + Feature Eng.** | Combina 17 atributos (hora cíclica, lags, janelas, tendência, carga `t-1`) via árvores/ensembles | Relações não lineares entre horário, tendência e volume | Precisa de histórico mínimo; os erros podem oscilar conforme o regime temporal | XGBoost foi o melhor ML, mas Lag 24h foi melhor na comparação pareada P4 desta execução |

### 13.2 Comparativo entre Técnicas de Validação em Séries Temporais

| Técnica | Como Divide os Dados | Válida para Séries Temporais? | Motivo Técnico |
| :--- | :--- | :---: | :--- |
| **`train_test_split` aleatório** | Embaralha linhas e separa treino/teste | **Não** | Treina com horas futuras para prever horas passadas (*data leakage* / viés otimista irreal) |
| **`K-Fold` tradicional (`shuffle=True`)** | Divide em $K$ blocos aleatórios | **Não** | Quebra a ordem cronológica e a dependência temporal entre $t-1$ e $t$ |
| **Holdout Temporal Fixo** | Treina nos primeiros $X\%$ e testa nos últimos $(100-X)\%$ | Parcialmente | Válida, porém avalia menos pontos e desperdiça evolução contínua; em 72h deixaria poucas amostras de treino |
| **Walk-Forward (*Expanding Window*)** | Para cada $t$, treina em $[0 \dots t-1]$ e prevê $\hat{y}_t$ *out-of-sample* | **Sim (Adotada)** | Respeita 100% a causalidade, simula operação real hora a hora e permite comparar todas as partições (`P1`–`P4`) |

---

## 14. Glossário Técnico Completo (Nuvem + Séries Temporais + ML)

### A. Observabilidade e Computação em Nuvem
- **API Instrumentada:** aplicação web (neste projeto, Django) que expõe um endpoint dedicado (`/metrics`) contabilizando eventos internos em tempo real para ferramentas de monitoramento.
- **Counter (Contador Prometheus):** tipo de métrica cumulativa que apenas aumenta ao longo do tempo (ou volta a zero caso o processo reinicie), ideal para contar requisições.
- **Counter Reset:** reinício de um contador em memória quando o container da API reinicia; funções PromQL como `rate()` e `increase()` detectam e compensam automaticamente essas quedas.
- **Gunicorn Worker:** processo independente do servidor WSGI que atende requisições Django; fixado em `--workers 1` para evitar contadores fragmentados entre processos.
- **`increase(metric[1h])`:** função PromQL que calcula o crescimento total estimado de um contador ao longo de 1 hora, extrapolando as amostras para cobrir a janela exata.
- **PromQL (*Prometheus Query Language*):** linguagem de consulta usada pelo Prometheus e pelo Grafana para agregar, derivar e filtrar séries temporais de métricas.
- **Proxy Reverso:** servidor intermediário (Nginx UI na VM 102) que recebe conexões HTTPS externas (`*.plataformatech.online`) e as encaminha aos serviços internos da VM 201.
- **`rate(metric[5m])`:** função PromQL que calcula a taxa média por segundo de crescimento de um contador nos últimos 5 minutos (`* 60` converte para requisições por minuto).
- **Scraping (*Raspagem*):** mecanismo *pull* pelo qual o Prometheus consulta periodicamente (a cada `5s`) o endpoint `/metrics` da API para coletar e gravar novas amostras.
- **Status HTTP `2xx` / `4xx` / `5xx`:** classes de resposta HTTP representando sucesso (`200`, `201`, `202`), erro de cliente (`400`, `404`, `422`, `429`) e erro interno do servidor (`500`, `502`, `503`).
- **TSDB (*Time Series Database*):** banco de dados otimizado para armazenar e consultar pares `(timestamp, valor)` ao longo do tempo (usado internamente pelo Prometheus).
- **Volume Nomeado Docker:** área de armazenamento persistente gerenciada pelo Docker (`prometheus_data` e `grafana_data` no Compose) que preserva dados mesmo ao recriar containers; `docker compose down -v` também remove os volumes.
- **WebSocket:** protocolo bidirecional persistente sobre HTTP/1.1 (`Upgrade` / `Connection "upgrade"`), utilizado pelo Grafana Live para atualização em tempo real no navegador.

### B. Séries Temporais, Estatística e Machine Learning
- **Autocorrelação:** correlação de uma série temporal com versões defasadas de si mesma (ex.: correlação entre $y_t$ e $y_{t-1}$ ou $y_{t-24}$).
- **Bagging (*Bootstrap Aggregating*):** técnica de *ensemble* (usada no **Random Forest**) que treina múltiplas árvores independentes em reamostragens aleatórias dos dados e calcula a média, reduzindo **variância**.
- **Baseline:** modelo simples e interpretável de referência (como Lags e Médias Móveis) usado para contextualizar e comparar métodos mais complexos; não há garantia de que ML o supere.
- **Codificação Cíclica (`sin`/`cos`):** transformação trigonométrica de variáveis periódicas (como `hora` 0–23) para garantir continuidade matemática entre o fim e o início do ciclo (23h vizinha de 00h).
- **Comparação Pareada:** avaliação de múltiplos modelos exatamente sobre o **mesmo subconjunto de instantes** (`n_pareado = 48` na `P4`), eliminando vieses causados por diferenças no período de *warm-up*.
- **Data Leakage (Vazamento de Dados):** erro metodológico em que informações do alvo $y_t$ ou de instantes futuros ($t+1, t+2\dots$) entram direta ou indiretamente no treino/predição de $y_t$.
- **Defasagem (*Lag*):** valor passado da série em um deslocamento fixo $k$ horas atrás ($y_{t-k}$).
- **Feature Engineering:** processo de criação de atributos informativos (calendário, lags, estatísticas móveis, tendências e contexto) a partir dos dados brutos para alimentar modelos de ML.
- **Feature Importance:** medida interna de uso/importância dos atributos nos modelos de árvore. É específica do modelo e da amostra; não prova causalidade nem efeito operacional.
- **Gradient Boosting:** técnica de *ensemble* sequencial (usada no **XGBoost**) em que cada nova árvore aprende a corrigir os erros residuais das árvores anteriores, reduzindo **viés e variância**.
- **MAE (*Mean Absolute Error*):** média dos valores absolutos dos erros ($|y_i - \hat{y}_i|$), expressa na mesma unidade do problema (`req/h`).
- **Hiperparâmetro:** configuração escolhida antes do ajuste do modelo, como profundidade máxima ou número de árvores; controla complexidade e treinamento, não é um peso aprendido diretamente para cada amostra.
- **XGBoost (*eXtreme Gradient Boosting*):** implementação otimizada de *gradient boosting* que adiciona árvores sequencialmente para corrigir resíduos anteriores, com amostragem e regularização configuráveis.
- **Média Móvel Simples (*SMA*):** média aritmética das últimas $w$ observações anteriores ($t-1 \dots t-w$), atuando como suavizador de ruído.
- **MSE (*Mean Squared Error*):** média dos erros ao quadrado ($(y_i - \hat{y}_i)^2$); amplifica erros grandes e penaliza fortemente picos/surtos não previstos.
- **Out-of-Sample:** previsão realizada sobre um dado que **não participou** do treinamento do modelo.
- **Overfitting vs Underfitting:** *overfitting* ocorre quando o modelo decora ruídos do treino e generaliza mal; *underfitting* ocorre quando o modelo é simples demais e não capta o padrão real (ex.: `SMA 24h`).
- **Partição Cumulativa (`P1`–`P4`):** subdivisões crescentes da série (`1/4`=18h, `2/4`=36h, `3/4`=54h, `4/4`=72h) para medir estabilidade e evolução do erro com mais histórico.
- **RMSE (*Root Mean Squared Error*):** raiz quadrada do MSE ($\sqrt{\text{MSE}}$), trazendo a penalização quadrática de volta à unidade original (`req/h`).
- **Sazonalidade:** padrão cíclico previsível que se repete em intervalos regulares (aqui, ciclo diário de 24 horas entre horário comercial e madrugada).
- **Série Temporal:** sequência de observações indexadas cronologicamente em intervalos regulares (neste projeto, granularidade horária `1h`).
- **Trade-off Viés–Variância:** equilíbrio entre erro por simplificação excessiva (*viés*) e erro por sensibilidade excessiva a flutuações da amostra (*variância*).
- **Walk-Forward (*Expanding Window*):** protocolo causal de avaliação em que a janela de treino cresce passo a passo ($[0 \dots t-1]$) para prever o próximo instante $t$ fora da amostra.
- **Warm-up (Período de Aquecimento):** quantidade inicial de observações necessárias até que todas as janelas/lags de um modelo tenham dados suficientes para emitir a primeira previsão válida.
