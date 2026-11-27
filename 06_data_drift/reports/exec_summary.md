# Relatório Executivo de Data Drift
_Gerado em 2026-11-27T03:05:15_

- Variáveis analisadas: **5**
- Colunas com drift: **80.0%** (temperature, humidity, precipitation, sky_condition)
- Decisão: **ACIONAR RETREINAMENTO**

| Variável | Teste | Estatística | p-value | % NaN (prod) | Status |
|---|---|---|---|---|---|
| temperature | Kolmogorov-Smirnov (ks_2samp) | 0.3788 | 8.50e-63 | 5.0% | 🚨 DRIFT |
| humidity | Kolmogorov-Smirnov (ks_2samp) | 0.4820 | 1.38e-105 | 0.0% | 🚨 DRIFT |
| wind_speed | Kolmogorov-Smirnov (ks_2samp) | 0.0300 | 7.59e-01 | 0.0% | ✅ Estável |
| precipitation | Kolmogorov-Smirnov (ks_2samp) | 0.3560 | 1.16e-56 | 0.0% | 🚨 DRIFT |
| sky_condition | Qui-Quadrado (chi2_contingency) | 736.6759 | 1.08e-160 | 0.0% | 🚨 DRIFT |

## Data Quality
- ⚠️ `temperature`: 5.0% de valores ausentes em produção

## Diagnóstico final
Saúde dos dados: **CRÍTICA**. 80.0% das colunas apresentam drift significativo (alpha=0.05). Recomenda-se retreinar o modelo com dados recentes e corrigir os problemas de qualidade apontados.