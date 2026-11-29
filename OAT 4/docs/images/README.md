# Evidências Visuais — OAT 4 (Prometheus & Grafana em Tema Escuro)

Estrutura organizada para salvar as capturas de tela em alta resolução (1920x1080 / Full Size) que serão inseridas na apresentação [../apresentacao/apresentacao_oat4.md](../apresentacao/apresentacao_oat4.md):

## 1. `prometheus/`
*(Ativar tema escuro clicando no ícone de Lua/Sol no canto superior direito de `https://prometheus.plataformatech.online`)*
- `01_targets_up.png` — Página **Status → Targets** com `mecaniqa-django-api` (`UP`).
- `02_graph_sucesso_1h.png` — Aba **Graph** para `sum(increase(mecaniqa_api_requests_success_total[1h]))`.
- `03_graph_erro_1h.png` — Aba **Graph** para `sum(increase(mecaniqa_api_requests_error_total[1h]))`.
- `04_graph_taxa_por_status_class.png` — Aba **Graph** para `sum by (status_class) (rate(mecaniqa_api_requests_total[5m])) * 60`.

## 2. `grafana_sucesso/`
*(Em `https://grafana.plataformatech.online`, tema escuro já é o padrão; adicione `&kiosk` na URL para capturar o dashboard inteiro sem barras laterais, e use **⋮ → View** para capturar cada gráfico separado)*
- `01_dashboard_completo_sucesso.png` — Tela cheia do Dashboard 1 (`Last 3 days` em 02/12).
- `02_chart_sucesso_por_hora.png` — Painel individual: *Requisições com Sucesso por Hora (2xx)*.
- `03_chart_taxa_sucesso_minuto.png` — Painel individual: *Taxa de Sucesso por Minuto (Tempo Real)*.
- `04_chart_sucesso_por_status_code.png` — Painel individual: *Requisições com Sucesso por Status Code (200, 201, 202)*.
- `05_chart_distribuicao_2xx.png` — Painel individual: *Distribuição Acumulada por Status Code (2xx)*.

## 3. `grafana_erro/`
- `01_dashboard_completo_erro.png` — Tela cheia do Dashboard 2 (`Last 3 days` em 02/12).
- `02_chart_erro_por_hora.png` — Painel individual: *Requisições com Erro por Hora (4xx + 5xx)*.
- `03_chart_taxa_erro_minuto.png` — Painel individual: *Taxa de Erros por Minuto (Tempo Real)*.
- `04_chart_erro_por_classe_4xx_5xx.png` — Painel individual: *Erros por Classe (4xx vs 5xx)*.
- `05_chart_erro_por_status_code.png` — Painel individual: *Erros por Status Code (400..503)*.
- `06_chart_proporcao_e_ranking_erro.png` — Painéis *Proporção Acumulada (4xx vs 5xx)* e *Ranking por Status Code*.

---

### Dica rápida para captura em alta qualidade no Chrome / Edge (Windows)
1. Pressione `F12` (DevTools) → `Ctrl + Shift + P` → digite **`Capture full size screenshot`** (captura a página inteira em alta resolução sem cortar painéis abaixo da dobra).
2. Para capturar um gráfico individual do Grafana em resolução máxima: clique nos **3 pontinhos (`⋮`)** do painel → **View** → repita `F12` → `Ctrl + Shift + P` → `Capture screenshot`.
