"""Atividade Prática: Modelagem de Risco de Crédito (Random Forest)."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (roc_auc_score, confusion_matrix,
                             classification_report, recall_score, precision_score)
from sklearn.model_selection import train_test_split

# ---------------- Parte 1: base e modelo base ----------------
np.random.seed(42)
n = 2000
dados = pd.DataFrame({
    "RendaMensal": np.random.exponential(5000, n) + 1500,
    "ScoreCredito": np.random.randint(300, 950, n),
    "EmprestimosAtivos": np.random.poisson(1.5, n),
})
prob = 1 / (1 + np.exp(-(-0.0003 * dados["RendaMensal"]
                         - 0.005 * dados["ScoreCredito"]
                         + 0.8 * dados["EmprestimosAtivos"])))
dados["Inadimplente"] = (prob > np.random.uniform(0, 1, n)).astype(int)

X = dados.drop(columns=["Inadimplente"])
y = dados["Inadimplente"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

params = dict(n_estimators=200, max_depth=8, max_features="sqrt",
              oob_score=True, n_jobs=-1, random_state=42)
modelo_rf = RandomForestClassifier(**params).fit(X_tr, y_tr)
preds = modelo_rf.predict_proba(X_te)[:, 1]
print("=== PARTE 1 ===")
print(f"Acurácia OOB (Treino): {modelo_rf.oob_score_:.4f}")
print(f"ROC-AUC no Teste: {roc_auc_score(y_te, preds):.4f}")

# ---------------- Parte 2: importância das variáveis ----------------
print("\n=== PARTE 2: Importância das variáveis ===")
imp = pd.Series(modelo_rf.feature_importances_, index=X.columns).sort_values(ascending=False)
print(imp.round(4).to_string())
print(f"-> Maior impacto: {imp.index[0]} ({imp.iloc[0]:.1%})")

# ---------------- Parte 3: desbalanceamento ----------------
print("\n=== PARTE 3 ===")
print(f"Proporção de inadimplentes na base completa: {y.mean():.2%} ({y.sum()} de {n})")
print(f"Acurácia de um 'modelo bobo' que sempre prevê adimplente: {1 - y.mean():.4f}")
pred_cls = modelo_rf.predict(X_te)
print("\nMatriz de confusão (limiar 0,5):")
print(confusion_matrix(y_te, pred_cls))
print("\nClassification report:")
print(classification_report(y_te, pred_cls, digits=3, zero_division=0))

# ---------------- Parte 4: class_weight='balanced' e limiar ----------------
print("=== PARTE 4: Desafio extra ===")
rf_bal = RandomForestClassifier(**params, class_weight="balanced").fit(X_tr, y_tr)
p_bal = rf_bal.predict_proba(X_te)[:, 1]
linhas = []
for nome, p, thr in [("Base, limiar 0,50", preds, 0.5),
                     ("Base, limiar 0,30", preds, 0.3),
                     ("Base, limiar 0,20", preds, 0.2),
                     ("balanced, limiar 0,50", p_bal, 0.5),
                     ("balanced, limiar 0,40", p_bal, 0.4),
                     ("balanced, limiar 0,30", p_bal, 0.3)]:
    yp = (p >= thr).astype(int)
    linhas.append((nome, recall_score(y_te, yp), precision_score(y_te, yp, zero_division=0),
                   (yp == y_te).mean(), int(((yp == 1) & (y_te == 0)).sum())))
res = pd.DataFrame(linhas, columns=["Configuração", "Recall(1)", "Precisão(1)", "Acurácia", "FP"])
print(res.round(3).to_string(index=False))
print(f"ROC-AUC balanced: {roc_auc_score(y_te, p_bal):.4f}")
