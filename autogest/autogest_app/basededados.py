import re
import time
import psycopg2
from dadosutilizador import DB_HOST, DB_PORT, DB_NAME, PERFIS_DB


def get_pg_connection(perfil="publico"):
    cred = PERFIS_DB.get(perfil, PERFIS_DB["publico"])
    return psycopg2.connect(
        dbname=DB_NAME,
        user=cred["user"],
        password=cred["password"],
        host=DB_HOST,
        port=DB_PORT,
    )


# --- AUTENTICAÇÃO E REGISTO DE UTILIZADORES ---
def autenticar_utilizador(username, password, perfil="publico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_utilizador, username, nome_completo, perfil, id_cliente FROM fn_autenticar_utilizador(%s, %s);",
                (username.strip(), password),
            )
            row = cur.fetchone()
            if not row:
                return None
            return {
                "id_utilizador": row[0],
                "username": row[1],
                "nome_completo": row[2],
                "perfil": row[3],
                "id_cliente": row[4],
            }
    finally:
        conn.close()


def registar_utilizador_cliente(nome, nif, telemovel, email, username, password, perfil="publico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL registar_utilizador_cliente(%s, %s, %s, %s, %s, %s);",
                (nome, nif, telemovel, email, username.strip(), password),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def verificar_ficha_cliente_por_email(email, perfil="publico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT existe_ficha, tem_conta, nome, nif, telemovel FROM fn_verificar_ficha_cliente_por_email(%s);",
                (email.strip(),),
            )
            row = cur.fetchone()
            if not row:
                return {"existe_ficha": False, "tem_conta": False}
            return {
                "existe_ficha": bool(row[0]),
                "tem_conta": bool(row[1]),
                "nome": row[2] or "",
                "nif": (row[3] or "").strip(),
                "telemovel": (row[4] or "").strip(),
            }
    finally:
        conn.close()


# --- CLIENTES ---
def listar_clientes(perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_cliente, nome, nif, telemovel, email, username FROM listar_clientes;")
            return cur.fetchall()
    finally:
        conn.close()


def obter_cliente_por_id(id_cliente, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_cliente, nome, nif FROM listar_clientes WHERE id_cliente = %s;", (int(id_cliente),))
            return cur.fetchone()
    finally:
        conn.close()


def obter_veiculo_por_id(id_veiculo, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_veiculo, id_cliente, quilometragem_atual FROM listar_veiculos WHERE id_veiculo = %s;", (int(id_veiculo),))
            return cur.fetchone()
    finally:
        conn.close()


def inserir_cliente(nome, nif, telemovel, email, perfil="publico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL inserir_cliente(%s, %s, %s, %s);", (nome, nif, telemovel, email))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def eliminar_cliente(cliente_id, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL eliminar_cliente(%s);", (cliente_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obter_cliente_completo(cliente_id, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_cliente, nome, nif, telemovel, email, username FROM listar_clientes WHERE id_cliente = %s;",
                (int(cliente_id),),
            )
            return cur.fetchone()
    finally:
        conn.close()


def atualizar_cliente(cliente_id, nome, nif, telemovel, email, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL atualizar_cliente(%s, %s, %s, %s, %s);",
                (int(cliente_id), nome.strip(), nif.strip(), telemovel.strip(), (email or "").strip()),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- VEÍCULOS ---
def listar_veiculos(perfil="publico", apenas_disponiveis=False, limite=None):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            sql = """
                SELECT id_veiculo, matricula, vin, marca, modelo, ano_fabrico,
                       combustivel, preco_venda, estado, proprietario
                FROM listar_veiculos
            """
            if apenas_disponiveis:
                sql += " WHERE estado = 'Disponível no Stand'"
            if limite:
                sql += f" LIMIT {int(limite)}"
            sql += ";"
            cur.execute(sql)
            return cur.fetchall()
    finally:
        conn.close()


def _normalizar_marca(marca):
    m = (marca or "").strip()
    if not m:
        return m
    if m.lower() == "bmw":
        return "BMW"
    return m[0].upper() + m[1:] if m[0].islower() else m


def inserir_veiculo(matricula, vin, marca, modelo, ano, combustivel, preco_venda, estado, id_cliente, perfil="comercial"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL inserir_veiculo(%s, %s, %s, %s, %s, %s, %s, %s, %s);",
                (
                    id_cliente if id_cliente else None,
                    matricula.strip().upper(),
                    vin.strip().upper(),
                    _normalizar_marca(marca),
                    modelo,
                    str(ano),
                    combustivel,
                    preco_venda,
                    estado,
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def eliminar_veiculo(veiculo_id, perfil="comercial"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL eliminar_veiculo(%s);", (veiculo_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obter_veiculo_completo(veiculo_id, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_veiculo, id_cliente, matricula, vin, marca, modelo,
                       ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado
                FROM listar_veiculos
                WHERE id_veiculo = %s;
                """,
                (int(veiculo_id),),
            )
            return cur.fetchone()
    finally:
        conn.close()


def atualizar_veiculo(veiculo_id, id_cliente, matricula, vin, marca, modelo, ano, combustivel, quilometragem, preco_venda, estado, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL atualizar_veiculo(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);",
                (
                    int(veiculo_id),
                    id_cliente,
                    matricula.strip().upper(),
                    vin.strip().upper(),
                    _normalizar_marca(marca),
                    modelo.strip(),
                    int(ano),
                    combustivel.strip(),
                    int(quilometragem or 0),
                    preco_venda,
                    estado.strip(),
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- COMPONENTES / INVENTÁRIO ---
def listar_componentes(perfil="publico", limite=None):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            sql = "SELECT cod_peca, designacao, stock, preco_unitario, categoria FROM listar_componentes"
            if limite:
                sql += f" LIMIT {int(limite)}"
            sql += ";"
            cur.execute(sql)
            return cur.fetchall()
    finally:
        conn.close()


def inserir_componente(cod_peca, nome_peca, categoria, stock_atual, preco_unitario, id_taxa_iva, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL inserir_componente_peca(%s, %s, %s, %s, %s, %s);",
                (cod_peca.strip().upper(), id_taxa_iva, nome_peca.strip(), categoria.strip(), preco_unitario, stock_atual),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def repor_stock_componente(cod_peca, qtd_adicionar, perfil="admin"):
    qtd = int(qtd_adicionar)
    if qtd <= 0:
        raise ValueError("A quantidade a adicionar ao stock tem de ser maior que zero.")
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL atualizar_stock_componente(%s, %s);", (cod_peca.strip().upper(), qtd))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def eliminar_componente(comp_id, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL eliminar_componente_peca(%s);", (comp_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obter_componente_completo(cod_peca, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT lc.cod_peca, lc.designacao, lc.categoria, lc.preco_unitario,
                       lc.stock, lc.stock_seguranca, ti.id_iva
                FROM listar_componentes lc
                JOIN listar_taxas_iva ti ON lc.percentagem_iva = ti.percentagem AND lc.descricao_iva = ti.descricao
                WHERE UPPER(lc.cod_peca) = UPPER(%s);
                """,
                (cod_peca.strip(),),
            )
            return cur.fetchone()
    finally:
        conn.close()


def atualizar_componente(cod_peca, id_taxa_iva, designacao, categoria, preco_unitario, stock, stock_seguranca, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL atualizar_componente_peca(%s, %s, %s, %s, %s, %s, %s);",
                (
                    cod_peca.strip().upper(),
                    int(id_taxa_iva),
                    designacao.strip(),
                    categoria.strip(),
                    preco_unitario,
                    int(stock),
                    int(stock_seguranca),
                ),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- OFICINA / SERVIÇOS ---
def listar_servicos(perfil="mecanico", id_cliente=None):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            sql = """
                SELECT id_servico, km_no_registo, tipo_servico, estado_servico,
                       veiculo_matricula, data_agendamento, descricao_pedido,
                       valor_mao_obra, cliente_nome, veiculo_desc, id_cliente, id_veiculo
                FROM listar_servicos_oficina
            """
            params = None
            if id_cliente is not None:
                sql += " WHERE id_cliente = %s"
                params = (id_cliente,)
            sql += ";"
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def obter_servico_detalhe(id_servico, perfil="mecanico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id_servico, km_no_registo, tipo_servico, estado_servico,
                       veiculo_matricula, data_agendamento, descricao_pedido,
                       valor_mao_obra, cliente_nome, veiculo_desc, id_cliente, id_veiculo
                FROM listar_servicos_oficina
                WHERE id_servico = %s;
            """, (id_servico,))
            return cur.fetchone()
    finally:
        conn.close()


def listar_servicos_concluidos_ultimo_mes(perfil="mecanico", id_cliente=None):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            sql = """
                SELECT id_servico, km_no_registo, tipo_servico, estado_servico,
                       veiculo_matricula, data_agendamento, descricao_pedido
                FROM listar_servicos_oficina
                WHERE LOWER(estado_servico) IN ('concluído', 'concluido', 'faturado')
                  AND data_agendamento >= CURRENT_TIMESTAMP - INTERVAL '1 month'
            """
            params = None
            if id_cliente is not None:
                sql += " AND id_cliente = %s"
                params = (id_cliente,)
            sql += ";"
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def inserir_servico(id_cliente, id_veiculo, km_registo, tipo_servico, descricao_pedido, estado_servico, perfil="cliente"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL inserir_servico_oficina(%s, %s, %s, %s, %s, %s);",
                (id_cliente, id_veiculo, km_registo, tipo_servico, descricao_pedido, estado_servico),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obter_ultimo_id_servico_veiculo(id_veiculo, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_servico FROM listar_servicos_oficina WHERE id_veiculo = %s ORDER BY id_servico DESC LIMIT 1;",
                (int(id_veiculo),),
            )
            row = cur.fetchone()
            return row[0] if row else None
    finally:
        conn.close()


def listar_linhas_servico(id_servico, perfil="mecanico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id_linha_servico, id_servico, cod_peca, peca_designacao,
                       quantidade_usada, preco_aplicado, taxa_iva_aplicada, subtotal_com_iva
                FROM listar_linhas_servico
                WHERE id_servico = %s
                ORDER BY id_linha_servico;
            """, (id_servico,))
            return cur.fetchall()
    finally:
        conn.close()


def adicionar_peca_servico(id_servico, cod_peca, quantidade, perfil="mecanico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL inserir_linha_servico(%s, %s, %s);", (id_servico, cod_peca, quantidade))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def remover_peca_servico(id_linha_servico, perfil="mecanico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL remover_linha_servico(%s);", (id_linha_servico,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def atualizar_estado_servico(id_servico, novo_estado, perfil="mecanico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL atualizar_estado_servico(%s, %s);", (id_servico, novo_estado))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def atualizar_mao_obra_servico(id_servico, valor_mao_obra, perfil="mecanico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL atualizar_mao_obra_servico(%s, %s);", (id_servico, valor_mao_obra))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def faturar_servico(id_cliente, id_servico, perfil="comercial"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT fn_criar_fatura_cliente(%s);", (id_cliente,))
            num_fatura = cur.fetchone()[0]
            cur.execute("CALL inserir_linha_fatura_servico(%s, %s, 23.00);", (num_fatura, id_servico))
        conn.commit()
        return num_fatura
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- COMPRAS DE CLIENTES & FATURAS ---
def listar_veiculos_cliente(id_cliente, perfil="cliente"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id_veiculo, matricula, vin, marca, modelo, ano_fabrico,
                       combustivel, preco_venda, estado, proprietario, quilometragem_atual
                FROM listar_veiculos
                WHERE id_cliente = %s
                ORDER BY id_veiculo DESC;
            """, (id_cliente,))
            return cur.fetchall()
    finally:
        conn.close()


def registar_veiculo_externo_cliente(id_cliente, matricula, vin, marca, modelo, ano, combustivel, km=0, perfil="cliente"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT fn_registar_veiculo_externo_cliente(%s, %s, %s, %s, %s, %s, %s, %s);",
                (id_cliente, matricula.strip().upper(), vin.strip().upper(), _normalizar_marca(marca), modelo.strip(), int(ano), combustivel.strip(), int(km or 0)),
            )
            id_veic = cur.fetchone()[0]
        conn.commit()
        return id_veic
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def comprar_veiculo(id_cliente, id_veiculo, perfil="cliente"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT fn_criar_fatura_cliente(%s);", (id_cliente,))
            num_fatura = cur.fetchone()[0]
            cur.execute("CALL inserir_linha_fatura_veiculo(%s, %s, 23.00);", (num_fatura, id_veiculo))
        conn.commit()
        return num_fatura
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def comprar_pecas(id_cliente, itens, perfil="cliente"):
    """itens: lista de tuplos (cod_peca, quantidade)."""
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT fn_criar_fatura_cliente(%s);", (id_cliente,))
            num_fatura = cur.fetchone()[0]
            for cod_peca, qtd in itens:
                cur.execute("CALL inserir_linha_fatura_cliente(%s, %s, %s);", (num_fatura, cod_peca, qtd))
        conn.commit()
        return num_fatura
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_faturas(perfil="comercial", id_cliente=None):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            sql = "SELECT num_fatura, data_emissao, valor_total, cliente_nome, cliente_nif, id_cliente FROM listar_faturas_cliente"
            params = None
            if id_cliente is not None:
                sql += " WHERE id_cliente = %s"
                params = (id_cliente,)
            sql += ";"
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def listar_linhas_fatura(num_fatura, perfil="cliente"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT num_linha, num_fatura, tipo_item, referencia_item,
                       descricao_item, quantidade, preco_aplicado_linha,
                       taxa_iva_aplicada, subtotal_com_iva
                FROM listar_linhas_fatura_cliente
                WHERE num_fatura = %s
                ORDER BY num_linha;
            """, (num_fatura,))
            return cur.fetchall()
    finally:
        conn.close()


def listar_fornecedores(perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_fornecedor, nome_empresa, contacto, nif_fornecedor FROM listar_fornecedores;")
            return cur.fetchall()
    finally:
        conn.close()


def inserir_fornecedor(nome, nif, contacto, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL inserir_fornecedor(%s, %s, %s);", (nome, nif, contacto))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obter_fornecedor_por_id(fornecedor_id, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_fornecedor, nome_empresa, nif_fornecedor, contacto FROM listar_fornecedores WHERE id_fornecedor = %s;",
                (int(fornecedor_id),),
            )
            return cur.fetchone()
    finally:
        conn.close()


def atualizar_fornecedor(fornecedor_id, nome, nif, contacto, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CALL atualizar_fornecedor(%s, %s, %s, %s);",
                (int(fornecedor_id), nome.strip(), nif.strip(), contacto.strip()),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def eliminar_fornecedor(fornecedor_id, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("CALL eliminar_fornecedor(%s);", (int(fornecedor_id),))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_faturas_fornecedor(perfil="admin", limite=50):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_fatura_fornecedor, num_fatura_origem, data_recepcao, valor_total_fornecedor, fornecedor_nome
                FROM listar_faturas_fornecedor
                LIMIT %s;
                """,
                (int(limite),),
            )
            return cur.fetchall()
    finally:
        conn.close()


def listar_linhas_fatura_fornecedor(id_fatura_fornecedor, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_linha_fornecedor, cod_peca, designacao, quantidade_comprada,
                       preco_custo_unitario, taxa_iva_aplicada, subtotal_com_iva, preco_revenda
                FROM listar_linhas_fatura_fornecedor
                WHERE id_fatura_fornecedor = %s;
                """,
                (int(id_fatura_fornecedor),),
            )
            return cur.fetchall()
    finally:
        conn.close()


def registar_fatura_fornecedor_lote(id_fornecedor, num_origem, data_recepcao, itens, perfil="admin"):
    """Cria uma única fatura de fornecedor com 1 ou mais linhas de peças numa só transação."""
    if not itens:
        raise ValueError("Adicione pelo menos uma peça à fatura de fornecedor.")

    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT fn_criar_fatura_fornecedor(%s, %s, %s);",
                (int(id_fornecedor), (num_origem or "").strip(), data_recepcao),
            )
            id_fatura_forn = cur.fetchone()[0]

            for item in itens:
                cod_norm = (item.get("cod_peca") or "").strip().upper()
                if not cod_norm:
                    raise ValueError("Indique o código de todas as peças.")
                qtd = int(item.get("quantidade") or 0)
                if qtd <= 0:
                    raise ValueError(f"A quantidade para a peça {cod_norm} tem de ser superior a zero.")

                cur.execute(
                    "SELECT lc.cod_peca, lc.percentagem_iva, lc.preco_unitario FROM listar_componentes lc WHERE UPPER(lc.cod_peca) = UPPER(%s);",
                    (cod_norm,),
                )
                peca_existente = cur.fetchone()

                if peca_existente:
                    taxa_iva = peca_existente[1]
                    preco_venda = float(peca_existente[2])
                else:
                    designacao = (item.get("designacao") or "").strip()
                    categoria = (item.get("categoria") or "Outros").strip()
                    preco_venda = float(item.get("preco_venda") or 0)
                    id_iva = int(item.get("id_iva") or 3)
                    if not designacao:
                        raise ValueError(f"Para a peça nova {cod_norm}, indique a designação.")
                    if preco_venda < 0:
                        raise ValueError(f"Preço inválido para a peça {cod_norm}.")
                    cur.execute("SELECT percentagem FROM listar_taxas_iva WHERE id_iva = %s;", (id_iva,))
                    row_iva = cur.fetchone()
                    if not row_iva:
                        raise ValueError("Taxa de IVA inválida.")
                    taxa_iva = row_iva[0]
                    cur.execute(
                        "CALL inserir_componente_peca(%s, %s, %s, %s, %s, %s);",
                        (cod_norm, id_iva, designacao, categoria, preco_venda, 0),
                    )

                preco_custo = round(preco_venda * (1.0 - float(taxa_iva) / 100.0), 2)
                cur.execute(
                    "CALL inserir_linha_fatura_fornecedor(%s, %s, %s, %s, %s);",
                    (id_fatura_forn, cod_norm, qtd, preco_custo, taxa_iva),
                )
        conn.commit()
        return id_fatura_forn
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def registar_fatura_fornecedor_completa(
    id_fornecedor,
    num_origem,
    data_recepcao,
    cod_peca,
    designacao,
    categoria,
    preco_venda,
    id_iva,
    quantidade,
    preco_custo,
    perfil="admin",
):
    cod_norm = (cod_peca or "").strip().upper()
    if not cod_norm:
        raise ValueError("Indique o código da peça.")
    qtd = int(quantidade)
    if qtd <= 0:
        raise ValueError("A quantidade comprada tem de ser superior a zero.")

    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            # Verifica se a peça já existe na BD
            cur.execute(
                """
                SELECT lc.cod_peca, lc.percentagem_iva
                FROM listar_componentes lc
                WHERE UPPER(lc.cod_peca) = UPPER(%s);
                """,
                (cod_norm,),
            )
            peca_existente = cur.fetchone()

            if peca_existente:
                taxa_iva = peca_existente[1]
            else:
                if not (designacao or "").strip():
                    raise ValueError("Para uma peça nova, indique a designação.")
                if preco_venda is None or float(preco_venda) < 0:
                    raise ValueError("Para uma peça nova, indique um preço de venda válido.")
                cur.execute("SELECT percentagem FROM listar_taxas_iva WHERE id_iva = %s;", (int(id_iva),))
                row_iva = cur.fetchone()
                if not row_iva:
                    raise ValueError("Taxa de IVA inválida.")
                taxa_iva = row_iva[0]
                # Cria a peça com stock inicial 0; inserir_linha_fatura_fornecedor somará qtd
                cur.execute(
                    "CALL inserir_componente_peca(%s, %s, %s, %s, %s, %s);",
                    (cod_norm, int(id_iva), designacao.strip(), categoria.strip(), preco_venda, 0),
                )

            cur.execute(
                "SELECT fn_criar_fatura_fornecedor(%s, %s, %s);",
                (int(id_fornecedor), num_origem.strip(), data_recepcao),
            )
            id_fatura_forn = cur.fetchone()[0]

            cur.execute(
                "CALL inserir_linha_fatura_fornecedor(%s, %s, %s, %s, %s);",
                (id_fatura_forn, cod_norm, qtd, preco_custo, taxa_iva),
            )
        conn.commit()
        return id_fatura_forn
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- VISTAS SIMPLES VS MATERIALIZADAS (Sem SQL nas views Django) ---
def obter_relatorio_veiculos_marca(materializada=True, perfil="publico"):
    vista = "mv_relatorio_veiculos_por_marca" if materializada else "vw_relatorio_veiculos_por_marca"
    titulo = "Relatório por Marca (Vista Materializada)" if materializada else "Relatório por Marca (Vista Simples)"
    return medir_consulta(titulo, f"SELECT * FROM {vista};", perfil=perfil)


def obter_relatorio_top_produtos(materializada=True, perfil="publico"):
    vista = "mv_relatorio_top_produtos" if materializada else "vw_relatorio_top_produtos"
    titulo = "Top Produtos (Vista Materializada)" if materializada else "Top Produtos (Vista Simples)"
    return medir_consulta(titulo, f"SELECT * FROM {vista} LIMIT 15;", perfil=perfil)


def listar_resumo_marcas_publico(perfil="publico"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT marca, total_viaturas, disponiveis_stand, preco_medio_marca FROM mv_relatorio_veiculos_por_marca;")
            return cur.fetchall()
    finally:
        conn.close()


# ============================================================================
# MEDIÇÃO DE DESEMPENHO (perf_counter + EXPLAIN ANALYZE)
# ============================================================================
def _extrair_execution_time_ms(plano, fallback_ms):
    m = re.search(r"Execution Time:\s*([\d.]+)\s*ms", plano)
    return round(float(m.group(1)), 3) if m else fallback_ms


def medir_consulta(descricao, query_sql, params=None, perfil="admin"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            inicio = time.perf_counter()
            cur.execute(query_sql, params)
            linhas = cur.fetchall()
            fim = time.perf_counter()
            tempo_rede_ms = round((fim - inicio) * 1000, 3)

            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS) {query_sql}", params)
            plano = "\n".join(row[0] for row in cur.fetchall())
            tempo_ms = _extrair_execution_time_ms(plano, tempo_rede_ms)

        return {
            "descricao": descricao,
            "tempo_ms": tempo_ms,
            "total_linhas": len(linhas),
            "linhas": linhas,
            "plano": plano,
        }
    finally:
        conn.close()


def executar_benchmark(perfil="admin"):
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
    return [medir_consulta(desc, sql, params, perfil=perfil) for desc, sql, params in testes]


def gerir_indices(criar=True, perfil="owner"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            if criar:
                cur.execute("CALL criar_indices_autogest();")
            else:
                cur.execute("CALL remover_indices_autogest();")
        conn.commit()
    finally:
        conn.close()


def refresh_vistas_materializadas(perfil="owner"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("REFRESH MATERIALIZED VIEW mv_relatorio_top_produtos;")
            cur.execute("REFRESH MATERIALIZED VIEW mv_relatorio_veiculos_por_marca;")
            cur.execute("REFRESH MATERIALIZED VIEW mv_estatisticas_mensais;")
        conn.commit()
    finally:
        conn.close()


# ============================================================================
# EXPORTAÇÃO E IMPORTAÇÃO JSON (PostgreSQL)
# ============================================================================
def obter_fatura_json_pg(num_fatura, perfil="comercial"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT fn_exportar_fatura_json(%s);", (num_fatura,))
            row = cur.fetchone()
            return row[0] if row and row[0] else None
    finally:
        conn.close()


def importar_pecas_json(lista_pecas, perfil="admin"):
    conn = get_pg_connection(perfil)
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
                    ),
                )
                inseridos += 1
        conn.commit()
        return inseridos
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ============================================================================
# SINCRONIZAÇÃO PERIÓDICA POSTGRESQL -> MONGODB (Aula 12)
# ============================================================================
def obter_estatistica_dia_anterior(perfil="owner"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT obter_estatistica_dia_anterior();")
            return cur.fetchone()[0]
    finally:
        conn.close()


def obter_estatistica_semana_anterior(perfil="owner"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT obter_estatistica_semana_anterior();")
            return cur.fetchone()[0]
    finally:
        conn.close()


def obter_estatistica_mes_anterior(perfil="owner"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT obter_estatistica_mes_anterior();")
            return cur.fetchone()[0]
    finally:
        conn.close()


def obter_estatistica_ultima_hora(perfil="owner"):
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT obter_estatistica_ultima_hora();")
            return cur.fetchone()[0]
    finally:
        conn.close()


# ============================================================================
# PESQUISAS COM ALTERNÂNCIA DE ÍNDICES (Com Índices vs. Sem Índices)
# ============================================================================
def pesquisar_com_indices(descricao, query_sql, params=None, perfil="publico", usar_indices=True):
    """Executa uma pesquisa cronometrando o tempo e capturando o plano EXPLAIN ANALYZE."""
    conn = get_pg_connection(perfil)
    try:
        with conn.cursor() as cur:
            if not usar_indices:
                cur.execute("SET LOCAL enable_indexscan = off;")
                cur.execute("SET LOCAL enable_bitmapscan = off;")

            inicio = time.perf_counter()
            cur.execute(query_sql, params)
            linhas = cur.fetchall()
            fim = time.perf_counter()
            tempo_rede_ms = round((fim - inicio) * 1000, 3)

            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS) {query_sql}", params)
            plano = "\n".join(row[0] for row in cur.fetchall())
            tempo_ms = _extrair_execution_time_ms(plano, tempo_rede_ms)

        return {
            "descricao": descricao,
            "tempo_ms": tempo_ms,
            "total_linhas": len(linhas),
            "plano": plano,
            "linhas": linhas,
            "usar_indices": usar_indices,
        }
    finally:
        conn.close()


def _limite_superior_prefixo(termo):
    if not termo:
        return termo
    return termo[:-1] + chr(ord(termo[-1]) + 1)


def pesquisar_clientes(nif=None, nome=None, perfil="comercial", usar_indices=True):
    if nif:
        return pesquisar_com_indices(
            f"Pesquisa exata por NIF = '{nif}' (Índice HASH)",
            "SELECT id_cliente, nome, nif, telemovel, email, username FROM listar_clientes WHERE nif = %s;",
            (nif.strip(),),
            perfil=perfil,
            usar_indices=usar_indices,
        )
    if nome:
        termo = nome.strip()
        if termo and termo[0].islower():
            termo = termo[0].upper() + termo[1:]
        return pesquisar_com_indices(
            f"Pesquisa por prefixo/intervalo de Nome '{termo}' (Índice B-Tree)",
            "SELECT id_cliente, nome, nif, telemovel, email, username FROM listar_clientes WHERE nome >= %s AND nome < %s ORDER BY nome;",
            (termo, _limite_superior_prefixo(termo)),
            perfil=perfil,
            usar_indices=usar_indices,
        )
    return None


def pesquisar_veiculos(matricula=None, marca=None, perfil="publico", usar_indices=True):
    if matricula:
        return pesquisar_com_indices(
            f"Pesquisa exata por Matrícula = '{matricula}' (Índice HASH)",
            """
            SELECT id_veiculo, matricula, vin, marca, modelo, ano_fabrico,
                   combustivel, preco_venda, estado, proprietario
            FROM listar_veiculos WHERE matricula = %s;
            """,
            (matricula.strip().upper(),),
            perfil=perfil,
            usar_indices=usar_indices,
        )
    if marca:
        termo = marca.strip()
        if termo and termo[0].islower():
            termo = termo[0].upper() + termo[1:]
        return pesquisar_com_indices(
            f"Pesquisa por prefixo/intervalo de Marca '{termo}' (Índice B-Tree composto)",
            """
            SELECT id_veiculo, matricula, vin, marca, modelo, ano_fabrico,
                   combustivel, preco_venda, estado, proprietario
            FROM listar_veiculos
            WHERE marca >= %s AND marca < %s
            ORDER BY marca, modelo;
            """,
            (termo, _limite_superior_prefixo(termo)),
            perfil=perfil,
            usar_indices=usar_indices,
        )
    return None


def pesquisar_componentes(cod_peca=None, designacao=None, perfil="publico", usar_indices=True):
    if cod_peca:
        return pesquisar_com_indices(
            f"Pesquisa exata por Código = '{cod_peca}' (Chave Primária B-Tree)",
            """
            SELECT cod_peca, designacao, stock_atual, preco_unitario, categoria
            FROM listar_componentes
            WHERE cod_peca = %s;
            """,
            (cod_peca.strip().upper(),),
            perfil=perfil,
            usar_indices=usar_indices,
        )
    if designacao:
        termo = designacao.strip()
        return pesquisar_com_indices(
            f"Pesquisa por Designação contendo '{termo}'",
            """
            SELECT cod_peca, designacao, stock_atual, preco_unitario, categoria
            FROM listar_componentes
            WHERE designacao ILIKE %s
            ORDER BY designacao;
            """,
            (f"%{termo}%",),
            perfil=perfil,
            usar_indices=usar_indices,
        )
    return None


def pesquisar_servicos_periodo(data_inicio, data_fim, perfil="mecanico", usar_indices=True, id_cliente=None):
    sql = """
        SELECT id_servico, km_no_registo, tipo_servico, estado_servico,
               veiculo_matricula, data_agendamento, descricao_pedido
        FROM listar_servicos_oficina
        WHERE data_agendamento BETWEEN %s AND %s
    """
    params = [data_inicio, f"{data_fim} 23:59:59"]
    if id_cliente is not None:
        sql += " AND id_cliente = %s"
        params.append(id_cliente)
    sql += " ORDER BY data_agendamento DESC;"
    return pesquisar_com_indices(
        f"Serviços entre {data_inicio} e {data_fim} (Índice B-Tree)",
        sql,
        tuple(params),
        perfil=perfil,
        usar_indices=usar_indices,
    )


def pesquisar_faturas_periodo(data_inicio, data_fim, perfil="comercial", usar_indices=True, id_cliente=None):
    sql = """
        SELECT num_fatura, data_emissao, valor_total, cliente_nome
        FROM listar_faturas_cliente
        WHERE data_emissao BETWEEN %s AND %s
    """
    params = [data_inicio, f"{data_fim} 23:59:59"]
    if id_cliente is not None:
        sql += " AND id_cliente = %s"
        params.append(id_cliente)
    sql += " ORDER BY data_emissao DESC;"
    return pesquisar_com_indices(
        f"Faturas entre {data_inicio} e {data_fim} (Índice B-Tree)",
        sql,
        tuple(params),
        perfil=perfil,
        usar_indices=usar_indices,
    )
