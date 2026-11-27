from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Preformatted, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import csv, html
D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", D + "DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVB", D + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVM", D + "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB")
ss = getSampleStyleSheet()
B = ParagraphStyle("B", fontName="DV", fontSize=9.5, leading=14, spaceAfter=6)
H1 = ParagraphStyle("H1", fontName="DVB", fontSize=15, leading=19, spaceAfter=8, spaceBefore=6, textColor=colors.HexColor("#0b3d91"))
H2 = ParagraphStyle("H2", fontName="DVB", fontSize=11.5, leading=15, spaceAfter=5, spaceBefore=8)
C = ParagraphStyle("C", fontName="DVM", fontSize=6.8, leading=8.4, backColor=colors.HexColor("#f3f4f6"), borderPadding=4, spaceAfter=8)
NOME = "Bernardo Weber da Silva (Matrícula 2208216)"

def P(t): return Paragraph(t, B)
def code(path, ini=None, fim=None):
    t = open(path, encoding="utf-8").read().splitlines()
    t = t[ini:fim]; return Preformatted("\n".join(t), C)
def txt(path): return Preformatted(open(path, encoding="utf-8").read(), C)
def img(path, w=17):
    from PIL import Image as I
    iw, ih = I.open(path).size; return Image(path, width=w * cm, height=w * cm * ih / iw)
def tabela(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "DV", 8), ("FONT", (0, 0), (-1, 0), "DVB", 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe7f7")), ("GRID", (0, 0), (-1, -1), .4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t
def capa(titulo, uc="Engenharia de Dados e MLOps"):
    return [Spacer(1, 3 * cm), Paragraph("UniSENAI", ParagraphStyle("x", fontName="DVB", fontSize=26, alignment=1, textColor=colors.HexColor("#0b3d91"))),
            Spacer(1, 1.5 * cm), Paragraph(titulo, ParagraphStyle("t", fontName="DVB", fontSize=18, leading=24, alignment=1)),
            Spacer(1, 1.5 * cm), Paragraph(f"Unidade Curricular: {uc}<br/>Prof. MSc. Hugo Menezes Barra<br/><br/>Aluno(a): {NOME}<br/>Data: 27/11/2026",
            ParagraphStyle("c", fontName="DV", fontSize=12, leading=20, alignment=1)), PageBreak()]
def build(nome, story):
    SimpleDocTemplate(f"relatorios/{nome}", pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm).build(story)

# ============================= 1. Séries temporais
t1 = "01_series_temporais/"
build("01_series_temporais.pdf", capa("Análise de Séries Temporais<br/>Previsão de Vendas PlayStation 5") + [
 Paragraph("Resolução dos Desafios 1 a 4", H1),
 P("O repositório original da disciplina não estava acessível; o script base foi reconstruído a partir do enunciado "
   "(histórico simulado de 24 meses + projeção com drift, estilo ARIMA(0,1,0)) e já incorpora as alterações pedidas. "
   "Semente usada: <b>8216</b> (4 últimos dígitos da matrícula 2208216)."),
 Paragraph("Desafio 1 - Sensibilidade e volatilidade", H2),
 P("Com a semente 8216 e o desvio do ruído em 1.500, o crescimento médio calculado foi de <b>361,3 un/mês</b> e o desvio das variações mensais foi de 2.228,7. "
   "Com a mesma semente e desvio 600: crescimento 496,0 un/mês e desvio das variações 876,3. Ao aumentar o ruído, a taxa estimada caiu cerca de 27% e a volatilidade das variações mais que dobrou. "
   "Explicação: o crescimento médio é a média de diff() = (último - primeiro)/23, dependendo só das duas pontas da série. O valor esperado continua em torno de "
   "521 un/mês (tendência de 20.000 a 32.000), mas a variância do estimador cresce 6,25x (desvio de cerca de 37 para 92 un/mês), então com ruído alto a taxa fica instável e pode "
   "se afastar bastante do valor verdadeiro (aqui, subestimou). Como a margem de erro usa o desvio das variações, a faixa de incerteza da projeção também fica bem mais larga."),
 Paragraph("Desafios 2 e 3 - Horizonte de 12 meses e sazonalidade", H2),
 P("Horizonte alterado para 12 meses (meses_futuros com periods=12 e laço range(1, 13)). A margem de erro acumulada cresce com a raiz do horizonte "
   "(1,96 x sigma x raiz(h)): de +-4.368 em jan/2026 até +-15.132 em dez/2026. Em novembro e dezembro a previsão recebe +35% (data.month in (11, 12))."),
 txt(t1 + "projecoes.csv"),
 Paragraph("Desafio 4 - Dashboard de cenários", H2), img(t1 + "dashboard_cenarios_ps5.png"),
 P("Cenário otimista = crescimento médio x 1,15; pessimista = x 0,75; faixa sombreada = IC 95% do cenário base. A sazonalidade de 35% foi aplicada aos três cenários para comparação justa."),
 PageBreak(), Paragraph("Código completo", H1), code(t1 + "previsao_ps5.py")])

# ============================= 2. Risco de crédito
t2 = "02_risco_credito_rf/"
build("02_risco_credito_rf.pdf", capa("Modelagem de Risco de Crédito<br/>Random Forest e Análise Crítica de Métricas", "Modelos de Machine Learning") + [
 Paragraph("Resolução - Partes 1 a 4", H1),
 Paragraph("Saída do código", H2), txt(t2 + "saida_console.txt"),
 Paragraph("Respostas", H2),
 P("<b>Parte 1:</b> Acurácia OOB = 0,9344 (bate com os ~93,4% do enunciado) e ROC-AUC no teste = 0,8566, ou seja, boa capacidade de ranqueamento."),
 P("<b>Parte 2 (item 4):</b> a variável de maior impacto é <b>RendaMensal</b> (41,2%), seguida de ScoreCredito (35,6%) e EmprestimosAtivos (23,2%). "
   "Observação: a importância por impureza (MDI) favorece variáveis contínuas de alta cardinalidade como a renda; no gerador dos dados o coeficiente de EmprestimosAtivos (0,8) é o maior "
   "por unidade, mas a renda varia em escala muito maior, daí o ranking."),
 P("<b>Parte 3 (itens 5-6):</b> apenas 6,75% dos clientes são inadimplentes (135 de 2.000). Na matriz de confusão do teste (limiar 0,5) só 2 dos 27 inadimplentes foram detectados: "
   "recall da classe 1 = 7,4%, precisão = 40%."),
 P("<b>Item 7 - reflexão crítica:</b> a acurácia de ~93% <b>não é confiável</b> aqui. Um modelo que prevê 'adimplente' para todo mundo teria 93,25% de acurácia sem detectar um único inadimplente. "
   "A métrica é dominada pela classe majoritária e esconde o fato de que o modelo perde 92,6% dos maus pagadores, que são justamente o custo de negócio relevante (perda de crédito). "
   "Devem-se usar recall/precisão da classe minoritária, F1, PR-AUC, ROC-AUC e custo esperado."),
 P("<b>Parte 4 (item 8):</b> com class_weight='balanced' (limiar 0,5) o recall da classe 1 sobe de 7,4% para 70,4% (precisão cai para 26,8% e FP vai de 3 para 52). "
   "Só reduzindo o limiar do modelo base para 0,20 o recall vai a 55,6%; combinando balanced + limiar 0,30 chega a 81,5%. A troca é clara: mais inadimplentes detectados à custa de mais alarmes falsos "
   "(clientes bons recusados), e a escolha do ponto ideal depende do custo relativo de cada erro."),
 PageBreak(), Paragraph("Código", H1), code(t2 + "risco_credito.py")])

# ============================= 3. Engenharia de dados
t3 = "03_engenharia_dados_duckdb/"
build("03_engenharia_dados_duckdb.pdf", capa("Modelagem Dimensional e Engenharia de Dados com DuckDB<br/>OLTP (3FN) para OLAP (Star Schema)", "Engenharia de Dados") + [
 Paragraph("Relatório de resultados", H1),
 P("Pipeline único (pipeline_dw.py): cria o OLTP, evolui o esquema (oltp_vendedores com 3 vendedores, vendedor_id e forma_pagamento em oltp_pedidos, custo_unitario em oltp_produtos), "
   "faz o ETL para o Star Schema com chaves substitutas (sk_) e naturais (nk_), roda as 3 consultas OLAP e exporta data_warehouse_v2.xlsx. "
   "Nota técnica: o DuckDB não aceita ADD CONSTRAINT FOREIGN KEY por ALTER; por isso as colunas são adicionadas e populadas e a tabela é recriada com a FK declarada. "
   "A base operacional de sala não veio anexada, então foi recriada com 5 clientes, 5 produtos e 12 pedidos."),
 Paragraph("Diagrama do Modelo Estrela (bônus)", H2), img(t3 + "diagrama_modelo_estrela.png", 15),
 Paragraph("Resultados das consultas", H2), txt(t3 + "saida_console.txt"),
 P("<b>Q1:</b> Informática gerou a maior receita (R$ 25.700) e o maior lucro bruto (R$ 7.700). <b>Q2:</b> Rafael Duarte (região Nordeste) gerou mais receita (R$ 12.350). "
   "<b>Q3:</b> Cartão de Crédito lidera em receita (R$ 24.200) e em ticket médio (R$ 3.457,14/item)."),
 PageBreak(), Paragraph("Código", H1), code(t3 + "pipeline_dw.py")])

# ============================= 4. MLOps
t4 = "04_mlops_manutencao/"
rows = [["Modelo", "Cenário", "Recall", "Prec.", "FP", "FN", "Custo (R$)"]]
for r in csv.DictReader(open(t4 + "custos_todos_cenarios.csv")):
    rows.append([r["Modelo"], r["Cenário"][:2] + " " + ("base+pesos" if r["Cenário"][0] == "A" else "avanç.+pesos" if r["Cenário"][0] == "B" else "avanç.+SMOTE"),
                 f"{float(r['Recall']):.3f}", f"{float(r['Precisão']):.3f}", r["Alarmes Falsos (FP)"], r["Falhas Perdidas (FN)"],
                 f"{int(r['Custo Financeiro Total (R$)']):,}".replace(",", ".")])
build("04_mlops_manutencao.pdf", capa("Otimização de Pipeline MLOps<br/>para Manutenção Preditiva Industrial") + [
 Paragraph("Relatório final", H1),
 P("O app_manutencao.py original não veio anexado; foi reconstruído com telemetria sintética horária de 2 anos (temperatura, vibração, pressão; alvo = falha nas próximas 24 h, ~4% de positivos), "
   "5 modelos (Regressão Logística, Random Forest, XGBoost, CatBoost, LightGBM) e split temporal 80/20. Os resultados abaixo valem para estes dados sintéticos e devem ser refeitos com a base real da disciplina."),
 Paragraph("Tarefa 1 - tabela original (features base + pesos de classe)", H2), txt(t4 + "saida_base.txt"), img(t4 + "matriz_comparativa_5_modelos.png"),
 Paragraph("Pergunta 1 - impacto das novas variáveis no Recall dos Gradient Boosting", H2),
 P("Com as features avançadas (variação percentual, max/min 12 h, temp x vibração) o recall ficou: <b>CatBoost 0,842 -> 0,867 (+2,5 p.p.)</b>, LightGBM 0,817 -> 0,825 (+0,8 p.p.), "
   "XGBoost 0,825 -> 0,817 (-0,8 p.p.). O ganho em recall foi pequeno e inconsistente, mas a <b>precisão</b> melhorou nitidamente (XGBoost 0,669 -> 0,772; LightGBM 0,700 -> 0,780) "
   "com menos alarmes falsos (49 -> 29 e 42 -> 28), reduzindo custo. Com o SMOTE o recall subiu mais (+2,5 p.p. em XGBoost e LightGBM) em troca de mais alarmes falsos. "
   "Com apenas ~120 falhas (poucos episódios) no teste, diferenças de 1-3 p.p. equivalem a 1-3 eventos e não são estatisticamente conclusivas."),
 Paragraph("Tarefa 3 e 4 - SMOTE somente no treino + custo financeiro", H2),
 P("SMOTE aplicado apenas em X_treino/y_treino (14.007 -> 26.814 linhas; o teste permaneceu com 3.502 linhas). Custo = FN x R$ 15.000 + FP x R$ 500."),
 tabela(rows, [3.6*cm, 3.4*cm, 1.5*cm, 1.5*cm, 1*cm, 1*cm, 2.6*cm]),
 Spacer(1, 6), img(t4 + "matriz_comparativa_otimizada.png"),
 Paragraph("Recomendação", H2),
 P("Pelo critério de menor custo financeiro neste experimento, o modelo a promover é a <b>Regressão Logística (features base + pesos de classe)</b>: R$ 167.000, recall 0,950, 6 falhas perdidas "
   "(154 alarmes falsos custam R$ 77.000, mas as 6 falhas perdidas custam R$ 90.000). O melhor modelo de árvores é o <b>CatBoost com features avançadas</b> (R$ 260.500; recall 0,867; 16 FN, 41 FP). "
   "Como cada falha perdida custa 30 vezes um alarme falso, vale priorizar recall. Ressalvas: dados sintéticos, janela de teste curta e SMOTE não reduziu o custo da regressão logística; "
   "antes de produção convém validar com validação cruzada temporal, ajustar o limiar de decisão pelo custo e monitorar drift."),
 PageBreak(), Paragraph("Código otimizado", H1), code(t4 + "app_manutencao_otimizado.py")])

# ============================= 5. IoT
t5 = "05_iot_streamlit/"
build("05_iot_streamlit.pdf", capa("Sistema IoT de Manutenção Preditiva em Tempo Real<br/>Compressores do Brasil S.A.") + [
 Paragraph("Seção 1 - Respostas teóricas e analíticas", H1),
 Paragraph("Questão 1 - Roteamento de modelos", H2),
 P("A função prever_ponto_dinamicamente() lê o campo status_operacao do pacote recebido: se for 'Rodando', monta o vetor de features dinâmicas (pressão, temperatura, vazão, horímetro, médias/desvios de 7 dias) e chama o modelo_rodando; "
   "caso contrário monta o vetor reduzido e chama o modelo_parado. A decisão é feita a cada leitura, por uma regra determinística (if/else)."),
 P("Boa prática porque os regimes têm distribuições e significados físicos distintos: pressão de 7 bar é normal com o motor ligado e anômala com ele parado. Um modelo global teria de aprender essa interação sozinho, "
   "misturaria populações diferentes, sofreria com features indisponíveis em um dos estados (vazão = 0) e seria menos interpretável. Modelos especializados são mais precisos, mais simples de treinar, "
   "validar, monitorar (drift por regime) e versionar de forma independente (padrão 'mixture of experts' / gating)."),
 Paragraph("Questão 2 - Engenharia de recursos", H2),
 P("<b>a)</b> Multiplicar o valor instantâneo por fatores fixos (0,95; 0,1) não calcula média ou desvio de 7 dias: gera features sintéticas perfeitamente correlacionadas com o valor atual, que não existem no treino (onde foram calculadas de verdade), "
   "causando <b>training-serving skew</b>. O modelo perde a informação de tendência/degradação, ignora sazonalidade e eventos passados, fica mascarando anomalias (um pico isolado vira 'média' alta) e dá falsa segurança nas métricas de produção. "
   "Também não funciona para equipamentos recém-ligados e impede auditar a predição."),
 P("<b>b)</b> Calcular as agregações em uma camada de dados em streaming/feature store: ingestão via MQTT/IoT Hub/Kafka, processamento com janelas deslizantes (Spark Structured Streaming, Flink, Azure Stream Analytics) mantendo "
   "estado por equipamento, persistência em feature store (Feast, SageMaker/Databricks Feature Store) com store online (Redis/DynamoDB) para baixa latência e offline para treino, usando <b>a mesma definição de feature</b> nos dois lados, "
   "com tratamento de dados atrasados/fora de ordem (watermarks) e dados faltantes. O app consulta o vetor já agregado e só então chama o modelo."),
 Paragraph("Questão 3 - Latência e gargalos", H2),
 P("<b>a)</b> A linha simula a latência e o jitter da rede celular/LoRaWAN: o intervalo base é a periodicidade da telemetria e random.uniform(0, atraso_max) representa o atraso variável de transmissão (congestionamento, retransmissões, duty cycle do LoRaWAN, "
   "perda temporária de cobertura), fazendo com que os pacotes cheguem em intervalos irregulares."),
 P("<b>b)</b> O while com time.sleep() mantém o script em execução contínua na thread da sessão: os demais widgets só respondem após o fim da execução, botões ficam travados e interromper depende de gambiarras. "
   "Alternativas: <b>st.fragment(run_every=...)</b> (Streamlit >= 1.37), que reexecuta apenas um trecho da página periodicamente; <b>streamlit-autorefresh</b> (st_autorefresh) com st.rerun(); "
   "ou separar a recepção em thread/fila (consumidor MQTT/Kafka) escrevendo em st.session_state ou em banco, e a UI apenas lendo o último estado."),
 PageBreak(), Paragraph("Seção 2 - Código refatorado e comprovação (Questão 4)", H1),
 P("Alterações feitas (diff entre app_original.py e app_iot.py): histórico das 5 últimas leituras em st.session_state.historico, função registrar_leitura() e tabela st.dataframe logo abaixo dos cartões de status "
   "(Horário, Status de Operação, Pressão de Saída, Predição)."),
 txt(t5 + "diff_questao4.patch"),
 Paragraph("Print da aplicação rodando", H2), img(t5 + "print_app_rodando.png", 16),
 PageBreak(), Paragraph("Código completo (app_iot.py)", H2), code(t5 + "app_iot.py")])
print("ok")
