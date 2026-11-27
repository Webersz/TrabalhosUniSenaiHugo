"""
Trabalho Prático: Modelagem Dimensional & Engenharia de Dados com DuckDB
Tech LTDA - OLTP (3FN) -> Star Schema (Kimball) -> SQL OLAP -> Excel

Pipeline: [1] cria OLTP  ->  [2] evolui OLTP  ->  [3] ETL Star Schema
          ->  [4] consultas OLAP  ->  [5] exporta data_warehouse_v2.xlsx
"""
import duckdb
import pandas as pd

con = duckdb.connect("tech_ltda.duckdb")

# ============================================================================
# ETAPA 0 - OLTP base (o protótipo construído em sala de aula)
# ============================================================================
con.execute("""
DROP TABLE IF EXISTS oltp_pedidos; DROP TABLE IF EXISTS oltp_vendedores;
DROP TABLE IF EXISTS oltp_produtos; DROP TABLE IF EXISTS oltp_clientes;

CREATE TABLE oltp_clientes (
    cliente_id INTEGER PRIMARY KEY, nome_cliente VARCHAR NOT NULL,
    cidade VARCHAR, estado VARCHAR);
CREATE TABLE oltp_produtos (
    produto_id INTEGER PRIMARY KEY, nome_produto VARCHAR NOT NULL,
    categoria VARCHAR, preco_unitario DECIMAL(10,2) NOT NULL);
CREATE TABLE oltp_pedidos (
    pedido_id INTEGER PRIMARY KEY,
    cliente_id INTEGER REFERENCES oltp_clientes(cliente_id),
    produto_id INTEGER REFERENCES oltp_produtos(produto_id),
    data_pedido DATE NOT NULL, quantidade INTEGER NOT NULL,
    valor_pago DECIMAL(10,2) NOT NULL);

INSERT INTO oltp_clientes VALUES
 (1,'Ana Souza','São Paulo','SP'),(2,'Bruno Lima','Curitiba','PR'),
 (3,'Carla Mendes','Rio de Janeiro','RJ'),(4,'Diego Rocha','Porto Alegre','RS'),
 (5,'Elisa Prado','Belo Horizonte','MG');
INSERT INTO oltp_produtos VALUES
 (1,'Notebook Pro 15','Informática',5000.00),(2,'Mouse Sem Fio','Periféricos',80.00),
 (3,'Teclado Mecânico','Periféricos',350.00),(4,'Monitor 27"','Informática',1500.00),
 (5,'Headset Gamer','Áudio',420.00);
INSERT INTO oltp_pedidos VALUES
 (1,1,1,'2025-01-10',1,5000.00),(2,2,2,'2025-01-15',3,240.00),
 (3,3,3,'2025-02-03',2,700.00),(4,4,4,'2025-02-20',1,1500.00),
 (5,5,5,'2025-03-05',2,840.00),(6,1,2,'2025-03-18',5,400.00),
 (7,2,1,'2025-04-02',2,9800.00),(8,3,4,'2025-04-22',1,1500.00),
 (9,4,5,'2025-05-11',1,420.00),(10,5,3,'2025-05-30',3,1050.00),
 (11,1,4,'2025-06-14',2,2900.00),(12,3,1,'2025-06-25',1,5000.00);
""")

# ============================================================================
# ETAPA 1 - Evolução do OLTP (3FN)
# ============================================================================
# 1.1 Nova tabela de vendedores (mínimo 2)
con.execute("""
CREATE TABLE oltp_vendedores (
    vendedor_id INTEGER PRIMARY KEY, nome_vendedor VARCHAR NOT NULL, regiao VARCHAR NOT NULL);
INSERT INTO oltp_vendedores VALUES
 (1,'Marcos Oliveira','Sudeste'),(2,'Patrícia Gomes','Sul'),(3,'Rafael Duarte','Nordeste');
""")

# 1.3 custo_unitario em produtos (custo < preço)
con.execute("ALTER TABLE oltp_produtos ADD COLUMN custo_unitario DECIMAL(10,2)")
con.execute("""
UPDATE oltp_produtos SET custo_unitario = CASE produto_id
  WHEN 1 THEN 3500.00 WHEN 2 THEN 45.00 WHEN 3 THEN 210.00
  WHEN 4 THEN 1000.00 WHEN 5 THEN 250.00 END""")

# 1.2 vendedor_id (FK) + forma_pagamento em pedidos.
# DuckDB não permite ADD CONSTRAINT FOREIGN KEY via ALTER; então adicionamos as
# colunas, populamos e recriamos a tabela com a FK declarada (padrão de migração).
con.execute("ALTER TABLE oltp_pedidos ADD COLUMN vendedor_id INTEGER")
con.execute("ALTER TABLE oltp_pedidos ADD COLUMN forma_pagamento VARCHAR")
con.execute("""
UPDATE oltp_pedidos SET
  vendedor_id = CASE pedido_id WHEN 1 THEN 1 WHEN 2 THEN 2 WHEN 3 THEN 1 WHEN 4 THEN 3
     WHEN 5 THEN 2 WHEN 6 THEN 1 WHEN 7 THEN 3 WHEN 8 THEN 2 WHEN 9 THEN 1
     WHEN 10 THEN 3 WHEN 11 THEN 2 WHEN 12 THEN 1 END,
  forma_pagamento = CASE pedido_id WHEN 1 THEN 'Cartão de Crédito' WHEN 2 THEN 'PIX'
     WHEN 3 THEN 'Boleto' WHEN 4 THEN 'Cartão de Crédito' WHEN 5 THEN 'PIX'
     WHEN 6 THEN 'PIX' WHEN 7 THEN 'Cartão de Crédito' WHEN 8 THEN 'Boleto'
     WHEN 9 THEN 'PIX' WHEN 10 THEN 'Boleto' WHEN 11 THEN 'Cartão de Crédito'
     WHEN 12 THEN 'Cartão de Crédito' END""")
con.execute("""
CREATE TABLE oltp_pedidos_novo (
    pedido_id INTEGER PRIMARY KEY,
    cliente_id INTEGER REFERENCES oltp_clientes(cliente_id),
    produto_id INTEGER REFERENCES oltp_produtos(produto_id),
    vendedor_id INTEGER NOT NULL REFERENCES oltp_vendedores(vendedor_id),
    data_pedido DATE NOT NULL, quantidade INTEGER NOT NULL,
    valor_pago DECIMAL(10,2) NOT NULL,
    forma_pagamento VARCHAR NOT NULL
        CHECK (forma_pagamento IN ('PIX','Cartão de Crédito','Boleto')));
INSERT INTO oltp_pedidos_novo
  SELECT pedido_id, cliente_id, produto_id, vendedor_id, data_pedido, quantidade,
         valor_pago, forma_pagamento FROM oltp_pedidos;
DROP TABLE oltp_pedidos;
ALTER TABLE oltp_pedidos_novo RENAME TO oltp_pedidos;
""")

# ============================================================================
# ETAPA 2 - ETL / Star Schema (Surrogate Keys + Natural Keys)
# ============================================================================
con.execute("""
DROP TABLE IF EXISTS fato_vendas; DROP TABLE IF EXISTS dim_cliente;
DROP TABLE IF EXISTS dim_produto; DROP TABLE IF EXISTS dim_vendedor;
DROP TABLE IF EXISTS dim_pagamento; DROP TABLE IF EXISTS dim_tempo;
DROP SEQUENCE IF EXISTS seq_cli; DROP SEQUENCE IF EXISTS seq_prod;
DROP SEQUENCE IF EXISTS seq_vend; DROP SEQUENCE IF EXISTS seq_pag;
DROP SEQUENCE IF EXISTS seq_tempo;
CREATE SEQUENCE seq_cli START 1; CREATE SEQUENCE seq_prod START 1;
CREATE SEQUENCE seq_vend START 1; CREATE SEQUENCE seq_pag START 1;
CREATE SEQUENCE seq_tempo START 1;

-- dim_cliente
CREATE TABLE dim_cliente AS
SELECT nextval('seq_cli') AS sk_cliente, cliente_id AS nk_cliente,
       nome_cliente, cidade, estado
FROM (SELECT * FROM oltp_clientes ORDER BY cliente_id);

-- dim_produto
CREATE TABLE dim_produto AS
SELECT nextval('seq_prod') AS sk_produto, produto_id AS nk_produto,
       nome_produto, categoria, preco_unitario, custo_unitario
FROM (SELECT * FROM oltp_produtos ORDER BY produto_id);

-- 2.1 dim_vendedor
CREATE TABLE dim_vendedor AS
SELECT nextval('seq_vend') AS sk_vendedor, vendedor_id AS nk_vendedor,
       nome_vendedor, regiao
FROM (SELECT * FROM oltp_vendedores ORDER BY vendedor_id);

-- 2.2 dim_pagamento
CREATE TABLE dim_pagamento AS
SELECT nextval('seq_pag') AS sk_pagamento, forma_pagamento
FROM (SELECT DISTINCT forma_pagamento FROM oltp_pedidos ORDER BY forma_pagamento);

-- dim_tempo
CREATE TABLE dim_tempo AS
SELECT nextval('seq_tempo') AS sk_tempo, data_completa,
       year(data_completa) AS ano, month(data_completa) AS mes,
       monthname(data_completa) AS nome_mes, quarter(data_completa) AS trimestre,
       dayname(data_completa) AS dia_semana
FROM (SELECT DISTINCT data_pedido AS data_completa FROM oltp_pedidos ORDER BY 1);

-- 2.3 fato_vendas (grão: 1 linha por pedido) com métricas calculadas
CREATE TABLE fato_vendas AS
SELECT p.pedido_id AS nk_pedido,
       dc.sk_cliente, dp.sk_produto, dv.sk_vendedor, dpg.sk_pagamento, dt.sk_tempo,
       p.quantidade,
       p.valor_pago                                         AS receita,
       p.quantidade * pr.custo_unitario                     AS custo_total,
       p.valor_pago - p.quantidade * pr.custo_unitario      AS lucro_bruto,
       ROUND(100.0 * (p.valor_pago - p.quantidade * pr.custo_unitario)
             / p.valor_pago, 2)                             AS margem_lucro_pct
FROM oltp_pedidos p
JOIN oltp_produtos pr ON pr.produto_id  = p.produto_id
JOIN dim_cliente   dc ON dc.nk_cliente  = p.cliente_id
JOIN dim_produto   dp ON dp.nk_produto  = p.produto_id
JOIN dim_vendedor  dv ON dv.nk_vendedor = p.vendedor_id
JOIN dim_pagamento dpg ON dpg.forma_pagamento = p.forma_pagamento
JOIN dim_tempo     dt ON dt.data_completa = p.data_pedido
ORDER BY p.pedido_id;
""")

# ============================================================================
# ETAPA 3 - Consultas analíticas (SQL OLAP)
# ============================================================================
Q1 = """
-- Q1: Lucratividade por categoria
SELECT p.categoria,
       SUM(f.receita)     AS receita_total,
       SUM(f.lucro_bruto) AS lucro_bruto_total
FROM fato_vendas f JOIN dim_produto p ON p.sk_produto = f.sk_produto
GROUP BY p.categoria
ORDER BY receita_total DESC"""
Q2 = """
-- Q2: Desempenho por vendedor e região
SELECT v.nome_vendedor, v.regiao, SUM(f.receita) AS receita_total
FROM fato_vendas f JOIN dim_vendedor v ON v.sk_vendedor = f.sk_vendedor
GROUP BY v.nome_vendedor, v.regiao
ORDER BY receita_total DESC"""
Q3 = """
-- Q3: Meio de pagamento: receita total e ticket médio (receita / total de itens)
SELECT pg.forma_pagamento,
       SUM(f.receita)    AS receita_total,
       SUM(f.quantidade) AS total_itens,
       ROUND(SUM(f.receita) / SUM(f.quantidade), 2) AS ticket_medio
FROM fato_vendas f JOIN dim_pagamento pg ON pg.sk_pagamento = f.sk_pagamento
GROUP BY pg.forma_pagamento
ORDER BY receita_total DESC"""

resultados = {}
for nome, q in [("Q1 - Lucratividade por Categoria", Q1),
                ("Q2 - Desempenho por Vendedor/Região", Q2),
                ("Q3 - Receita e Ticket Médio por Pagamento", Q3)]:
    df = con.execute(q).fetchdf()
    resultados[nome] = df
    print(f"\n=== {nome} ===\n{df.to_string(index=False)}")

# ============================================================================
# ETAPA 4 - Exportação para Excel
# ============================================================================
with pd.ExcelWriter("data_warehouse_v2.xlsx", engine="openpyxl") as xl:
    for tabela in ["fato_vendas", "dim_cliente", "dim_produto",
                   "dim_vendedor", "dim_pagamento", "dim_tempo"]:
        con.execute(f"SELECT * FROM {tabela}").fetchdf().to_excel(xl, sheet_name=tabela, index=False)
    # Relatório analítico: as 3 consultas empilhadas em uma aba (a Q1 é a exigida)
    ws_row = 0
    for nome, df in resultados.items():
        pd.DataFrame({nome: []}).to_excel(xl, sheet_name="relatorio_analitico", startrow=ws_row, index=False)
        df.to_excel(xl, sheet_name="relatorio_analitico", startrow=ws_row + 1, index=False)
        ws_row += len(df) + 4
    for ws in xl.book.worksheets:                       # largura das colunas
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(
                12, min(40, max(len(str(c.value or "")) for c in col) + 2))
print("\nArquivo gerado: data_warehouse_v2.xlsx")
con.close()
