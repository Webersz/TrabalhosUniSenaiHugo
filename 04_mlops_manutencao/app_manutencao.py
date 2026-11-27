"""
Pipeline base de manutenção preditiva (TechIndustries) - versão ORIGINAL.
5 modelos, desbalanceamento tratado só por pesos de classe.
(Reconstruído: o script original da disciplina não veio anexado ao enunciado.)
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix, recall_score, precision_score
from xgboost import XGBClassifier
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier

SEED = 42

def gerar_dados(horas=24 * 365 * 2, seed=SEED):
    """Telemetria horária (2 anos) com degradação progressiva antes das falhas."""
    rng = np.random.default_rng(seed)
    t = np.arange(horas)
    temp = 70 + 3 * np.sin(2 * np.pi * t / 24) + rng.normal(0, 1.5, horas)
    vib = 2.0 + 0.2 * np.sin(2 * np.pi * t / 24) + rng.normal(0, 0.15, horas)
    pres = 6.0 + rng.normal(0, 0.2, horas)
    falha_em = np.sort(rng.choice(np.arange(200, horas - 50, 1), 45, replace=False))
    falha_em = falha_em[np.insert(np.diff(falha_em) > 150, 0, True)]
    alvo = np.zeros(horas, dtype=int)
    for f in falha_em:
        ini = max(0, f - 48)                         # degradação de ~48 h
        rampa = np.linspace(0, 1, f - ini)
        temp[ini:f] += 5 * rampa ** 2
        vib[ini:f] += 0.5 * rampa ** 2
        pres[ini:f] -= 0.35 * rampa
        alvo[max(0, f - 24):f] = 1                   # falha nas próximas 24 h
    return pd.DataFrame({"temperatura": temp, "vibracao": vib, "pressao": pres,
                         "falha_24h": alvo},
                        index=pd.date_range("2024-01-01", periods=horas, freq="h"))

def features_base(df):
    d = df.copy()
    for c in ["temperatura", "vibracao", "pressao"]:
        d[f"{c}_media_6h"] = d[c].rolling(6).mean()
        d[f"{c}_std_6h"] = d[c].rolling(6).std()
    return d.dropna()

def criar_modelos(peso):
    """peso = scale_pos_weight (n_neg/n_pos). Se None, não usa pesos (caso SMOTE)."""
    usar = peso is not None
    return {
        "Regressão Logística": make_pipeline(StandardScaler(), LogisticRegression(
            max_iter=2000, class_weight="balanced" if usar else None)),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=10, n_jobs=-1,
            random_state=SEED, class_weight="balanced" if usar else None),
        "XGBoost": XGBClassifier(n_estimators=200, max_depth=5, learning_rate=0.1,
            scale_pos_weight=peso if usar else 1, random_state=SEED, eval_metric="logloss", verbosity=0),
        "CatBoost": CatBoostClassifier(iterations=200, depth=5, verbose=0, random_seed=SEED,
            class_weights=[1, peso] if usar else None),
        "LightGBM": LGBMClassifier(n_estimators=200, max_depth=5, random_state=SEED, verbose=-1,
            scale_pos_weight=peso if usar else 1),
    }

def dividir(df, alvo="falha_24h", frac=0.8):
    """Split TEMPORAL (sem embaralhar: evita vazamento do futuro no treino)."""
    corte = int(len(df) * frac)
    X, y = df.drop(columns=[alvo]), df[alvo]
    return X.iloc[:corte], X.iloc[corte:], y.iloc[:corte], y.iloc[corte:]

if __name__ == "__main__":
    df = features_base(gerar_dados())
    X_tr, X_te, y_tr, y_te = dividir(df)
    peso = (y_tr == 0).sum() / (y_tr == 1).sum()
    print(f"Treino: {len(X_tr)} | Teste: {len(X_te)} | % falhas treino: {y_tr.mean():.2%}")
    linhas, fig_data = [], {}
    for nome, m in criar_modelos(peso).items():
        m.fit(X_tr, y_tr); p = m.predict(X_te)
        cm = confusion_matrix(y_te, p); fig_data[nome] = cm
        linhas.append([nome, recall_score(y_te, p), precision_score(y_te, p, zero_division=0),
                       cm[0, 1], cm[1, 0]])
    tab = pd.DataFrame(linhas, columns=["Modelo", "Recall", "Precisão", "FP", "FN"])
    print("\nTABELA COMPARATIVA ORIGINAL\n", tab.round(3).to_string(index=False))
    fig, axs = plt.subplots(1, 5, figsize=(22, 4))
    for ax, (n, cm) in zip(axs, fig_data.items()):
        ax.imshow(cm, cmap="Blues"); ax.set_title(n)
        for (i, j), v in np.ndenumerate(cm): ax.text(j, i, v, ha="center", va="center", fontsize=14)
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1]); ax.set_xlabel("Previsto"); ax.set_ylabel("Real")
    plt.tight_layout(); plt.savefig("matriz_comparativa_5_modelos.png", dpi=130)
