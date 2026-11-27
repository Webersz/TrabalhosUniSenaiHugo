"""Protótipo ORIGINAL (reconstruído): simulador IoT de manutenção preditiva em Streamlit."""
import time, random
from datetime import datetime
import joblib, numpy as np, pandas as pd, streamlit as st

st.set_page_config(page_title="IoT Manutenção Preditiva", layout="wide")
modelo_rodando = joblib.load("modelo_rodando.joblib")
modelo_parado = joblib.load("modelo_parado.joblib")

def gerar_leitura():
    """Simula um pacote de telemetria do compressor."""
    rodando = random.random() < 0.7
    if rodando:
        return dict(status_operacao="Rodando", pressao_saida=np.random.normal(7.3, 0.9),
                    temperatura=np.random.normal(83, 7), vazao=np.random.normal(120, 12),
                    horimetro=random.uniform(500, 19000))
    return dict(status_operacao="Parado", pressao_saida=abs(np.random.normal(0.9, 0.6)),
                temperatura=np.random.normal(36, 9), vazao=0.0, horimetro=random.uniform(500, 19000))

def prever_ponto_dinamicamente(l):
    """Chaveamento dinâmico: escolhe o modelo pelo status_operacao do pacote."""
    if l["status_operacao"] == "Rodando":
        # features derivadas aproximadas por fatores fixos (limitação discutida na Questão 2)
        x = [[l["pressao_saida"], l["temperatura"], l["vazao"], l["horimetro"],
              l["pressao_saida"] * 0.95, l["pressao_saida"] * 0.1, l["temperatura"] * 0.1]]
        pred = modelo_rodando.predict(x)[0]
    else:
        x = [[l["pressao_saida"], l["temperatura"], l["horimetro"]]]
        pred = modelo_parado.predict(x)[0]
    return "Possível Falha" if pred == 1 else "Normal"

st.title("🏭 Compressores do Brasil S.A. — Telemetria IoT em Tempo Real")
st.sidebar.header("Simulação de rede")
intervalo_base_segundos = st.sidebar.slider("Intervalo base (s)", 0.5, 5.0, 1.0, 0.5)
atraso_iot_max_segundos = st.sidebar.slider("Atraso IoT máx. (s)", 0.0, 5.0, 1.5, 0.5)

if "running" not in st.session_state:
    st.session_state.running = False
c1, c2 = st.columns(2)
if c1.button("▶️ Iniciar"): st.session_state.running = True
if c2.button("⏹️ Parar"): st.session_state.running = False

# --- Questão 4: histórico das últimas 5 leituras guardado na sessão ---
if "historico" not in st.session_state:
    st.session_state.historico = []          # lista de dicts (mais recente primeiro)
TAMANHO_HISTORICO = 5

def registrar_leitura(leitura, resultado):
    st.session_state.historico.insert(0, {
        "Horário": datetime.now().strftime("%H:%M:%S"),
        "Status de Operação": leitura["status_operacao"],
        "Pressão de Saída (bar)": round(leitura["pressao_saida"], 2),
        "Predição": resultado,
    })
    del st.session_state.historico[TAMANHO_HISTORICO:]   # mantém só as 5 últimas

area_cartoes = st.empty()
st.subheader("📋 Histórico Recente (últimas 5 leituras)")
area_historico = st.empty()

def desenhar_historico():
    if st.session_state.historico:
        area_historico.dataframe(pd.DataFrame(st.session_state.historico),
                                 use_container_width=True, hide_index=True)
    else:
        area_historico.info("Aguardando a primeira leitura... clique em Iniciar.")

desenhar_historico()   # mostra o histórico existente mesmo com a simulação parada

while st.session_state.running:
    leitura = gerar_leitura()
    resultado = prever_ponto_dinamicamente(leitura)
    with area_cartoes.container():
        a, b, c, d = st.columns(4)
        a.metric("Status", leitura["status_operacao"])
        b.metric("Pressão de saída (bar)", f"{leitura['pressao_saida']:.2f}")
        c.metric("Temperatura (°C)", f"{leitura['temperatura']:.1f}")
        d.metric("Predição", resultado)
    registrar_leitura(leitura, resultado)
    desenhar_historico()
    # simula latência de rede celular/LoRaWAN
    tempo_de_espera = intervalo_base_segundos + random.uniform(0, atraso_iot_max_segundos)
    time.sleep(tempo_de_espera)
