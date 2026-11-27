"""Gera relatorios/07_etl_logitech.pdf e relatorios/08_simulado.pdf"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Preformatted, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as I
D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", D + "DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVB", D + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVM", D + "DejaVuSansMono.ttf")); pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB")
B = ParagraphStyle("B", fontName="DV", fontSize=9.5, leading=14, spaceAfter=6)
SM = ParagraphStyle("SM", fontName="DV", fontSize=8, leading=10.5)
H1 = ParagraphStyle("H1", fontName="DVB", fontSize=15, leading=19, spaceAfter=8, spaceBefore=6, textColor=colors.HexColor("#0b3d91"))
H2 = ParagraphStyle("H2", fontName="DVB", fontSize=11.5, leading=15, spaceAfter=5, spaceBefore=8)
C = ParagraphStyle("C", fontName="DVM", fontSize=6.6, leading=8.2, backColor=colors.HexColor("#f3f4f6"), borderPadding=4, spaceAfter=8)
NOME = "Bernardo Weber da Silva (Matrícula 2208216)"
P = lambda t: Paragraph(t, B)
def code(p): return Preformatted(open(p, encoding="utf-8").read(), C)
def img(p, w=17):
    iw, ih = I.open(p).size; return Image(p, width=w*cm, height=w*cm*ih/iw)
def tabela(rows, widths):
    rows = [[Paragraph(str(c), SM) for c in r] for r in rows]
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe7f7")), ("GRID", (0, 0), (-1, -1), .4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t
def capa(titulo, extra=""):
    return [Spacer(1, 3*cm), Paragraph("UniSENAI", ParagraphStyle("x", fontName="DVB", fontSize=26, alignment=1, textColor=colors.HexColor("#0b3d91"))),
            Spacer(1, 1.5*cm), Paragraph(titulo, ParagraphStyle("t", fontName="DVB", fontSize=18, leading=24, alignment=1)), Spacer(1, 1.5*cm),
            Paragraph(f"Unidade Curricular: Engenharia de Dados e MLOps<br/>Prof. MSc. Hugo Menezes Barra<br/><br/>Aluno: {NOME}{extra}<br/>Data: 27/11/2026",
                      ParagraphStyle("c", fontName="DV", fontSize=12, leading=20, alignment=1)), PageBreak()]
def build(nome, story):
    SimpleDocTemplate(f"relatorios/{nome}", pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm).build(story)

# ============================================================ 07 - ETL
e = "07_etl_logitech/"
dic = [["Fonte", "Anomalia", "Regra aplicada", "Justificativa"],
 ["ERP", "Datas em DD/MM/AAAA e AAAA-MM-DD", "padronizar_data() tenta cada formato e grava YYYY-MM-DD", "Formato único permite join com Dim_Tempo e ordenação correta"],
 ["ERP", "Datas impossíveis (31/02) ou texto ('ontem')", "ValueError capturado; registro vai para quarentena_rejeitados.csv", "Não inventar data; manter rastreabilidade do que foi rejeitado"],
 ["ERP", "Registros duplicados (rede)", "drop_duplicates() e depois por ID_Transacao (mantém o 1º)", "A transação é única; duplicata inflaria o faturamento"],
 ["ERP", "Frete nulo", "CANCELADO: 0,00. Demais: mediana do frete do mesmo status", "Envio cancelado não gera cobrança; a mediana é robusta a outliers (frete tem cauda longa)"],
 ["ERP", "Status em caixa alta/baixa e com acento", "remover_acentos() + MAIÚSCULAS + mapa para código e descrição (Dim_Status)", "Evita contar 'Entregue' e 'ENTREGUE' como status diferentes"],
 ["ERP", "ID_Cliente em formatos diferentes (CLI0001, cli-0001)", "Regex extrai o número e remonta CLI####", "Chave natural única para ligar ERP e CRM"],
 ["ERP", "Cliente inexistente no CRM", "Membro 'desconhecido' (sk_cliente = 0) em Dim_Cliente", "Não perder faturamento no join; fica visível como estado NA"],
 ["CRM", "Acentuação corrompida (JosÃ©)", "corrigir_mojibake(): encode latin-1 e decode utf-8", "Restaura o texto original antes de normalizar"],
 ["CRM", "Acentos e caixa diferentes", "NFKD sem marcas combinantes, MAIÚSCULAS, espaços colapsados", "Nome comparável e consistente"],
 ["CRM", "CPF/CNPJ com e sem máscara", "re.sub(r'\\D','') + tipo por tamanho (11 CPF, 14 CNPJ, outro INVALIDO)", "Documento único em formato numérico; tamanho inválido fica sinalizado"],
 ["CRM", "Chaves JSON sem padrão (cliente_id, ClienteID, id_cliente)", "Detecta a chave ignorando caixa e underscore", "Ingestão resiliente a variações do schema da API"],
 ["Câmbio", "Frete em USD, relatório em BRL", "Taxa USD/BRL do dia (ffill nos dias sem cotação) -> valor_frete_brl na Fato", "A consulta 1 exige BRL; a taxa fica guardada para auditoria"]]
ex = open(e + "evidencias/execucao_console.txt", encoding="utf-8").read()
import textwrap
log_part = "\n".join(("\n    ".join(l[i:i+120] for i in range(0, max(len(l),1), 120))) for l in ex.split("=== Consulta 1")[0].splitlines())
build("07_etl_logitech.pdf", capa("Trabalho de Arquitetura e Processos de ETL<br/>LogiTech Global Solutions") + [
 Paragraph("1. Identificação e Contexto", H1),
 P(f"<b>Integrante:</b> {NOME}. <b>Projeto:</b> Data Warehouse e pipeline ETL da LogiTech Global Solutions."),
 P("A LogiTech tinha relatórios gerenciais inconsistentes porque três sistemas legados guardavam dados em formatos diferentes e com falhas: o ERP (CSV de envios) com datas mistas, duplicados, fretes nulos e status em caixas diferentes; "
   "o CRM (JSON de clientes) com acentos corrompidos, CPF/CNPJ com e sem máscara e chaves fora de padrão; e uma terceira fonte de câmbio USD/BRL (criada por mim, pois o enunciado cobra o faturamento em BRL e fala em três sistemas, mas só descreve dois). "
   "O pipeline em Python integra, limpa e carrega essas fontes em um Star Schema, de onde saem relatórios confiáveis. Os dados são sintéticos, gerados pelo próprio script."),
 Paragraph("2. Arquitetura e Star Schema", H1), img(e + "evidencias/diagrama_pipeline.png"), Spacer(1, 6), img(e + "evidencias/diagrama_star_schema.png", 16),
 tabela([["Tabela", "Colunas (PK / FK / tipos)"],
   ["Fato_Envios", "nk_transacao VARCHAR (PK), sk_cliente INT (FK), sk_tempo INT (FK), sk_status INT (FK), valor_frete_usd DECIMAL(12,2), taxa_cambio DECIMAL(8,4), valor_frete_brl DECIMAL(14,2). Grão: 1 linha por envio."],
   ["Dim_Cliente", "sk_cliente INT (PK, surrogate; 0 = desconhecido), nk_cliente VARCHAR, nome_cliente, documento, tipo_documento, estado, categoria_conta"],
   ["Dim_Tempo", "sk_tempo INT (PK, YYYYMMDD), data DATE, ano, mes, nome_mes, trimestre, dia_semana"],
   ["Dim_Status", "sk_status INT (PK), status_codigo (ENTREGUE, EM_TRANSITO, CANCELADO), status_descricao"]], [3*cm, 14*cm]),
 PageBreak(), Paragraph("3. Código Fonte Desenvolvido (etl_logitech.py)", H1),
 P("Organizado em funções: gerar_fontes, funções de limpeza, extrair, transformar_clientes, transformar_envios, carregar, validar e main. Estrutura defensiva com try/except: FileNotFoundError, JSONDecodeError, ParserError, "
   "falha de conexão com o banco (duckdb.Error), erros por registro (ValueError, vão para quarentena) e ROLLBACK da transação de carga em caso de falha. A carga recria as tabelas a cada execução (idempotente)."),
 code(e + "etl_logitech.py"), PageBreak(),
 Paragraph("4. Dicionário de Transformações", H1), tabela(dic, [1.6*cm, 4.2*cm, 5.6*cm, 5.6*cm]), PageBreak(),
 Paragraph("5. Evidências e Testes", H1),
 P("Execução real do script (log completo salvo em evidencias/etl.log). Foram removidas 25 duplicatas, tratados 44 nulos de frete e 2 registros inválidos foram para quarentena."),
 Preformatted(log_part.replace("\t", " "), C),
 P("Consultas de validação executadas na base final (saída gravada em evidencias/consultas.txt):"),
 Preformatted(open(e + "evidencias/consultas.txt", encoding="utf-8").read(), C),
 P("Leitura: a consulta 1 mostra que SC e RS concentram o maior faturamento de frete; a linha NA reúne os envios de clientes que não existem no CRM (40 envios), um ponto de qualidade a corrigir na origem. "
   "Na consulta 2, as três porcentagens somam 100% em cada mês. Os prints pedidos no enunciado foram substituídos por saídas reais de terminal reproduzidas acima; se o professor exigir imagem, rode "
   "<font name='DVM'>python etl_logitech.py</font> e tire o print do terminal.")])

# ============================================================ 08 - SIMULADO
gab = [("1", "B", "A engenharia de dados moderna troca o armazenamento estático de auditoria por infraestrutura ativa, em tempo real, que alimenta modelos preditivos."),
 ("2", "C", "A 'crise de ML' é o modelo que fica preso no notebook por falta de automação, reprodutibilidade e governança; MLOps aplica CI/CD, monitoramento e infraestrutura automatizada."),
 ("3", "B", "OLTP é otimizado para escrita e transações rápidas; consultas analíticas pesadas vão para um ambiente OLAP/Data Warehouse separado."),
 ("4", "C", "No Star Schema a Fato fica no centro (métricas numéricas e chaves estrangeiras) e as Dimensões nas pontas (quem, onde, quando)."),
 ("5", "B", "A Surrogate Key dá performance de junção, desacopla o DW do sistema de origem e permite guardar histórico de alterações."),
 ("6", "B", "Quanto mais atômico o dado, maior a flexibilidade de agrupar de qualquer forma depois, sem perda de informação."),
 ("7", "D", "Normal vs. 3 tipos de falha é classificação multiclasse; mais classes aumentam custo computacional e tempo de inferência."),
 ("8", "C", "O SMOTE cria exemplos sintéticos da classe minoritária interpolando entre vizinhos próximos (k-NN), em vez de só duplicar."),
 ("9", "B", "Calcular média/padronização no dataset inteiro antes do split é data leakage; isole o teste antes do pré-processamento (fit só no treino)."),
 ("10", "B", "Com 0,5% de falhas, um modelo que diz 'normal' sempre acerta 99,5% e não detecta nenhuma falha (chutador preguiçoso)."),
 ("11", "C", "Falha oculta é catastrófica: prioriza-se Recall (minimizar FN); o custo do FP é a checagem de alarme falso e a fadiga de alarme."),
 ("12", "C", "Quando o FN custa mais, usa-se F-beta com beta > 1 (F2), que pesa mais o Recall."),
 ("13", "B", "A AUC-ROC mede a capacidade de separar as classes em todos os limiares, independente do threshold escolhido."),
 ("14", "B", "Pilares: modelagem/armazenamento, ingestão/pipelines, governança/qualidade, segurança/conformidade, escalabilidade/desempenho e democratização/consumo."),
 ("15", "C", "Dados crus sem regra de negócio é a camada Bronze (Raw/Staging): guarda o histórico cru para auditoria e reprocessamento."),
 ("16", "B", "Formato colunar guarda por coluna: a consulta lê só as colunas pedidas, e a compressão reduz o I/O."),
 ("17", "C", "O dbt define documentação, testes de qualidade e linhagem como código versionado."),
 ("18", "B", "No ELT os dados brutos são carregados no DW/Data Lake e transformados dentro dele, usando seu poder computacional."),
 ("19", "B", "Idempotente: executar 1 ou 100 vezes produz o mesmo resultado, sem duplicar nem corromper registros."),
 ("20", "B", "O particionamento (ex.: ano/mes/dia) separa fisicamente os dados e permite ler só o diretório necessário (partition pruning)."),
 ("21", "B", "Spark (processamento distribuído), Airflow (orquestração) e dbt (transformação SQL no DW)."),
 ("22", "B", "Os 3 pilares citados: Freshness, Volume e Schema; a mudança do nome da coluna seria pega pelo pilar Schema."),
 ("23", "B", "Séries temporais têm dependência temporal e autocorrelação, violando a independência exigida pela regressão tradicional (e embaralhar quebra a ordem)."),
 ("24", "B", "p = ordem autorregressiva (AR), d = grau de diferenciação (I), q = ordem da média móvel (MA)."),
 ("25", "B", "O SARIMA acrescenta termos sazonais (P, D, Q)s para ciclos recorrentes, como o pico das 19h e o verão."),
 ("26", "A", "Estacionária: média e variância constantes no tempo; havendo tendência, aplica-se a diferenciação Y'(t) = Y(t) - Y(t-1)."),
 ("27", "C", "100% no treino e 62% no teste é overfitting; limite max_depth e aplique poda (pruning)."),
 ("28", "B", "Random Forest: bootstrap (amostragem de linhas com reposição) e subconjunto aleatório de features em cada nó."),
 ("29", "B", "A learning rate escala a contribuição de cada árvore, corrigindo os resíduos aos poucos e evitando overfitting."),
 ("30", "B", "LightGBM: discretização em histogramas (bins) e crescimento leaf-wise.")]
disc = [
 ("1. Arquitetura de Dados e Pipeline", [
  "<b>Fluxo:</b> sensores de vibração/temperatura nos robôs -> gateway na planta -> broker de mensageria (MQTT/Kafka) -> ingestão em streaming e em lote -> Data Lake em camadas (Medalhão) -> Feature Store -> serviço de inferência -> alertas e dashboards. "
  "Isso substitui os CSVs locais, que não escalam, não têm governança e não geram alerta em tempo real.",
  "<b>Bronze (Raw/Staging):</b> guarda o dado exatamente como chegou (leituras brutas, com timestamp de ingestão), sem regra de negócio, para auditoria e reprocessamento se algo falhar. Formato: Parquet (ou Delta) com a mensagem original preservada.",
  "<b>Prata (Silver):</b> dado limpo e confiável: deduplicação, tratamento de nulos e outliers, padronização de unidades e tipos, sincronização de relógios entre sensores, junção com cadastro do robô e histórico de manutenção. Também em Parquet, particionado por data e robô.",
  "<b>Ouro (Gold):</b> dado pronto para consumo: features agregadas por janela (médias, desvios, máximos de 1h/12h/7d, taxas de variação), tabelas de fatos e dimensões para BI e a tabela de treino do modelo.",
  "<b>Formatos:</b> CSV é texto, sem schema, sem compressão e lê o arquivo inteiro. Parquet é colunar e comprimido (Snappy): a consulta lê só as colunas necessárias, o que reduz I/O e custo (no exemplo da prova, 5 GB viraram 850 MB). "
  "<b>Estratégia de ingestão:</b> streaming para alertas de baixa latência e micro-lotes/lote para histórico; padrão ELT, carregando o bruto primeiro e transformando dentro do DW/Lakehouse."]),
 ("2. Diagnóstico da falha e métricas", [
  "<b>Por que 99,2% de acurácia falhou:</b> as quebras são eventos raríssimos (dados desbalanceados). Se só 0,8% das horas são de falha, um modelo que responde sempre 'normal' tem 99,2% de acurácia e nunca emite alerta: é o 'chutador preguiçoso'. A acurácia é dominada pela classe majoritária e esconde que o Recall da classe falha é zero.",
  "<b>Métrica prioritária: Recall.</b> Falso Negativo (falha não detectada) custou R$ 4,5 milhões e 36 horas de parada. Falso Positivo é o envio de um técnico para inspecionar um alarme falso, com custo pequeno (horas de técnico, eventual parada curta) e o risco de fadiga de alarme. "
  "Como o FN custa ordens de grandeza a mais, deve-se maximizar o Recall, controlando a Precisão para não gerar alarmes demais. Na prática: usar F2-Score (beta > 1) ou, melhor, minimizar custo esperado = FN x custo_FN + FP x custo_FP, ajustando o threshold de decisão; avaliar também PR-AUC e AUC-ROC. "
  "Tratar o desbalanceamento com class weights ou SMOTE (somente no treino, para evitar data leakage) e validar com divisão temporal."]),
 ("3. Qualidade, Governança e Operacionalização", [
  "<b>Idempotência:</b> se o orquestrador (Airflow) reexecutar a carga das 03:00 três vezes, o resultado deve ser o mesmo. Isso se obtém com chaves naturais únicas e MERGE/upsert, ou sobrescrevendo a partição do dia (INSERT OVERWRITE), nunca com INSERT cego; pipelines determinísticos e com checkpoints.",
  "<b>Particionamento:</b> particionar o Data Lake por data (ano=/mes=/dia=) e por robô/linha. Consultas de um dia leem só aquela pasta (partition pruning) em vez de fazer full table scan em terabytes; também facilita reprocessar e aplicar retenção por partição.",
  "<b>Observabilidade (3 pilares):</b> <b>Freshness</b> (os dados estão atualizados? alerta se um sensor ou a tabela parar de chegar); <b>Volume</b> (a quantidade de leituras por hora está na faixa esperada? queda súbita indica sensor ou gateway fora); <b>Schema</b> (mudança de nome/tipo de coluna, como no caso do dashboard zerado, é detectada antes de quebrar o consumo). "
  "Somar testes de qualidade (nulos, faixas físicas válidas, unicidade) com dbt/Great Expectations como quality gates, linhagem de dados e controle de acesso (LGPD)."]),
 ("4. Família de algoritmos e cultura MLOps", [
  "<b>Algoritmo:</b> para dados tabulares de sensores, modelos de árvores com boosting (XGBoost ou LightGBM) são o melhor equilíbrio: lidam bem com não linearidades e interações entre vibração e temperatura, exigem pouco pré-processamento, treinam rápido em dados grandes, suportam desbalanceamento (scale_pos_weight) e oferecem importância de variáveis para explicar alertas à operação. "
  "Recomendo LightGBM pela velocidade (histogramas e crescimento leaf-wise), com Random Forest como baseline robusto. Modelos simples (regressão logística) não capturam o comportamento de degradação; redes profundas exigem mais dados, são caras e menos explicáveis, e em tabular raramente superam o boosting.",
  "<b>MLOps, para não 'morrer no Jupyter':</b> código versionado em Git; <b>CI/CD</b> que roda testes, treina e valida o modelo automaticamente e o empacota (container) para deploy; registro de modelos e experimentos (MLflow); <b>quality gates</b> que bloqueiam a promoção se o Recall ficar abaixo do mínimo ou o custo esperado piorar; implantação gradual (canário/shadow); "
  "<b>monitoramento de Data Drift</b> (KS-test e Qui-Quadrado entre treino e produção) e de desempenho com alertas, e gatilho de retreinamento automático quando houver drift ou queda de Recall; feature store para usar as mesmas features no treino e na inferência (evita training-serving skew); "
  "e logs/auditoria para reprodutibilidade e governança."])]
story = capa("Simulado de Engenharia de Dados e MLOps<br/>Gabarito comentado e resolução do case")
story += [Paragraph("Seção A - Múltipla escolha (gabarito)", H1),
          tabela([["Q", "Resp.", "Justificativa"]] + [[q, f"<b>{a}</b>", j] for q, a, j in gab], [1*cm, 1.3*cm, 14.7*cm]),
          PageBreak(), Paragraph("Seção B - Case: parecer técnico (braços robóticos de soldagem)", H1)]
for t, ps in disc:
    story.append(Paragraph(t, H2)); story += [P(x) for x in ps]
build("08_simulado.pdf", story)

# markdown do simulado (consulta rápida)
md = ["# Simulado - Gabarito\n", "| Q | Resp. |", "|---|---|"] + [f"| {q} | {a} |" for q, a, _ in gab]
md += ["", "Gabarito comentado e resolução do case no PDF `relatorios/08_simulado.pdf`."]
open("08_simulado/gabarito.md", "w", encoding="utf-8").write("\n".join(md))
print("ok")
