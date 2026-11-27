"""
Trabalho 05 - Arquitetura de Dados e Processos de ETL - LogiTech Global Solutions
Pipeline: [ERP CSV + CRM JSON + Câmbio CSV] -> limpeza/padronização -> Star Schema (DuckDB) -> consultas SQL.

Uso: python etl_logitech.py
"""
import json, logging, random, re, sys, unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
import duckdb
import pandas as pd

BASE = Path(__file__).resolve().parent
DADOS, EVID = BASE / "dados", BASE / "evidencias"
DB_PATH = BASE / "logitech_dw.duckdb"
DADOS.mkdir(exist_ok=True); EVID.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s",
                    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(EVID / "etl.log", "w", "utf-8")])
log = logging.getLogger("etl")

# =============================================================== 0. DADOS SINTÉTICOS
def gerar_fontes(seed=7, n_clientes=60, n_envios=600):
    """Gera as 3 fontes legadas com as anomalias descritas no enunciado."""
    rnd = random.Random(seed)
    nomes = ["José da Conceição", "Márcia Araújo", "João Gonçalves", "Cláudia Ângelo", "André Siqueira", "Luíza Pêra",
             "Fábio Müller", "Ítalo Bezerra", "Sônia Magalhães", "Tânia Côrtes", "Hélio Nogueira", "Vânia Ferreira"]
    estados = ["SP", "RJ", "MG", "RS", "PR", "BA", "SC", "PE"]
    cats = ["Gold", "Silver", "Bronze"]
    clientes = []
    for i in range(1, n_clientes + 1):
        nome = f"{rnd.choice(nomes)} {rnd.choice(['Silva', 'Souza', 'Pereira', 'Oliveira'])}"
        if rnd.random() < 0.3:                                   # acentuação corrompida (mojibake UTF-8 lido como Latin-1)
            nome = nome.encode("utf-8").decode("latin-1")
        if rnd.random() < 0.8:                                   # CPF (11 dígitos); resto CNPJ (14)
            d = "".join(rnd.choices("0123456789", k=11))
            doc = f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}" if rnd.random() < 0.5 else d
        else:
            d = "".join(rnd.choices("0123456789", k=14))
            doc = f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}" if rnd.random() < 0.5 else d
        chave = rnd.choice(["cliente_id", "cliente_id", "ClienteID", "id_cliente"])      # chaves sem padronização
        clientes.append({chave: f"CLI{i:04d}", "nome_completo": nome, "documento_cpf_cnpj": doc,
                         "regiao_estado": rnd.choice([e := rnd.choice(estados), e.lower(), f" {e} "]),   # caixa/espaços inconsistentes,
                         "categoria_conta": rnd.choice(cats)})
    (DADOS / "clientes_crm.json").write_text(json.dumps(clientes, ensure_ascii=False, indent=1), encoding="utf-8")

    status_opts = ["Entregue", "ENTREGUE", "entregue", "Em Trânsito", "EM TRANSITO", "em trânsito", "Cancelado", "CANCELADO", "cancelado"]
    pesos = [30, 12, 8, 14, 8, 5, 8, 3, 2]
    linhas = []
    ini = date(2025, 1, 1)
    for i in range(1, n_envios + 1):
        d = ini + timedelta(days=rnd.randint(0, 330))
        data_txt = d.strftime("%d/%m/%Y") if rnd.random() < 0.5 else d.strftime("%Y-%m-%d")
        cid = rnd.randint(1, n_clientes + 4)                       # 4 IDs órfãos (inexistentes no CRM)
        cid_txt = rnd.choice([f"CLI{cid:04d}", f"cli-{cid:04d}", f"CLI{cid:04d}"])
        frete = None if rnd.random() < 0.07 else round(rnd.lognormvariate(4.2, 0.6), 2)
        linhas.append([f"TX{i:05d}", data_txt, cid_txt, frete, rnd.choices(status_opts, pesos)[0]])
    for _ in range(25):                                           # duplicados por falha de rede
        linhas.append(list(rnd.choice(linhas)))
    linhas.append(["TX90001", "31/02/2025", "CLI0001", 50.0, "Entregue"])     # data impossível
    linhas.append(["TX90002", "ontem", "CLI0002", 70.0, "Entregue"])          # formato inválido
    rnd.shuffle(linhas)
    pd.DataFrame(linhas, columns=["ID_Transacao", "Data_Envio", "ID_Cliente", "Valor_Frete_USD", "Status_Entrega"]) \
        .to_csv(DADOS / "envios_brutos.csv", index=False)

    # 3ª fonte: tabela de câmbio USD->BRL (necessária para a consulta em BRL)
    taxa, cambio = 5.40, []
    for k in range(0, 365):
        taxa = max(4.9, min(5.9, taxa + rnd.uniform(-0.04, 0.04)))
        cambio.append([(ini + timedelta(days=k)).isoformat(), round(taxa, 4)])
    pd.DataFrame(cambio, columns=["data", "usd_brl"]).to_csv(DADOS / "cambio_usd_brl.csv", index=False)
    log.info("Fontes sintéticas geradas em %s", DADOS)

# =============================================================== 1. FUNÇÕES DE LIMPEZA
def remover_acentos(txt):
    """Remove acentos (NFKD) e padroniza em MAIÚSCULAS."""
    t = unicodedata.normalize("NFKD", str(txt))
    return "".join(c for c in t if not unicodedata.combining(c)).upper().strip()

def corrigir_mojibake(txt):
    """Repara 'JosÃ©' -> 'José' (UTF-8 interpretado como Latin-1); se não for o caso, mantém."""
    try:
        return str(txt).encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return str(txt)

def normalizar_nome(txt):
    return re.sub(r"\s+", " ", remover_acentos(corrigir_mojibake(txt)))

def limpar_documento(doc):
    """Só dígitos; 11 = CPF, 14 = CNPJ, outro tamanho = inválido."""
    d = re.sub(r"\D", "", str(doc))
    return (d, "CPF") if len(d) == 11 else (d, "CNPJ") if len(d) == 14 else (d, "INVALIDO")

def padronizar_data(txt):
    """Converte DD/MM/AAAA e AAAA-MM-DD para YYYY-MM-DD; levanta ValueError se impossível."""
    s = str(txt).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"data inválida: {txt!r}")

def padronizar_id_cliente(v):
    m = re.search(r"(\d+)", str(v))
    if not m: raise ValueError(f"ID de cliente inválido: {v!r}")
    return f"CLI{int(m.group(1)):04d}"

MAPA_STATUS = {"ENTREGUE": ("ENTREGUE", "Entregue"), "EM TRANSITO": ("EM_TRANSITO", "Em Trânsito"),
               "CANCELADO": ("CANCELADO", "Cancelado")}

# =============================================================== 2. EXTRAÇÃO (com tratamento de erros)
def extrair():
    try:
        erp = pd.read_csv(DADOS / "envios_brutos.csv", dtype=str)
        crm_raw = json.loads((DADOS / "clientes_crm.json").read_text(encoding="utf-8"))
        cambio = pd.read_csv(DADOS / "cambio_usd_brl.csv")
    except FileNotFoundError as e:
        log.error("Arquivo de origem não encontrado: %s", e); raise
    except json.JSONDecodeError as e:
        log.error("JSON do CRM malformado (linha %s): %s", e.lineno, e.msg); raise
    except pd.errors.ParserError as e:
        log.error("CSV malformado: %s", e); raise
    log.info("Extração OK | ERP: %d linhas | CRM: %d registros | câmbio: %d dias", len(erp), len(crm_raw), len(cambio))
    return erp, crm_raw, cambio

# =============================================================== 3. TRANSFORMAÇÃO
def transformar_clientes(crm_raw):
    regs = []
    for r in crm_raw:
        try:
            chave = next(k for k in r if k.lower().replace("_", "") in ("clienteid", "idcliente"))   # chaves sem padrão
            doc, tipo = limpar_documento(r.get("documento_cpf_cnpj", ""))
            regs.append(dict(nk_cliente=padronizar_id_cliente(r[chave]), nome_cliente=normalizar_nome(r["nome_completo"]),
                             documento=doc, tipo_documento=tipo, estado=remover_acentos(r["regiao_estado"]),
                             categoria_conta=remover_acentos(r["categoria_conta"]).title()))
        except (StopIteration, KeyError, ValueError) as e:
            log.warning("Cliente do CRM rejeitado (%s): %s", type(e).__name__, r)
    df = pd.DataFrame(regs).drop_duplicates("nk_cliente", keep="first")
    log.info("Clientes tratados: %d | documentos inválidos: %d", len(df), (df.tipo_documento == "INVALIDO").sum())
    return df

def transformar_envios(erp):
    n0 = len(erp)
    erp = erp.drop_duplicates()                                          # duplicados exatos (falha de rede)
    erp = erp.drop_duplicates("ID_Transacao", keep="first")             # mesmo ID => mantém o primeiro
    log.info("Duplicados removidos: %d (de %d)", n0 - len(erp), n0)
    ok, rejeitados = [], []
    for _, r in erp.iterrows():
        try:
            data = padronizar_data(r.Data_Envio)
            cid = padronizar_id_cliente(r.ID_Cliente)
            cod = remover_acentos(r.Status_Entrega)
            if cod not in MAPA_STATUS: raise ValueError(f"status desconhecido: {r.Status_Entrega!r}")
            frete = float(r.Valor_Frete_USD) if pd.notna(r.Valor_Frete_USD) else None
            ok.append(dict(nk_transacao=r.ID_Transacao, data_envio=data, nk_cliente=cid,
                           status_codigo=MAPA_STATUS[cod][0], status_desc=MAPA_STATUS[cod][1], frete_usd=frete))
        except (ValueError, TypeError) as e:
            rejeitados.append({**r.to_dict(), "motivo": str(e)}); log.warning("Registro rejeitado %s: %s", r.ID_Transacao, e)
    df = pd.DataFrame(ok)
    if rejeitados: pd.DataFrame(rejeitados).to_csv(EVID / "quarentena_rejeitados.csv", index=False)
    # Nulos no frete: cancelado => 0 (nada foi cobrado); demais => mediana do mesmo status (robusta a outliers)
    nulos = df.frete_usd.isna().sum()
    med = df[df.status_codigo != "CANCELADO"].groupby("status_codigo").frete_usd.median()
    df.loc[df.frete_usd.isna() & (df.status_codigo == "CANCELADO"), "frete_usd"] = 0.0
    df["frete_usd"] = df.frete_usd.fillna(df.status_codigo.map(med)).fillna(df.frete_usd.median()).round(2)
    log.info("Nulos de frete tratados: %d | rejeitados (quarentena): %d | envios válidos: %d", nulos, len(rejeitados), len(df))
    return df

# =============================================================== 4. CARGA (Star Schema)
def carregar(clientes, envios, cambio):
    try:
        con = duckdb.connect(str(DB_PATH))
    except duckdb.Error as e:
        log.error("Falha de conexão com o banco: %s", e); raise
    try:
        con.execute("BEGIN")
        for t in ["Fato_Envios", "Dim_Cliente", "Dim_Tempo", "Dim_Status"]:    # idempotência: recria tudo a cada execução
            con.execute(f"DROP TABLE IF EXISTS {t}")
        con.execute("""
            CREATE TABLE Dim_Cliente (sk_cliente INTEGER PRIMARY KEY, nk_cliente VARCHAR, nome_cliente VARCHAR,
                documento VARCHAR, tipo_documento VARCHAR, estado VARCHAR, categoria_conta VARCHAR);
            CREATE TABLE Dim_Tempo (sk_tempo INTEGER PRIMARY KEY, data DATE, ano INTEGER, mes INTEGER, nome_mes VARCHAR,
                trimestre INTEGER, dia_semana VARCHAR);
            CREATE TABLE Dim_Status (sk_status INTEGER PRIMARY KEY, status_codigo VARCHAR, status_descricao VARCHAR);
            CREATE TABLE Fato_Envios (nk_transacao VARCHAR PRIMARY KEY,
                sk_cliente INTEGER REFERENCES Dim_Cliente(sk_cliente), sk_tempo INTEGER REFERENCES Dim_Tempo(sk_tempo),
                sk_status INTEGER REFERENCES Dim_Status(sk_status),
                valor_frete_usd DECIMAL(12,2), taxa_cambio DECIMAL(8,4), valor_frete_brl DECIMAL(14,2));""")
        # Dim_Cliente: sk 0 = membro "desconhecido" para IDs órfãos
        dc = clientes.reset_index(drop=True).copy(); dc.insert(0, "sk_cliente", dc.index + 1)
        desconhecido = pd.DataFrame([dict(sk_cliente=0, nk_cliente="DESCONHECIDO", nome_cliente="CLIENTE NAO CADASTRADO",
                                          documento="", tipo_documento="INVALIDO", estado="NA", categoria_conta="Nenhuma")])
        dc = pd.concat([desconhecido, dc], ignore_index=True)
        con.register("dc", dc); con.execute("INSERT INTO Dim_Cliente SELECT * FROM dc")
        # Dim_Status
        ds = pd.DataFrame([(i + 1, c, d) for i, (c, d) in enumerate(MAPA_STATUS.values())],
                          columns=["sk_status", "status_codigo", "status_descricao"])
        con.register("ds", ds); con.execute("INSERT INTO Dim_Status SELECT * FROM ds")
        # Dim_Tempo: calendário completo do intervalo observado
        datas = pd.date_range(envios.data_envio.min(), envios.data_envio.max(), freq="D")
        con.register("dt_", pd.DataFrame({"data": datas}))
        con.execute("""INSERT INTO Dim_Tempo SELECT CAST(strftime(data, '%Y%m%d') AS INTEGER), data, year(data), month(data),
                       monthname(data), quarter(data), dayname(data) FROM dt_""")
        # Fato: câmbio do dia (ffill para dias sem cotação)
        cb = cambio.assign(data=pd.to_datetime(cambio.data)).set_index("data").usd_brl.reindex(datas).ffill().bfill()
        f = envios.copy(); f["data_envio"] = pd.to_datetime(f.data_envio)
        f["taxa_cambio"] = f.data_envio.map(cb).round(4)
        f["valor_frete_brl"] = (f.frete_usd * f.taxa_cambio).round(2)
        f["sk_tempo"] = f.data_envio.dt.strftime("%Y%m%d").astype(int)
        f = f.rename(columns={"frete_usd": "valor_frete_usd"})
        con.register("f", f)
        con.execute("""INSERT INTO Fato_Envios
            SELECT f.nk_transacao, COALESCE(c.sk_cliente, 0), f.sk_tempo, s.sk_status,
                   f.valor_frete_usd, f.taxa_cambio, f.valor_frete_brl
            FROM f LEFT JOIN Dim_Cliente c ON c.nk_cliente = f.nk_cliente
                   JOIN Dim_Status s ON s.status_codigo = f.status_codigo""")
        con.execute("COMMIT")
        n = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ["Dim_Cliente", "Dim_Tempo", "Dim_Status", "Fato_Envios"]}
        orf = con.execute("SELECT COUNT(*) FROM Fato_Envios WHERE sk_cliente = 0").fetchone()[0]
        log.info("Carga OK | linhas: %s | envios com cliente órfão (sk=0): %d", n, orf)
        return con
    except Exception as e:
        con.execute("ROLLBACK"); log.error("Falha na carga, ROLLBACK executado: %s", e); raise

# =============================================================== 5. VALIDAÇÃO (SQL analítico)
Q1 = """SELECT c.estado, COUNT(*) AS qtd_envios, ROUND(SUM(f.valor_frete_brl), 2) AS total_frete_brl
FROM Fato_Envios f JOIN Dim_Cliente c ON c.sk_cliente = f.sk_cliente
GROUP BY c.estado ORDER BY total_frete_brl DESC"""
Q2 = """SELECT strftime(t.data, '%Y-%m') AS mes,
       ROUND(100.0 * SUM((s.status_codigo = 'ENTREGUE')::INT)   / COUNT(*), 1) AS pct_entregue,
       ROUND(100.0 * SUM((s.status_codigo = 'EM_TRANSITO')::INT) / COUNT(*), 1) AS pct_em_transito,
       ROUND(100.0 * SUM((s.status_codigo = 'CANCELADO')::INT)  / COUNT(*), 1) AS pct_cancelado,
       COUNT(*) AS total_envios
FROM Fato_Envios f JOIN Dim_Tempo t ON t.sk_tempo = f.sk_tempo JOIN Dim_Status s ON s.sk_status = f.sk_status
GROUP BY 1 ORDER BY 1"""

def validar(con):
    out = []
    for nome, q in [("Consulta 1 - Total faturado em fretes (BRL) por estado do cliente", Q1),
                    ("Consulta 2 - % de status de entrega por mês", Q2)]:
        df = con.execute(q).fetchdf()
        txt = f"\n=== {nome} ===\n{q}\n\n{df.to_string(index=False)}"
        log.info(txt); out.append(txt)
    (EVID / "consultas.txt").write_text("\n".join(out), encoding="utf-8")

def main():
    try:
        gerar_fontes()
        erp, crm, cambio = extrair()
        con = carregar(transformar_clientes(crm), transformar_envios(erp), cambio)
        validar(con); con.close()
        log.info("PIPELINE CONCLUÍDO COM SUCESSO")
    except Exception as e:
        log.critical("PIPELINE ABORTADO: %s: %s", type(e).__name__, e); sys.exit(1)

if __name__ == "__main__":
    main()
