import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "autogest.settings")
django.setup()

from django.db.backends.base.base import BaseDatabaseWrapper
BaseDatabaseWrapper.check_database_version_supported = lambda self: None

import pytest
from django.db import connections


# 1. CLIENTES E VEÍCULOS (Responsável: André Correia - nº 30023) — 6 Procedimentos
def teste_inserir_cliente():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            "CALL inserir_cliente(%s, %s, %s, %s);",
            ("Teste Pytest Cliente", "999888777", "910000001", "teste.pytest@autogest.pt")
        )
        cur.execute("SELECT COUNT(*) FROM cliente WHERE nif = '999888777';")
        assert cur.fetchone()[0] == 1, "Erro: O cliente não foi inserido pelo procedimento inserir_cliente."
    finally:
        cur.execute("ROLLBACK;")


def teste_atualizar_cliente():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            "INSERT INTO cliente (nome, nif, telemovel, email) VALUES (%s, %s, %s, %s) RETURNING id_cliente;",
            ("Cliente Antigo", "999888776", "910000002", "antigo@autogest.pt")
        )
        id_cli = cur.fetchone()[0]

        cur.execute(
            "CALL atualizar_cliente(%s, %s, %s, %s);",
            (id_cli, "Cliente Atualizado", "919999999", "novo@autogest.pt")
        )
        cur.execute("SELECT COUNT(*) FROM cliente WHERE id_cliente = %s AND nome = 'Cliente Atualizado';", (id_cli,))
        assert cur.fetchone()[0] == 1, "Erro: Os dados do cliente não foram atualizados."
    finally:
        cur.execute("ROLLBACK;")


def teste_eliminar_cliente():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            "INSERT INTO cliente (nome, nif, telemovel, email) VALUES (%s, %s, %s, %s) RETURNING id_cliente;",
            ("Cliente Remover", "999888775", "910000003", "remover@autogest.pt")
        )
        id_cli = cur.fetchone()[0]

        cur.execute("CALL eliminar_cliente(%s);", (id_cli,))
        cur.execute("SELECT COUNT(*) FROM cliente WHERE id_cliente = %s;", (id_cli,))
        assert cur.fetchone()[0] == 0, "Erro: O cliente não foi eliminado."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_veiculo():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            "CALL inserir_veiculo(%s, %s, %s, %s, %s, %s, %s, %s, %s);",
            (None, "99-ZZ-99", "WBA99999999999999", "BMW", "M3 Competition", 2024, "Gasolina", 85000.00, "Disponível no Stand")
        )
        cur.execute("SELECT COUNT(*) FROM veiculo WHERE matricula = '99-ZZ-99';")
        assert cur.fetchone()[0] == 1, "Erro: O veículo não foi inserido no stand."
    finally:
        cur.execute("ROLLBACK;")


def teste_atualizar_estado_veiculo():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            """INSERT INTO veiculo (id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado)
               VALUES (NULL, '88-YY-88', 'WBA88888888888888', 'Audi', 'RS6', 2023, 'Gasolina', 12000, 110000.00, 'Disponível no Stand')
               RETURNING id_veiculo;"""
        )
        id_veic = cur.fetchone()[0]

        cur.execute("CALL atualizar_estado_veiculo(%s, %s);", (id_veic, "Vendido"))
        cur.execute("SELECT COUNT(*) FROM veiculo WHERE id_veiculo = %s AND estado = 'Vendido';", (id_veic,))
        assert cur.fetchone()[0] == 1, "Erro: O estado do veículo não foi atualizado para Vendido."
    finally:
        cur.execute("ROLLBACK;")


def teste_eliminar_veiculo():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            """INSERT INTO veiculo (id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado)
               VALUES (NULL, '77-XX-77', 'WBA77777777777777', 'Porsche', '911', 2022, 'Gasolina', 15000, 130000.00, 'Disponível no Stand')
               RETURNING id_veiculo;"""
        )
        id_veic = cur.fetchone()[0]

        cur.execute("CALL eliminar_veiculo(%s);", (id_veic,))
        cur.execute("SELECT COUNT(*) FROM veiculo WHERE id_veiculo = %s;", (id_veic,))
        assert cur.fetchone()[0] == 0, "Erro: O veículo não foi eliminado."
    finally:
        cur.execute("ROLLBACK;")


# 2. INVENTÁRIO E OFICINA (Responsável: Diogo Martins - nº 29990) — 5 Procedimentos
def teste_inserir_componente_peca():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_iva FROM taxa_iva LIMIT 1;")
        id_iva = cur.fetchone()[0]

        cur.execute(
            "CALL inserir_componente_peca(%s, %s, %s, %s, %s, %s);",
            ("PC-TESTE-01", id_iva, "Turbo Garrett G25-660", "Admissão e Turbo", 1850.00, 10)
        )
        cur.execute("SELECT COUNT(*) FROM componente_peca WHERE cod_peca = 'PC-TESTE-01';")
        assert cur.fetchone()[0] == 1, "Erro: A peça não foi inserida no inventário."
    finally:
        cur.execute("ROLLBACK;")


def teste_eliminar_componente_peca():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_iva FROM taxa_iva LIMIT 1;")
        id_iva = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO componente_peca (cod_peca, id_iva, designacao, categoria, preco_unitario, stock) VALUES ('PC-DEL-01', %s, 'Peça Remover', 'Filtros e Óleos', 20.00, 5);",
            (id_iva,)
        )

        cur.execute("CALL eliminar_componente_peca(%s);", ("PC-DEL-01",))
        cur.execute("SELECT COUNT(*) FROM componente_peca WHERE cod_peca = 'PC-DEL-01';")
        assert cur.fetchone()[0] == 0, "Erro: A peça não foi eliminada do inventário."
    finally:
        cur.execute("ROLLBACK;")


def teste_atualizar_stock_componente():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_iva FROM taxa_iva LIMIT 1;")
        id_iva = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO componente_peca (cod_peca, id_iva, designacao, categoria, preco_unitario, stock) VALUES ('PC-TESTE-02', %s, 'Filtro Óleo', 'Filtros e Óleos', 15.00, 20);",
            (id_iva,)
        )

        cur.execute("CALL atualizar_stock_componente(%s, %s);", ("PC-TESTE-02", 15))
        cur.execute("SELECT stock FROM componente_peca WHERE cod_peca = 'PC-TESTE-02';")
        assert cur.fetchone()[0] == 35, "Erro: O stock da peça não foi incrementado corretamente."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_servico_oficina():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_cliente FROM cliente LIMIT 1;")
        id_cli = cur.fetchone()[0]
        cur.execute("SELECT id_veiculo FROM veiculo LIMIT 1;")
        id_veic = cur.fetchone()[0]

        cur.execute(
            "CALL inserir_servico_oficina(%s, %s, %s, %s, %s, %s, %s);",
            (id_cli, id_veic, 125000, "Projeto Tuning", "Teste Pytest Reprogramação Stage 2", "Agendado", 150.00)
        )
        cur.execute("SELECT COUNT(*) FROM servico_oficina WHERE descricao_pedido = 'Teste Pytest Reprogramação Stage 2';")
        assert cur.fetchone()[0] == 1, "Erro: O serviço de oficina não foi agendado."
    finally:
        cur.execute("ROLLBACK;")


def teste_atualizar_estado_servico():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_cliente FROM cliente LIMIT 1;")
        id_cli = cur.fetchone()[0]
        cur.execute("SELECT id_veiculo FROM veiculo LIMIT 1;")
        id_veic = cur.fetchone()[0]
        cur.execute(
            """INSERT INTO servico_oficina (id_cliente, id_veiculo, km_no_registo, tipo_servico, descricao_pedido, valor_mao_obra, estado_servico)
               VALUES (%s, %s, 50000, 'Revisão', 'Revisão Teste Pytest', 80.00, 'Agendado') RETURNING id_servico;""",
            (id_cli, id_veic)
        )
        id_serv = cur.fetchone()[0]

        cur.execute("CALL atualizar_estado_servico(%s, %s);", (id_serv, "Concluído"))
        cur.execute("SELECT COUNT(*) FROM servico_oficina WHERE id_servico = %s AND estado_servico = 'Concluído';", (id_serv,))
        assert cur.fetchone()[0] == 1, "Erro: O estado do serviço não foi atualizado para Concluído."
    finally:
        cur.execute("ROLLBACK;")


# 3. TAXAS E FORNECEDORES (Responsável: Gabriel Soares - nº 29998) — 3 Procedimentos
def teste_inserir_taxa_iva():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            "CALL inserir_taxa_iva(%s, %s);",
            (0.00, "Isento de IVA (Teste Pytest)")
        )
        cur.execute("SELECT COUNT(*) FROM taxa_iva WHERE descricao = 'Isento de IVA (Teste Pytest)';")
        assert cur.fetchone()[0] == 1, "Erro: A taxa de IVA não foi inserida."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_fornecedor():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute(
            "CALL inserir_fornecedor(%s, %s, %s);",
            ("Fornecedor Pytest Lda", "599888777", "232000111")
        )
        cur.execute("SELECT COUNT(*) FROM fornecedor WHERE nif_fornecedor = '599888777';")
        assert cur.fetchone()[0] == 1, "Erro: O fornecedor não foi registado."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_fatura_fornecedor():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_fornecedor FROM fornecedor LIMIT 1;")
        id_forn = cur.fetchone()[0]

        cur.execute(
            "CALL inserir_fatura_fornecedor(%s, %s, CURRENT_DATE);",
            (id_forn, "FT-PYTEST-2026/999")
        )
        cur.execute("SELECT COUNT(*) FROM fatura_fornecedor WHERE num_fatura_origem = 'FT-PYTEST-2026/999';")
        assert cur.fetchone()[0] == 1, "Erro: A fatura de fornecedor não foi registada."
    finally:
        cur.execute("ROLLBACK;")


# 4. FATURAÇÃO E LINHAS DE DETALHE (Responsável: Guilherme Costa - nº 30010) — 7 Procedimentos
def teste_inserir_e_remover_linha_servico():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_servico FROM servico_oficina LIMIT 1;")
        id_serv = cur.fetchone()[0]
        cur.execute("SELECT cod_peca, stock FROM componente_peca WHERE stock >= 5 LIMIT 1;")
        cod_peca, stock_inicial = cur.fetchone()

        cur.execute(
            "CALL inserir_linha_servico(%s, %s, %s);",
            (id_serv, cod_peca, 2)
        )
        cur.execute("SELECT stock FROM componente_peca WHERE cod_peca = %s;", (cod_peca,))
        assert cur.fetchone()[0] == stock_inicial - 2, "Erro: O stock não diminuiu ao adicionar peça ao serviço."

        cur.execute("SELECT MAX(id_linha_servico) FROM linha_servico WHERE id_servico = %s AND cod_peca = %s;", (id_serv, cod_peca))
        id_linha = cur.fetchone()[0]

        cur.execute("CALL remover_linha_servico(%s);", (id_linha,))
        cur.execute("SELECT stock FROM componente_peca WHERE cod_peca = %s;", (cod_peca,))
        assert cur.fetchone()[0] == stock_inicial, "Erro: O stock não foi reposto ao remover a linha de serviço."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_fatura_cliente():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_cliente FROM cliente LIMIT 1;")
        id_cli = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM fatura_cliente WHERE id_cliente = %s;", (id_cli,))
        antes = cur.fetchone()[0]

        cur.execute("CALL inserir_fatura_cliente(%s, %s);", (id_cli, 0.00))

        cur.execute("SELECT COUNT(*) FROM fatura_cliente WHERE id_cliente = %s;", (id_cli,))
        assert cur.fetchone()[0] == antes + 1, "Erro: A fatura de cliente não foi emitida."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_linha_fatura_cliente():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_cliente FROM cliente LIMIT 1;")
        id_cli = cur.fetchone()[0]
        cur.execute("INSERT INTO fatura_cliente (id_cliente, valor_total) VALUES (%s, 0.00) RETURNING num_fatura;", (id_cli,))
        num_fat = cur.fetchone()[0]

        cur.execute("SELECT cod_peca, stock FROM componente_peca WHERE stock >= 5 LIMIT 1;")
        cod_peca, stock_inicial = cur.fetchone()

        cur.execute("CALL inserir_linha_fatura_cliente(%s, %s, %s);", (num_fat, cod_peca, 2))

        cur.execute("SELECT stock FROM componente_peca WHERE cod_peca = %s;", (cod_peca,))
        assert cur.fetchone()[0] == stock_inicial - 2, "Erro: O stock da peça não abateu na venda direta."
        cur.execute("SELECT valor_total FROM fatura_cliente WHERE num_fatura = %s;", (num_fat,))
        assert cur.fetchone()[0] > 0, "Erro: O valor total da fatura não foi recalculado."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_linha_fatura_veiculo():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_cliente FROM cliente LIMIT 1;")
        id_cli = cur.fetchone()[0]
        cur.execute("INSERT INTO fatura_cliente (id_cliente, valor_total) VALUES (%s, 0.00) RETURNING num_fatura;", (id_cli,))
        num_fat = cur.fetchone()[0]

        cur.execute(
            """INSERT INTO veiculo (id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado)
               VALUES (NULL, '66-WW-66', 'WBA66666666666666', 'Mercedes-Benz', 'A45 AMG', 2024, 'Gasolina', 0, 65000.00, 'Disponível no Stand')
               RETURNING id_veiculo;"""
        )
        id_veic = cur.fetchone()[0]

        cur.execute("CALL inserir_linha_fatura_veiculo(%s, %s, %s);", (num_fat, id_veic, 23.00))

        cur.execute("SELECT estado, id_cliente FROM veiculo WHERE id_veiculo = %s;", (id_veic,))
        estado_atual, dono_atual = cur.fetchone()
        assert estado_atual == 'Vendido' and dono_atual == id_cli, "Erro: O veículo não passou para Vendido nem foi associado ao cliente."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_linha_fatura_servico():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_cliente FROM cliente LIMIT 1;")
        id_cli = cur.fetchone()[0]
        cur.execute("SELECT id_veiculo FROM veiculo LIMIT 1;")
        id_veic = cur.fetchone()[0]

        cur.execute(
            """INSERT INTO servico_oficina (id_cliente, id_veiculo, km_no_registo, tipo_servico, descricao_pedido, valor_mao_obra, estado_servico)
               VALUES (%s, %s, 90000, 'Reparação', 'Teste Faturação Serviço', 120.00, 'Concluído') RETURNING id_servico;""",
            (id_cli, id_veic)
        )
        id_serv = cur.fetchone()[0]

        cur.execute("INSERT INTO fatura_cliente (id_cliente, valor_total) VALUES (%s, 0.00) RETURNING num_fatura;", (id_cli,))
        num_fat = cur.fetchone()[0]

        cur.execute("CALL inserir_linha_fatura_servico(%s, %s, %s);", (num_fat, id_serv, 23.00))

        cur.execute("SELECT estado_servico FROM servico_oficina WHERE id_servico = %s;", (id_serv,))
        assert cur.fetchone()[0] == 'Faturado', "Erro: O estado do serviço não passou para Faturado."
    finally:
        cur.execute("ROLLBACK;")


def teste_inserir_linha_fatura_fornecedor():
    cur = connections['postgresql'].cursor()
    cur.execute("BEGIN;")
    try:
        cur.execute("SELECT id_fatura_fornecedor FROM fatura_fornecedor LIMIT 1;")
        id_fat_forn = cur.fetchone()[0]
        cur.execute("SELECT cod_peca, stock FROM componente_peca LIMIT 1;")
        cod_peca, stock_inicial = cur.fetchone()

        cur.execute(
            "CALL inserir_linha_fatura_fornecedor(%s, %s, %s, %s, %s);",
            (id_fat_forn, cod_peca, 10, 25.00, 23.00)
        )
        cur.execute("SELECT stock FROM componente_peca WHERE cod_peca = %s;", (cod_peca,))
        assert cur.fetchone()[0] == stock_inicial + 10, "Erro: O stock não foi incrementado após compra ao fornecedor."
    finally:
        cur.execute("ROLLBACK;")