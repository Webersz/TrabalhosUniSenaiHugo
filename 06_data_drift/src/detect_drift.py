"""Tarefa 2 - Pipeline estatístico: KS-Test (numéricas) e Qui-Quadrado (categórica) + gráficos Plotly."""
import json
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE = Path(__file__).resolve().parent.parent
ALPHA = 0.05                                  # limiar de significância
NUMERICAS = ["temperature", "humidity", "wind_speed", "precipitation"]
CATEGORICAS = ["sky_condition"]

def analisar(ref, cur):
    resultados = {}
    for col in NUMERICAS:
        r, c = ref[col].dropna(), cur[col].dropna()          # KS ignora NaN (reportados à parte)
        ks = stats.ks_2samp(r, c)
        resultados[col] = dict(tipo="numérica", teste="Kolmogorov-Smirnov (ks_2samp)",
            estatistica=float(ks.statistic), p_value=float(ks.pvalue), drift=bool(ks.pvalue < ALPHA),
            nulos_referencia=float(ref[col].isna().mean()), nulos_producao=float(cur[col].isna().mean()),
            media_ref=float(r.mean()), media_prod=float(c.mean()))
    for col in CATEGORICAS:                                   # categórica: Qui-Quadrado
        cats = sorted(set(ref[col].dropna()) | set(cur[col].dropna()))
        tab = np.array([[(ref[col] == k).sum() for k in cats], [(cur[col] == k).sum() for k in cats]])
        chi2, p, _, _ = stats.chi2_contingency(tab)
        resultados[col] = dict(tipo="categórica", teste="Qui-Quadrado (chi2_contingency)",
            estatistica=float(chi2), p_value=float(p), drift=bool(p < ALPHA),
            nulos_referencia=float(ref[col].isna().mean()), nulos_producao=float(cur[col].isna().mean()),
            distribuicao_ref={k: float((ref[col] == k).mean()) for k in cats},
            distribuicao_prod={k: float((cur[col] == k).mean()) for k in cats})
    return resultados

def grafico(ref, cur, resultados, destino):
    cols = NUMERICAS + CATEGORICAS
    fig = make_subplots(rows=3, cols=2, subplot_titles=[
        f"{c} - {'DRIFT' if resultados[c]['drift'] else 'Estável'} (p={resultados[c]['p_value']:.2e})" for c in cols])
    for i, c in enumerate(cols):
        r, k = divmod(i, 2)
        if c in NUMERICAS:
            fig.add_trace(go.Histogram(x=ref[c], name="Referência", opacity=.6, marker_color="#1f77b4",
                          histnorm="probability density", legendgroup="ref", showlegend=i == 0), row=r + 1, col=k + 1)
            fig.add_trace(go.Histogram(x=cur[c], name="Produção", opacity=.6, marker_color="#d62728",
                          histnorm="probability density", legendgroup="cur", showlegend=i == 0), row=r + 1, col=k + 1)
        else:
            cats = sorted(ref[c].unique())
            fig.add_trace(go.Bar(x=cats, y=[(ref[c] == x).mean() for x in cats], marker_color="#1f77b4", showlegend=False), row=r + 1, col=k + 1)
            fig.add_trace(go.Bar(x=cats, y=[(cur[c] == x).mean() for x in cats], marker_color="#d62728", showlegend=False), row=r + 1, col=k + 1)
    fig.update_layout(barmode="overlay", height=1000, title="Data Drift - Referência x Produção (dados climáticos)")
    fig.write_html(destino)

def main():
    ref = pd.read_csv(BASE / "data" / "reference_data.csv")
    cur = pd.read_csv(BASE / "data" / "current_data.csv")
    res = analisar(ref, cur)
    (BASE / "reports").mkdir(exist_ok=True)
    grafico(ref, cur, res, BASE / "reports" / "drift_report.html")
    for c, v in res.items():
        print(f"{c:15s} {v['teste']:34s} stat={v['estatistica']:.4f} p={v['p_value']:.3e} {'DRIFT' if v['drift'] else 'estável'}")
    return res, ref, cur

if __name__ == "__main__":
    from report_generator import gerar_relatorios
    res, ref, cur = main()
    gerar_relatorios(res, alpha=ALPHA)
