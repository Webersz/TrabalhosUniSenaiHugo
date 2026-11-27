# Trabalho 10 - Monitoramento e Pipeline de Alertas de Data Drift

Aluno: Bernardo Weber da Silva (matrícula 2208216) - UniSENAI, Engenharia de Software & MLOps - Prof. Hugo Menezes Barra

## Como executar
```bash
pip install numpy pandas scipy plotly
python src/generate_data.py   # gera data/reference_data.csv e data/current_data.csv
python src/detect_drift.py    # testes estatísticos + reports/drift_report.html + JSON + relatório executivo
```

## Pipeline
1. **generate_data.py (Tarefa 1):** referência com `sky_condition` 60/30/10 (clear/cloudy/rainy); produção com mudança brusca para 10/30/60. Injeta 5% de NaN em `temperature` na produção. As variáveis contínuas de produção também sofrem deslocamento (temperatura, umidade, precipitação); `wind_speed` fica sem alteração, como controle.
2. **detect_drift.py (Tarefa 2):** `ks_2samp` para `temperature`, `humidity`, `wind_speed`, `precipitation` (NaN descartados no teste e reportados à parte) e **Qui-Quadrado** (`chi2_contingency`) para a categórica `sky_condition`, pois o KS não se aplica a variáveis categóricas. Limiar: p-value < 0,05. Gera `reports/drift_report.html` (Plotly).
3. **report_generator.py (Tarefa 3):** lê os resultados calculados em tempo de execução e gera `data/drift_summary.json` (timestamp, nº de variáveis, % de colunas com drift, p-value/estatística/nulos por coluna, decisão de retreino) e `reports/exec_summary.html` e `.md`. Regra de decisão: retreinar se >= 30% das colunas tiverem drift; alerta de Data Quality se > 2% de NaN.

## Resultados
| Variável | Teste | Estatística | p-value | Status |
|---|---|---|---|---|
| temperature | KS | 0,3788 | 8,5e-63 | DRIFT |
| humidity | KS | 0,4820 | 1,4e-105 | DRIFT |
| wind_speed | KS | 0,0300 | 0,759 | Estável |
| precipitation | KS | 0,3560 | 1,2e-56 | DRIFT |
| sky_condition | Qui-Quadrado | 736,68 | 1,1e-160 | DRIFT |

80% das colunas com drift; 5% de NaN em `temperature`. **Decisão: acionar retreinamento.**

## Parecer técnico
- A produção ficou mais quente, mais úmida e muito mais chuvosa (rainy de ~10% para ~60%): ocorreu **data drift** nas entradas. Um modelo treinado na referência vê, em produção, regiões do espaço de features pouco ou nada representadas no treino, o que tende a degradar a performance mesmo sem mudar o código.
- Mudança de `sky_condition` e `precipitation` juntas indica uma **mudança de regime climático/sazonal**, não ruído.
- `wind_speed` estável mostra que o pipeline não gera falsos positivos nesta amostra.
- Os 5% de NaN em `temperature` são um problema de **qualidade**, separado do drift estatístico: pode vir de sensor defeituoso e deve ser tratado (imputação ou alerta de infraestrutura) antes do retreino.
- **Ações recomendadas:** (1) retreinar com dados recentes que incluam o novo regime; (2) investigar e corrigir a falha intermitente do sensor de temperatura; (3) manter este job agendado, com alerta quando `acionar_retreinamento` for verdadeiro; (4) acompanhar a métrica de negócio do modelo assim que houver rótulos, pois drift nas entradas sinaliza risco, mas não prova perda de acurácia.
- Limitação: os dados são sintéticos; com amostras grandes o KS detecta diferenças pequenas, então vale combinar o p-value com o tamanho do efeito (a estatística KS).
