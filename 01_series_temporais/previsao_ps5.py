"""
Análise de Séries Temporais - Previsão de Vendas PlayStation 5
Resolução dos Desafios 1 a 4.

OBS: o repositório original da disciplina não estava acessível; este script
reconstrói a lógica base descrita no enunciado (histórico simulado de 24 meses
+ projeção "tipo ARIMA(0,1,0) com drift") e já inclui as 4 alterações pedidas.
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------- Desafio 1
# >>> TROQUE pelos 4 ÚLTIMOS DÍGITOS DA SUA MATRÍCULA <<<
SEMENTE = 1234
DESVIO_RUIDO = 1500          # antes: 600
np.random.seed(SEMENTE)

# Histórico simulado: 24 meses (jan/2024 a dez/2025)
meses_hist = pd.date_range("2024-01-01", periods=24, freq="MS")
tendencia = np.linspace(20000, 32000, 24)
ruido = np.random.normal(0, DESVIO_RUIDO, 24)
vendas = pd.Series(tendencia + ruido, index=meses_hist)

# Taxa de crescimento médio (unidades/mês) = média das variações mês a mês
variacoes = vendas.diff().dropna()
crescimento_medio = variacoes.mean()
desvio_var = variacoes.std()
print(f"Semente: {SEMENTE} | ruído σ={DESVIO_RUIDO}")
print(f"Crescimento médio mensal: {crescimento_medio:,.1f} un/mês | σ das variações: {desvio_var:,.1f}")

# COMENTÁRIO DO DESAFIO 1 (impacto do aumento do ruído de 600 -> 1.500):
# O crescimento médio é a média de diff() = (último - primeiro)/23, ou seja,
# depende só dos dois pontos extremos da série. Ao subir σ de 600 para 1.500,
# o valor esperado do crescimento continua ~ (32000-20000)/23 ≈ 521 un/mês,
# mas a VARIÂNCIA desse estimador cresce ~6,25x (desvio ≈ 1500*√2/23 ≈ 92 un/mês
# contra ≈ 37 un/mês antes). Com a mesma semente, o crescimento calculado muda
# (veja a comparação impressa abaixo): a taxa fica mais instável/ruidosa, a
# volatilidade das variações mensais (σ) explode (~σ√2) e, por consequência,
# a margem de erro da projeção fica bem mais larga.
def cresc(sigma, seed=SEMENTE):
    r = np.random.default_rng(seed).normal(0, sigma, 24)
    s = pd.Series(tendencia + r)
    return s.diff().dropna().mean(), s.diff().dropna().std()

for sg in (600, 1500):
    c, d = cresc(sg)
    print(f"  [comparação, mesma semente] σ ruído={sg:>5}: crescimento={c:8.1f} | σ variações={d:8.1f}")

# ---------------------------------------------------------------- Desafio 2
HORIZONTE = 12               # antes: 6
meses_futuros = pd.date_range(meses_hist[-1] + pd.offsets.MonthBegin(1),
                              periods=HORIZONTE, freq="MS")

# ---------------------------------------------------------------- Desafio 3
SAZONAL = 1.35               # +35% em novembro e dezembro (Black Friday / Natal)

def projetar(cresc_mensal, desvio=desvio_var):
    """Projeção com drift (ARIMA(0,1,0)+deriva) + sazonalidade + margem de erro."""
    ultimo = vendas.iloc[-1]
    prev, margem = [], []
    for i in range(1, HORIZONTE + 1):                       # range(1, 13)
        nivel = ultimo + cresc_mensal * i                   # tendência
        data = meses_futuros[i - 1]
        if data.month in (11, 12):                          # Desafio 3
            nivel *= SAZONAL
        prev.append(nivel)
        margem.append(1.96 * desvio * np.sqrt(i))           # erro acumulado cresce com √h
    return np.array(prev), np.array(margem)

prev_base, margem_erro = projetar(crescimento_medio)
prev_otim, _ = projetar(crescimento_medio * 1.15)           # +15%
prev_pess, _ = projetar(crescimento_medio * 0.75)           # -25%

print("\nMargem de erro acumulada (IC 95%) por mês projetado:")
for d, m in zip(meses_futuros, margem_erro):
    print(f"  {d:%b/%Y}: ±{m:,.0f}")

tabela = pd.DataFrame({"Base": prev_base, "Otimista": prev_otim, "Pessimista": prev_pess,
                       "Margem_erro": margem_erro}, index=meses_futuros).round(0)
tabela.to_csv("projecoes.csv")
print("\n", tabela.to_string())

# ---------------------------------------------------------------- Desafio 4
fig, ax = plt.subplots(figsize=(13, 6))
ax.plot(vendas.index, vendas.values, color="blue", marker="o", label="Histórico de vendas")
ax.plot(meses_futuros, prev_base, color="red", linestyle="--", label="Cenário Base")
ax.plot(meses_futuros, prev_otim, color="green", label="Cenário Otimista (+15% crescimento)")
ax.plot(meses_futuros, prev_pess, color="orange", label="Cenário Pessimista (-25% crescimento)")
ax.fill_between(meses_futuros, prev_base - margem_erro, prev_base + margem_erro,
                color="red", alpha=0.15, label="Margem de incerteza (Base, IC 95%)")
ax.set_title("PlayStation 5 - Histórico e Cenários de Vendas (12 meses)")
ax.set_xlabel("Mês"); ax.set_ylabel("Unidades vendidas")
ax.grid(alpha=.3); ax.legend(loc="upper left")
plt.tight_layout()
plt.savefig("dashboard_cenarios_ps5.png", dpi=150)
print("\nGráfico salvo: dashboard_cenarios_ps5.png")
