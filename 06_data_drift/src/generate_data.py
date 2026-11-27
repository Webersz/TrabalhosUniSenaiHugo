"""Tarefa 1 - Gerador de dados climáticos (referência/treino x produção) com cenários de drift."""
import numpy as np, pandas as pd
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
SKY = ["clear", "cloudy", "rainy"]

def gerar(n=1000, seed=42):
    rng = np.random.default_rng(seed)
    # Referência (treino): clima "normal"; sky_condition 60/30/10
    ref = pd.DataFrame({
        "temperature": rng.normal(22, 4, n),
        "humidity": rng.normal(55, 10, n).clip(0, 100),
        "wind_speed": rng.gamma(2.0, 3.0, n),
        "precipitation": rng.exponential(1.0, n),
        "sky_condition": rng.choice(SKY, n, p=[0.6, 0.3, 0.1]),
    })
    # Produção: deslocamento nas contínuas + mudança brusca 10/30/60 em sky_condition
    cur = pd.DataFrame({
        "temperature": rng.normal(26, 5, n),          # mais quente e mais disperso
        "humidity": rng.normal(68, 12, n).clip(0, 100),
        "wind_speed": rng.gamma(2.0, 3.0, n),          # SEM drift (controle)
        "precipitation": rng.exponential(2.2, n),
        "sky_condition": rng.choice(SKY, n, p=[0.1, 0.3, 0.6]),
    })
    # Data Quality: 5% de NaN em temperature (falha intermitente de sensor) só na produção
    idx = rng.choice(n, int(0.05 * n), replace=False)
    cur.loc[idx, "temperature"] = np.nan
    return ref, cur

if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    ref, cur = gerar()
    ref.to_csv(DATA / "reference_data.csv", index=False)
    cur.to_csv(DATA / "current_data.csv", index=False)
    print(f"reference_data.csv: {ref.shape} | current_data.csv: {cur.shape}")
    print("NaN em temperature (produção): %.1f%%" % (100 * cur.temperature.isna().mean()))
    print("sky_condition ref:\n", ref.sky_condition.value_counts(normalize=True).round(2).to_string())
    print("sky_condition prod:\n", cur.sky_condition.value_counts(normalize=True).round(2).to_string())
