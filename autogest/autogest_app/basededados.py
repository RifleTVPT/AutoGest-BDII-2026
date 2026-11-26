import time
import psycopg2
import pymongo
from dadosutilizador import DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME, MONGO_URI, MONGO_DB_NAME


def get_pg_connection():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )


def get_mongo_db():
    client = pymongo.MongoClient(MONGO_URI)
    return client[MONGO_DB_NAME]


# --- CLIENTES ---
def listar_clientes():
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("SELECT id_cliente, nome, nif, telemovel, email FROM listar_clientes;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def inserir_cliente(nome, nif, telemovel, email):
    conn = get_pg_connection()
    cur = conn.cursor()
    try:
        cur.execute("CALL inserir_cliente(%s, %s, %s, %s);", (nome, nif, telemovel, email))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def eliminar_cliente(cliente_id):
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("CALL eliminar_cliente(%s);", (cliente_id,))
    conn.commit()
    cur.close()
    conn.close()


# --- VEÍCULOS ---
def listar_veiculos():
    conn = get_pg_connection()
    cur = conn.cursor()
    # Ordem exata esperada pelo template veiculos.html (0..9)
    cur.execute("""
        SELECT id_veiculo, matricula, vin, marca, modelo, ano_fabrico,
               combustivel, preco_venda, estado, proprietario
        FROM listar_veiculos;
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def inserir_veiculo(matricula, vin, marca, modelo, ano, combustivel, preco_venda, estado, id_cliente):
    conn = get_pg_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "CALL inserir_veiculo(%s, %s, %s, %s, %s, %s, %s, %s, %s);",
            (id_cliente if id_cliente else None, matricula, vin, marca, modelo, ano, combustivel, preco_venda, estado)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def eliminar_veiculo(veiculo_id):
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("CALL eliminar_veiculo(%s);", (veiculo_id,))
    conn.commit()
    cur.close()
    conn.close()


# --- COMPONENTES / INVENTÁRIO ---
def listar_componentes():
    conn = get_pg_connection()
    cur = conn.cursor()
    # Ordem esperada por componentes.html: cod_peca, designacao, stock, preco_unitario
    cur.execute("SELECT cod_peca, designacao, stock, preco_unitario FROM listar_componentes;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def inserir_componente(cod_peca, nome_peca, categoria, stock_atual, preco_unitario, id_taxa_iva):
    conn = get_pg_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "CALL inserir_componente_peca(%s, %s, %s, %s, %s, %s);",
            (cod_peca, id_taxa_iva, nome_peca, categoria, preco_unitario, stock_atual)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def eliminar_componente(comp_id):
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("CALL eliminar_componente_peca(%s);", (comp_id,))
    conn.commit()
    cur.close()
    conn.close()


# --- OFICINA / SERVIÇOS ---
def listar_servicos():
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id_servico, km_no_registo, tipo_servico, estado_servico,
               veiculo_matricula, data_agendamento, descricao_pedido
        FROM listar_servicos_oficina;
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def listar_servicos_concluidos_ultimo_mes():
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id_servico, km_no_registo, tipo_servico, estado_servico,
               veiculo_matricula, data_agendamento, descricao_pedido
        FROM listar_servicos_oficina
        WHERE LOWER(estado_servico) IN ('concluído', 'concluido')
          AND data_agendamento >= CURRENT_TIMESTAMP - INTERVAL '1 month';
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def inserir_servico(id_cliente, id_veiculo, km_registo, tipo_servico, descricao_pedido, estado_servico):
    conn = get_pg_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "CALL inserir_servico_oficina(%s, %s, %s, %s, %s, %s);",
            (id_cliente, id_veiculo, km_registo, tipo_servico, descricao_pedido, estado_servico)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# --- FATURAS & FORNECEDORES ---
def listar_faturas():
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("SELECT num_fatura, data_emissao, valor_total, cliente_nome FROM listar_faturas_cliente;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def listar_fornecedores():
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("SELECT id_fornecedor, nome_empresa, contacto, nif_fornecedor FROM listar_fornecedores;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def inserir_fornecedor(nome, nif, contacto):
    conn = get_pg_connection()
    cur = conn.cursor()
    try:
        cur.execute("CALL inserir_fornecedor(%s, %s, %s);", (nome, nif, contacto))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# --- TUNING (MongoDB) ---
def listar_projetos_tuning():
    db = get_mongo_db()
    return list(db.projetos_tuning.find())


def inserir_projeto_tuning(dados):
    db = get_mongo_db()
    db.projetos_tuning.insert_one(dados)


# ============================================================================
# FICHA 10 - ALÍNEA 1(e): MEDIÇÃO DE DESEMPENHO (perf_counter + EXPLAIN ANALYZE)
# ============================================================================
def medir_consulta(descricao, query_sql, params=None):
    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            inicio = time.perf_counter()
            cur.execute(query_sql, params)
            linhas = cur.fetchall()
            fim = time.perf_counter()
            tempo_ms = round((fim - inicio) * 1000, 3)

            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS) {query_sql}", params)
            plano = "\n".join(row[0] for row in cur.fetchall())

        return {
            "descricao": descricao,
            "tempo_ms": tempo_ms,
            "total_linhas": len(linhas),
            "plano": plano,
        }
    finally:
        conn.close()


def executar_benchmark():
    testes = [
        ("1. Pesquisa exata por NIF (=)", "SELECT * FROM cliente WHERE nif = %s;", ("200002500",)),
        ("2. Pesquisa por intervalo de Nome (>= / <)", "SELECT * FROM cliente WHERE nome >= %s AND nome < %s;", ("André", "Andrf")),
        ("3. Pesquisa exata por Matrícula (=)", "SELECT * FROM veiculo WHERE matricula = %s;", ("50-AA-50",)),
        ("4. Intervalo de datas em Serviços (BETWEEN)", "SELECT * FROM servico_oficina WHERE data_agendamento BETWEEN %s AND %s;", ("2026-01-01", "2026-06-30")),
        ("5. Relatório Top Produtos (Vista Simples)", "SELECT * FROM vw_relatorio_top_produtos LIMIT 20;", None),
        ("6. Relatório Top Produtos (Vista Materializada)", "SELECT * FROM mv_relatorio_top_produtos LIMIT 20;", None),
        ("7. Relatório Viaturas por Marca (Vista Simples)", "SELECT * FROM vw_relatorio_veiculos_por_marca;", None),
        ("8. Relatório Viaturas por Marca (Vista Materializada)", "SELECT * FROM mv_relatorio_veiculos_por_marca;", None),
    ]
    return [medir_consulta(desc, sql, params) for desc, sql, params in testes]


def gerir_indices(criar=True):
    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            if criar:
                cur.execute("CALL criar_indices_autogest();")
            else:
                cur.execute("CALL remover_indices_autogest();")
        conn.commit()
    finally:
        conn.close()


def refresh_vistas_materializadas():
    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("REFRESH MATERIALIZED VIEW mv_relatorio_top_produtos;")
            cur.execute("REFRESH MATERIALIZED VIEW mv_relatorio_veiculos_por_marca;")
            cur.execute("REFRESH MATERIALIZED VIEW mv_estatisticas_mensais;")
        conn.commit()
    finally:
        conn.close()


# ============================================================================
# FICHA 10 - ALÍNEA 1(f): EXPORTAÇÃO E IMPORTAÇÃO JSON (PostgreSQL <-> MongoDB)
# ============================================================================
def exportar_fatura_json(num_fatura):
    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT fn_exportar_fatura_json(%s);", (num_fatura,))
            row = cur.fetchone()
            if not row or not row[0]:
                return None
            doc = row[0]
    finally:
        conn.close()

    # Tenta persistir no MongoDB (se o túnel 27017 estiver ativo), sem impedir o download JSON
    try:
        db = get_mongo_db()
        db.faturas_exportadas.update_one(
            {"num_fatura_ext": num_fatura},
            {"$set": doc},
            upsert=True
        )
    except Exception:
        pass

    return doc


def importar_pecas_json(lista_pecas):
    conn = get_pg_connection()
    inseridos = 0
    try:
        with conn.cursor() as cur:
            for item in lista_pecas:
                cur.execute(
                    "CALL inserir_componente_peca(%s, %s, %s, %s, %s, %s);",
                    (
                        item["cod_peca"],
                        item["id_iva"],
                        item["designacao"],
                        item["categoria"],
                        item["preco_unitario"],
                        item["stock"],
                    )
                )
                inseridos += 1
        conn.commit()
        return inseridos
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()