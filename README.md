# Trabalhos UniSENAI - Engenharia de Dados e MLOps / Machine Learning

| Pasta | Trabalho | Rodar |
|---|---|---|
| 01_series_temporais | Previsão de vendas PS5 (Desafios 1-4) | `python previsao_ps5.py` (seed 8216) |
| 02_risco_credito_rf | Risco de crédito com Random Forest | `python risco_credito.py` |
| 03_engenharia_dados_duckdb | OLTP 3FN -> Star Schema -> Excel | `python pipeline_dw.py` |
| 04_mlops_manutencao | Pipeline MLOps (features, SMOTE, custo) | `python app_manutencao_otimizado.py` |
| 05_iot_streamlit | Simulador IoT + histórico (Q4) | `python treinar_modelos.py && streamlit run app_iot.py` |
| 06_data_drift | Trabalho 10 - Data Drift (KS, Qui-Quadrado, relatórios) | `python src/generate_data.py && python src/detect_drift.py` |
| relatorios | PDFs de entrega (um por trabalho) | `python gerar_relatorios.py` |

Dependências: `pip install numpy pandas scikit-learn matplotlib duckdb openpyxl xgboost catboost lightgbm imbalanced-learn streamlit joblib reportlab`

Adicionados depois: `06_data_drift` (Trabalho 10), `07_etl_logitech` (Trabalho 05 - ETL: `python etl_logitech.py`) e `08_simulado` (gabarito comentado, PDF em `relatorios/08_simulado.pdf`; PDFs extras via `python gerar_pdf_extra.py`).
