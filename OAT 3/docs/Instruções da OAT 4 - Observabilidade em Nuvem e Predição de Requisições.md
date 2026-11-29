

**Contexto Inicial do Produto**

Parabéns, times de Engenharia e Ciência de Dados\! Vocês chegaram à última etapa do Programa de Trainee da **MecâniQA Automotive Tech**. Ao longo das Sprints anteriores (OAT 1, 2 e 3), vocês construíram, otimizaram e validaram o núcleo analítico que ajuda nossos clientes — donos de oficinas e auto centers em Feira de Santana e região — a prever demandas de manutenção preventiva.

Agora, o nosso produto deu o passo mais importante: **entrou em operação na nuvem**. Os sistemas das oficinas parceiras passaram a se comunicar continuamente com a nossa **API Django**, disparando requisições ao longo de todo o dia. Entretanto, o crescimento acelerado da base de clientes trouxe um novo desafio crítico para a diretoria da MecâniQA: **picos inesperados de tráfego e surtos de falhas nos endpoints** estão causando lentidão, indisponibilidade em horários de pico e desperdício de recursos computacionais em horários ociosos.

Para resolver esse problema de forma proativa, o nosso Diretor de Engenharia (o professor) determinou a criação de uma frente integrada entre as equipes de **Computação em Nuvem** e **Modelos de Aprendizagem de Máquina**. Nesta etapa final, você e sua equipe atuarão simultaneamente como **Engenheiros de Observabilidade em Nuvem** e **Cientistas de Dados da MecâniQA**.

A missão de vocês é colocar de pé o ambiente de monitoramento da nossa API utilizando **Prometheus e Grafana**, acompanhar em tempo real o volume de requisições bem-sucedidas e com erro, coletar uma janela contínua de **3 dias** de telemetria real e construir um **motor preditivo de carga e falhas** — partindo de modelos baseline rigorosamente avaliados até modelos tradicionais de Machine Learning com *Feature Engineering*.

**Atenção ao escopo fornecido:** O código-fonte da API Django, seus endpoints e toda a interligação com os contadores do Prometheus serão fornecidos prontos para as equipes. Vocês não precisam desenvolver a API nem instrumentar os contadores; o foco total da equipe deve estar na configuração do ambiente Prometheus-Grafana, na construção dos dashboards, na coleta dos dados e no desenvolvimento, avaliação e apresentação dos modelos preditivos.

**Objetivos dessa Sprint:**

**•** Configurar um ambiente de observabilidade funcional com **Prometheus** e **Grafana** integrado à API fornecida.

**•** Coletar dados reais de telemetria (requisições com sucesso e requisições com erro) a partir de uma API ao longo de **3 dias**.

**•** Criar dashboards informativos e claros no **Grafana** para monitoramento operacional em tempo real.

**•** Construir preditores de **baseline** baseados em defasagens (*lags*) e médias móveis simples.

**•** Treinar modelos de predição para séries temporais de tráfego (requisições com sucesso) e falhas (requisições com erro).

**•** Avaliar modelos de predição de forma progressiva utilizando **MAE** e **MSE** sobre partições crescentes dos dados.

**•** Realizar **Feature Engineering** adequada para séries temporais de telemetria.

**•** Aplicar modelos tradicionais de Machine Learning para regressão e compará-los rigorosamente aos baselines.

**•** Apresentar resultados técnicos e analíticos de forma clara, estruturada e colaborativa em equipe.

**Especificação do Produto Final:**

Vocês deverão configurar o ambiente, executar a coleta, construir os dashboards e desenvolver os experimentos preditivos atendendo rigorosamente aos seguintes requisitos técnicos:

**1\. Ambiente de Observabilidade e Dashboards (Prometheus & Grafana)**

A partir do código da API Django já instrumentado e conectado aos contadores do Prometheus (fornecido pelo professor), a equipe deverá:

**• Configuração do Ambiente:** Subir e configurar corretamente a pilha API Django \+ Prometheus \+ Grafana, garantindo a raspagem (*scraping*) contínua das métricas de requisições da API.

**• Dashboard 1 — Requisições com Sucesso:** Criar um dashboard dedicado no Grafana para monitorar o número de requisições atendidas com sucesso (2xx) ao longo do tempo.

**• Dashboard 2 — Requisições com Erro:** Criar um dashboard dedicado no Grafana para monitorar o número de requisições que resultaram em erro (4xx e 5xx) ao longo do tempo.

**2\. Coleta de Dados da API (Janela de 3 Dias)**

**•** Realizar a **coleta contínua dos dados durante 3 dias (72 horas)** a partir das métricas expostas pela API/Prometheus.

**•** Estruturar e consolidar a série temporal coletada contendo o carimbo de tempo (*timestamp*), a contagem de **requisições com sucesso** e a contagem de **requisições com erro**.

**3\. Motor Preditivo Baseline (7 Modelos de Referência)**

A partir dos 3 dias coletados, vocês deverão construir e treinar **7 preditores de baseline**, aplicando todos eles para prever **tanto o número de requisições com sucesso quanto o número de requisições com erro**:

1\. Lag de 1 hora

2\. Lag de 3 horas

3\. Lag de 12 horas

4\. Lag de 24 horas

5\. Média Móvel Simples de 3 horas

6\. Média Móvel Simples de 12 horas

7\. Média Móvel Simples de 24 horas

**4\. Avaliação Progressiva por Partições (MAE e MSE)**

Para avaliar a estabilidade e a evolução do erro conforme o volume de histórico aumenta, vocês deverão dividir os últimos **3 dias coletados em 4 partições cumulativas**:

**• 1ª Partição:** 1/4 dos dados coletados (primeiras 18 horas)

**• 2ª Partição:** 2/4 dos dados coletados (primeiras 36 horas)

**• 3ª Partição:** 3/4 dos dados coletados (primeiras 54 horas)

**• 4ª Partição:** 4/4 dos dados coletados (todas as 72 horas / 3 dias completos)

Para **cada modelo** e **em cada uma das 4 partições**, vocês deverão calcular o **Erro Médio Absoluto (MAE)** e o **Erro Médio Quadrático (MSE)**, reportando os resultados separadamente para requisições com sucesso e requisições com erro.

**5\. Feature Engineering e Modelo Tradicional de Machine Learning**

**• Feature Engineering:** Criar atributos relevantes a partir da série temporal coletada (ex.: hora do dia, período do dia, dia da semana, defasagens/lags, médias e desvios em janelas deslizantes, tendências entre horas consecutivas).

**• Modelagem Tradicional:** Treinar e aplicar pelo menos um modelo tradicional de regressão — como **Árvore de Regressão (Regression Tree)**, **Random Forest** ou **XGBoost** — para prever o número de requisições com sucesso e o número de requisições com erro.

**• Comparação Rigorosa:** Avaliar o modelo tradicional com MAE e MSE nas mesmas partições e demonstrar visual e numericamente o seu desempenho frente aos 7 modelos de baseline.

**Recursos Fornecidos e Entrega:**

**• Material Fornecido:** O código da API Django com os endpoints e a interligação com os contadores do Prometheus está disponível no repositório: [https\://github.com/mecaniQA/app-monitoring](https://github.com/mecaniQA/app-monitoring) .

**• O CÓDIGO NÃO SERÁ AVALIADO:** Diferentemente das Sprints anteriores, não haverá avaliação de repositório ou correção de código-fonte nesta OAT. Todo o trabalho técnico desenvolvido pela equipe deverá ser comprovado, demonstrado e defendido durante a apresentação.

**Apresentação:**

**•** Vocês devem elaborar uma apresentação clara e objetiva no **Modelo de Apresentação** da disciplina.

**•** A apresentação é o **ÚNICO instrumento avaliado** nesta OAT e deve demonstrar: (1) ambiente Prometheus-Grafana funcionando; (2) os dois dashboards no Grafana (sucesso e erro); (3) coleta dos 3 dias de dados; (4) resultados de MAE e MSE dos 7 baselines nas 4 partições; (5) Feature Engineering e modelo tradicional aplicado; (6) comparação crítica dos resultados.

**•** A apresentação deverá ser submetida no ambiente da disciplina conforme orientação do professor antes do dia da banca: 

**Avaliação:**

Nesta OAT 4 integrada, o processo avaliativo foi unificado para as disciplinas de **Modelos de Aprendizagem de Máquina** e **Computação em Nuvem**. **O código-fonte não será avaliado.** A nota final (de 0 a 10 pontos em cada disciplina) será atribuída **exclusivamente por meio da apresentação oral** e arguição técnica conduzida pelo professor.

**Observações importantes:**

**1\.** Apresentações fora do padrão estabelecido serão pontuadas com zero.

**2\.** Como o código não será avaliado separadamente, qualquer etapa técnica que não for demonstrada ou evidenciada na apresentação não poderá ser pontuada.

**3\. TODOS OS MEMBROS DA EQUIPE DEVEM PARTICIPAR ATIVAMENTE DA APRESENTAÇÃO.**

**4\.** Se a equipe não apresentar dentro da janela estipulada (02/12 a 09/12), a nota da atividade será zero em ambas as disciplinas.

**5\.** Em caso de ausência não justificada de um membro da equipe no dia da apresentação, o integrante ausente ficará com nota zero.

**Pontuação:**

| Disciplina | Instrumento Avaliativo | Nota Máxima |
| :---- | :---- | :---: |
| Modelos de Aprendizagem de Máquina | Apresentação Oral (OAT 4\) | 10 pontos |
| Computação em Nuvem | Apresentação Oral (OAT 4\) | 10 pontos |

**Prazos:**

| Atividade | Data |
| :---- | :---: |
| OAT 4 — Apresentações (MODAM \+ Computação em Nuvem) | de 02/12/2026 a 09/12/2026 |

**BAREMA:**  
[**BAREMA DA ATIVIDADE 4 — OBSERVABILIDADE EM NUVEM E PREDIÇÃO DE REQUISIÇÕES**](https://docs.google.com/spreadsheets/d/13eYtnRJeR0EK620ZP4FHL_KLaXiiGBT_9pupfUM49I8/edit?usp=sharing)

| Critério de Avaliação | Descrição do que será observado na apresentação | Pontuação |
| :---- | :---- | :---: |
| **1\. Ambiente Prometheus-Grafana** | Configuração correta do ambiente integrado à API Django fornecida e coleta ativa das métricas. | 1,0 |
| **2\. Dashboards no Grafana** | Criação e clareza dos dois dashboards exigidos (Requisições com Sucesso e Requisições com Erro). | 1,0 |
| **3\. Coleta de Dados (3 dias)** | Evidência e qualidade da coleta contínua de 3 dias de dados de sucesso e erro a partir da API. | 1,0 |
| **4\. Preditores de Baseline (1 a 7\)** | Construção e treinamento corretos dos 7 modelos baseline (lags 1h, 3h, 12h, 24h e médias móveis 3h, 12h, 24h) para sucesso e erro. | 1,5 |
| **5\. Avaliação por Partições (MAE e MSE)** | Divisão correta em 4 partições (1/4, 2/4, 3/4 e 4/4) com cálculo e análise de MAE e MSE por modelo e por partição. | 1,5 |
| **6\. Feature Engineering** | Qualidade, coerência e justificativa técnica das features criadas para modelagem de séries temporais. | 1,0 |
| **7\. Modelo Tradicional de ML e Comparação** | Aplicação correta de modelo tradicional (Regression Tree, Random Forest ou XGBoost) para sucesso e erro, com comparação crítica frente aos baselines. | 1,0 |
| **8\. Apresentação, Domínio e Participação** | Clareza na exposição dos resultados, respostas à arguição e participação efetiva de todos os membros da equipe. | 1,0 |
| **9\. Material da Apresentação** | Fontes, títulos, número de páginas | 0,25 |
| **10\. Material da Apresentação** | Resolução e tamanho de imagens | 0,25 |
| **11\. Material da Apresentação** | Agenda | 0,25 |
| **12\. Material da Apresentação** | Contextualização clara do problema da MecâniQA e do objetivo do MVP na Fase 4\. | 0,25 |
| **TOTAL** |  | **10,0** |

