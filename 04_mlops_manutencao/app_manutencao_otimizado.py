"""
Pipeline MLOps OTIMIZADO - Manutenção Preditiva (TechIndustries)
Tarefa 2: features temporais avançadas | Tarefa 3: SMOTE (só no treino)
Tarefa 4: Custo financeiro (FN x R$15.000 + FP x R$500)
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from imblearn.over_sampling import SMOTE                       # pip install imbalanced-learn
from sklearn.metrics import confusion_matrix, recall_score, precision_score
from app_manutencao import gerar_dados, features_base, criar_modelos, dividir, SEED

CUSTO_FN, CUSTO_FP = 15_000, 500

# ------------------------------------------------------------------ Tarefa 2
def features_avancadas(df):
    d = features_base(df)          # médias/desvios de 6h (base)
    # taxa de variação (diferença percentual) para vibração e pressão
    d["vibracao_pct"] = df["vibracao"].pct_change().reindex(d.index)
    d["pressao_pct"] = df["pressao"].pct_change().reindex(d.index)
    # janelas móveis de 12h (máximo e mínimo) para temperatura e vibração
    for c in ["temperatura", "vibracao"]:
        d[f"{c}_max_12h"] = df[c].rolling(window=12).max().reindex(d.index)
        d[f"{c}_min_12h"] = df[c].rolling(window=12).min().reindex(d.index)
    # interação
    d["temp_x_vibracao"] = d["temperatura"] * d["vibracao"]
    return d.replace([np.inf, -np.inf], np.nan).dropna()

# ------------------------------------------------------------------ Tarefa 4
def avaliar(modelos, X_tr, y_tr, X_te, y_te):
    linhas, cms = [], {}
    for nome, m in modelos.items():
        m.fit(X_tr, y_tr); p = m.predict(X_te)
        cm = confusion_matrix(y_te, p); cms[nome] = cm
        fp, fn = int(cm[0, 1]), int(cm[1, 0])
        linhas.append({"Modelo": nome, "Recall": recall_score(y_te, p),
                       "Precisão": precision_score(y_te, p, zero_division=0),
                       "Alarmes Falsos (FP)": fp, "Falhas Perdidas (FN)": fn,
                       "Custo Financeiro Total (R$)": fn * CUSTO_FN + fp * CUSTO_FP})
    return pd.DataFrame(linhas), cms

def imprimir(titulo, tab):
    t = tab.copy()
    t["Recall"] = t["Recall"].map("{:.3f}".format); t["Precisão"] = t["Precisão"].map("{:.3f}".format)
    t["Custo Financeiro Total (R$)"] = t["Custo Financeiro Total (R$)"].map(lambda v: f"R$ {v:,.0f}".replace(",", "."))
    print(f"\n{'=' * 100}\n{titulo}\n{'=' * 100}\n{t.to_string(index=False)}")

def painel(cms, tab, titulo, arq):
    fig, axs = plt.subplots(1, 5, figsize=(22, 4.4))
    for ax, (n, cm) in zip(axs, cms.items()):
        ax.imshow(cm, cmap="Blues")
        for (i, j), v in np.ndenumerate(cm):
            ax.text(j, i, v, ha="center", va="center", fontsize=15,
                    color="white" if v > cm.max() / 2 else "black")
        custo = tab.loc[tab.Modelo == n, "Custo Financeiro Total (R$)"].iloc[0]
        ax.set_title(f"{n}\nCusto: R$ {custo:,.0f}".replace(",", "."), fontsize=11)
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1]); ax.set_xlabel("Previsto"); ax.set_ylabel("Real")
    fig.suptitle(titulo, fontsize=14); plt.tight_layout(); plt.savefig(arq, dpi=130); plt.close()

if __name__ == "__main__":
    bruto = gerar_dados()
    resultados = {}

    # A) base: features originais + class weights
    X_tr, X_te, y_tr, y_te = dividir(features_base(bruto))
    peso = (y_tr == 0).sum() / (y_tr == 1).sum()
    resultados["A) Features base + Class Weights"] = avaliar(criar_modelos(peso), X_tr, y_tr, X_te, y_te)

    # B) features avançadas + class weights
    X_tr, X_te, y_tr, y_te = dividir(features_avancadas(bruto))
    peso = (y_tr == 0).sum() / (y_tr == 1).sum()
    resultados["B) Features avançadas + Class Weights"] = avaliar(criar_modelos(peso), X_tr, y_tr, X_te, y_te)

    # C) features avançadas + SMOTE (APENAS no treino; o teste permanece intocado)
    X_sm, y_sm = SMOTE(random_state=SEED).fit_resample(X_tr, y_tr)
    print(f"SMOTE: treino {len(X_tr)} -> {len(X_sm)} linhas | falhas {int(y_tr.sum())} -> {int(y_sm.sum())} "
          f"| teste inalterado: {len(X_te)} linhas")
    resultados["C) Features avançadas + SMOTE"] = avaliar(criar_modelos(None), X_sm, y_sm, X_te, y_te)

    for k, (tab, _) in resultados.items():
        imprimir(k, tab)

    # Pergunta 1: impacto das novas variáveis no Recall dos GB
    print("\nPERGUNTA 1 - Recall dos Gradient Boosting (A -> B -> C)")
    ra, rb, rc = (resultados[k][0].set_index("Modelo")["Recall"] for k in resultados)
    for m in ["XGBoost", "CatBoost", "LightGBM"]:
        print(f"  {m:9s}: {ra[m]:.3f} -> {rb[m]:.3f} ({rb[m]-ra[m]:+.3f}) -> {rc[m]:.3f} ({rc[m]-rb[m]:+.3f} c/ SMOTE)")

    # Recomendação: menor custo entre todas as combinações
    todos = pd.concat([t.assign(Cenário=k) for k, (t, _) in resultados.items()], ignore_index=True)
    melhor = todos.loc[todos["Custo Financeiro Total (R$)"].idxmin()]
    print(f"\nRECOMENDAÇÃO: {melhor['Modelo']} | {melhor['Cenário']} | "
          f"custo R$ {melhor['Custo Financeiro Total (R$)']:,.0f} | recall {melhor['Recall']:.3f}")
    todos.to_csv("custos_todos_cenarios.csv", index=False)

    # painel final (cenário com SMOTE) e painel do melhor cenário
    tabC, cmsC = resultados["C) Features avançadas + SMOTE"]
    painel(cmsC, tabC, "Matrizes de confusão - features avançadas + SMOTE (teste)", "matriz_comparativa_otimizada.png")
    tb, cb = resultados[melhor["Cenário"]]
    painel(cb, tb, f"Melhor cenário por custo: {melhor['Cenário']}", "matriz_melhor_cenario.png")
