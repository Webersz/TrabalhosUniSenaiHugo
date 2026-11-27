"""Gera os dois modelos pré-treinados (.joblib) usados pelo simulador IoT (dados sintéticos)."""
import numpy as np, joblib
from sklearn.ensemble import RandomForestClassifier
rng = np.random.default_rng(7)
n = 6000
# --- Motor RODANDO: [pressao_saida, temperatura, vazao, horimetro, pressao_media_7dias, pressao_std_7dias, temp_desvio_7dias]
p = rng.normal(7.5, 0.6, n); t = rng.normal(80, 6, n); v = rng.normal(120, 10, n); h = rng.uniform(0, 20000, n)
pm = p * 0.95 + rng.normal(0, .1, n); ps = np.abs(p * 0.1 + rng.normal(0, .05, n)); td = np.abs(t * 0.1 + rng.normal(0, .5, n))
Xr = np.c_[p, t, v, h, pm, ps, td]
risco = (t > 88) * 1.0 + (p < 6.6) * 1.0 + (h > 16000) * 0.8 + (ps > 0.85) * 0.5
yr = (risco + rng.normal(0, .5, n) > 1.4).astype(int)
joblib.dump(RandomForestClassifier(150, random_state=1).fit(Xr, yr), "modelo_rodando.joblib")
# --- Motor PARADO: [pressao_saida, temperatura, horimetro]
p = rng.normal(0.8, 0.4, n); t = rng.normal(35, 8, n); h = rng.uniform(0, 20000, n)
Xp = np.c_[p, t, h]
yp = ((p > 1.4) * 1.0 + (t > 48) * 1.0 + (h > 17000) * 0.6 + rng.normal(0, .4, n) > 1.2).astype(int)
joblib.dump(RandomForestClassifier(150, random_state=1).fit(Xp, yp), "modelo_parado.joblib")
print("modelos salvos")
