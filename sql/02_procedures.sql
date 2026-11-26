-- 1. CLIENTES E VEÍCULOS (Responsável: André Correia)
CREATE OR REPLACE PROCEDURE inserir_cliente(
    p_nome VARCHAR,
    p_nif VARCHAR,
    p_telemovel VARCHAR,
    p_email VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM cliente WHERE nif = p_nif) THEN
        RAISE EXCEPTION 'Este NIF já se encontra registado no sistema.';
    END IF;

    INSERT INTO cliente (nome, nif, telemovel, email)
    VALUES (p_nome, p_nif, p_telemovel, p_email);
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_cliente(
    p_id_cliente INT,
    p_nome VARCHAR,
    p_telemovel VARCHAR,
    p_email VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE cliente
    SET nome = p_nome, telemovel = p_telemovel, email = p_email
    WHERE id_cliente = p_id_cliente;
END;
$$;

CREATE OR REPLACE PROCEDURE eliminar_cliente(p_id_cliente INT)
LANGUAGE plpgsql
AS $$
BEGIN
    DELETE FROM cliente WHERE id_cliente = p_id_cliente;
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_veiculo(
    p_id_cliente INT,
    p_matricula VARCHAR,
    p_vin VARCHAR,
    p_marca VARCHAR,
    p_modelo VARCHAR,
    p_ano_fabrico INT,
    p_combustivel VARCHAR,
    p_preco NUMERIC,
    p_estado VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM veiculo WHERE matricula = p_matricula OR vin = p_vin) THEN
        RAISE EXCEPTION 'A matrícula ou o VIN introduzido já se encontra registado.';
    END IF;

    INSERT INTO veiculo (
        id_cliente, matricula, vin, marca, modelo,
        ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado
    )
    VALUES (
        p_id_cliente, p_matricula, p_vin, p_marca, p_modelo,
        p_ano_fabrico, p_combustivel, 0, p_preco, p_estado
    );
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_estado_veiculo(p_id_veiculo INT, p_novo_estado VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE veiculo SET estado = p_novo_estado WHERE id_veiculo = p_id_veiculo;
END;
$$;

CREATE OR REPLACE PROCEDURE eliminar_veiculo(p_id_veiculo INT)
LANGUAGE plpgsql
AS $$
BEGIN
    DELETE FROM veiculo WHERE id_veiculo = p_id_veiculo;
END;
$$;

-- 2. INVENTÁRIO E OFICINA (Responsável: Diogo Martins)
CREATE OR REPLACE PROCEDURE inserir_componente_peca(
    p_cod_peca VARCHAR,
    p_id_iva INT,
    p_designacao VARCHAR,
    p_categoria VARCHAR,
    p_preco NUMERIC,
    p_stock INT
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO componente_peca (cod_peca, id_iva, designacao, categoria, preco_unitario, stock)
    VALUES (p_cod_peca, p_id_iva, p_designacao, p_categoria, p_preco, p_stock);
END;
$$;

CREATE OR REPLACE PROCEDURE eliminar_componente_peca(p_cod_peca VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    DELETE FROM componente_peca WHERE cod_peca = p_cod_peca;
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_stock_componente(p_cod_peca VARCHAR, p_qtd_adicionar INT)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE componente_peca
    SET stock = stock + p_qtd_adicionar
    WHERE cod_peca = p_cod_peca;
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_servico_oficina(
    p_id_cliente INT,
    p_id_veiculo INT,
    p_km INT,
    p_tipo VARCHAR,
    p_descricao VARCHAR,
    p_estado VARCHAR DEFAULT 'Agendado',
    p_valor_mao_obra NUMERIC DEFAULT 0.00
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO servico_oficina (id_cliente, id_veiculo, km_no_registo, tipo_servico, descricao_pedido, estado_servico, valor_mao_obra)
    VALUES (p_id_cliente, p_id_veiculo, p_km, p_tipo, p_descricao, p_estado, p_valor_mao_obra);

    UPDATE veiculo SET quilometragem_atual = p_km WHERE id_veiculo = p_id_veiculo;
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_estado_servico(p_id_servico INT, p_novo_estado VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE servico_oficina SET estado_servico = p_novo_estado WHERE id_servico = p_id_servico;
END;
$$;

-- 3. TAXAS E FORNECEDORES (Responsável: Gabriel Soares)
CREATE OR REPLACE PROCEDURE inserir_taxa_iva(p_percentagem NUMERIC, p_descricao VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO taxa_iva (percentagem, descricao) VALUES (p_percentagem, p_descricao);
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_fornecedor(p_nome VARCHAR, p_nif VARCHAR, p_contacto VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM fornecedor WHERE nif_fornecedor = p_nif) THEN
        RAISE EXCEPTION 'Este NIF de fornecedor já se encontra registado.';
    END IF;

    INSERT INTO fornecedor (nome_empresa, nif_fornecedor, contacto) VALUES (p_nome, p_nif, p_contacto);
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_fatura_fornecedor(
    p_id_fornecedor INT,
    p_num_origem VARCHAR,
    p_data DATE
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO fatura_fornecedor (id_fornecedor, num_fatura_origem, data_recepcao)
    VALUES (p_id_fornecedor, p_num_origem, p_data);
END;
$$;

-- 4. FATURAÇÃO E LINHAS DE DETALHE (Responsável: Guilherme Costa)
-- Congela preço e IVA diretamente no procedimento (sem necessidade de Triggers)
CREATE OR REPLACE PROCEDURE inserir_linha_servico(
    p_id_servico INT,
    p_cod_peca VARCHAR,
    p_quantidade INT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_preco NUMERIC(10,2);
    v_iva NUMERIC(4,2);
    v_stock INT;
BEGIN
    SELECT cp.preco_unitario, ti.percentagem, cp.stock
    INTO v_preco, v_iva, v_stock
    FROM componente_peca cp
    JOIN taxa_iva ti ON cp.id_iva = ti.id_iva
    WHERE cp.cod_peca = p_cod_peca;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Componente % não encontrado no inventário.', p_cod_peca;
    END IF;

    IF v_stock < p_quantidade THEN
        RAISE EXCEPTION 'Stock insuficiente para a peça % (disponível: %).', p_cod_peca, v_stock;
    END IF;

    INSERT INTO linha_servico (id_servico, cod_peca, quantidade_usada, preco_aplicado, taxa_iva_aplicada)
    VALUES (p_id_servico, p_cod_peca, p_quantidade, v_preco, v_iva);

    UPDATE componente_peca SET stock = stock - p_quantidade WHERE cod_peca = p_cod_peca;
END;
$$;

CREATE OR REPLACE PROCEDURE remover_linha_servico(p_id_linha INT)
LANGUAGE plpgsql
AS $$
DECLARE
    v_cod_peca VARCHAR(20);
    v_qtd INT;
BEGIN
    SELECT cod_peca, quantidade_usada INTO v_cod_peca, v_qtd FROM linha_servico WHERE id_linha_servico = p_id_linha;
    DELETE FROM linha_servico WHERE id_linha_servico = p_id_linha;
    UPDATE componente_peca SET stock = stock + v_qtd WHERE cod_peca = v_cod_peca;
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_fatura_cliente(
    p_id_cliente INT,
    p_valor_total NUMERIC DEFAULT 0.00
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO fatura_cliente (id_cliente, valor_total)
    VALUES (p_id_cliente, p_valor_total);
END;
$$;

-- Linha de PEÇA na fatura
CREATE OR REPLACE PROCEDURE inserir_linha_fatura_cliente(
    p_num_fatura INT,
    p_cod_peca VARCHAR,
    p_quantidade INT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_preco NUMERIC(10,2);
    v_iva NUMERIC(4,2);
    v_stock INT;
BEGIN
    SELECT cp.preco_unitario, ti.percentagem, cp.stock
    INTO v_preco, v_iva, v_stock
    FROM componente_peca cp
    JOIN taxa_iva ti ON cp.id_iva = ti.id_iva
    WHERE cp.cod_peca = p_cod_peca;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Peça % não encontrada.', p_cod_peca;
    END IF;

    IF v_stock < p_quantidade THEN
        RAISE EXCEPTION 'Stock insuficiente para a peça % (disponível: %).', p_cod_peca, v_stock;
    END IF;

    INSERT INTO linha_fatura_cliente (num_fatura, cod_peca, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    VALUES (p_num_fatura, p_cod_peca, p_quantidade, v_preco, v_iva);

    UPDATE componente_peca SET stock = stock - p_quantidade WHERE cod_peca = p_cod_peca;

    UPDATE fatura_cliente
    SET valor_total = (
        SELECT COALESCE(SUM(quantidade * preco_aplicado_linha * (1 + taxa_iva_aplicada / 100.0)), 0)
        FROM linha_fatura_cliente
        WHERE num_fatura = p_num_fatura
    )
    WHERE num_fatura = p_num_fatura;
END;
$$;

-- Linha de VEÍCULO na fatura
CREATE OR REPLACE PROCEDURE inserir_linha_fatura_veiculo(
    p_num_fatura INT,
    p_id_veiculo INT,
    p_taxa_iva NUMERIC DEFAULT 23.00
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_preco NUMERIC(10,2);
    v_id_cliente INT;
BEGIN
    SELECT preco_venda INTO v_preco FROM veiculo WHERE id_veiculo = p_id_veiculo;
    SELECT id_cliente INTO v_id_cliente FROM fatura_cliente WHERE num_fatura = p_num_fatura;

    INSERT INTO linha_fatura_cliente (num_fatura, id_veiculo, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    VALUES (p_num_fatura, p_id_veiculo, 1, COALESCE(v_preco, 0), p_taxa_iva);

    UPDATE veiculo SET estado = 'Vendido', id_cliente = v_id_cliente WHERE id_veiculo = p_id_veiculo;

    UPDATE fatura_cliente
    SET valor_total = (
        SELECT COALESCE(SUM(quantidade * preco_aplicado_linha * (1 + taxa_iva_aplicada / 100.0)), 0)
        FROM linha_fatura_cliente
        WHERE num_fatura = p_num_fatura
    )
    WHERE num_fatura = p_num_fatura;
END;
$$;

-- Linha de SERVIÇO DE OFICINA (mão de obra + soma das peças gastas) na fatura
CREATE OR REPLACE PROCEDURE inserir_linha_fatura_servico(
    p_num_fatura INT,
    p_id_servico INT,
    p_taxa_iva NUMERIC DEFAULT 23.00
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_servico NUMERIC(10,2);
BEGIN
    SELECT COALESCE(so.valor_mao_obra, 0) + COALESCE((
        SELECT SUM(ls.quantidade_usada * ls.preco_aplicado)
        FROM linha_servico ls
        WHERE ls.id_servico = p_id_servico
    ), 0)
    INTO v_total_servico
    FROM servico_oficina so
    WHERE so.id_servico = p_id_servico;

    INSERT INTO linha_fatura_cliente (num_fatura, id_servico, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    VALUES (p_num_fatura, p_id_servico, 1, v_total_servico, p_taxa_iva);

    UPDATE servico_oficina SET estado_servico = 'Faturado' WHERE id_servico = p_id_servico;

    UPDATE fatura_cliente
    SET valor_total = (
        SELECT COALESCE(SUM(quantidade * preco_aplicado_linha * (1 + taxa_iva_aplicada / 100.0)), 0)
        FROM linha_fatura_cliente
        WHERE num_fatura = p_num_fatura
    )
    WHERE num_fatura = p_num_fatura;
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_linha_fatura_fornecedor(
    p_id_fatura_fornecedor INT,
    p_cod_peca VARCHAR,
    p_quantidade INT,
    p_preco_custo NUMERIC,
    p_taxa_iva NUMERIC
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO linha_fatura_fornecedor (id_fatura_fornecedor, cod_peca, quantidade_comprada, preco_custo_unitario, taxa_iva_aplicada)
    VALUES (p_id_fatura_fornecedor, p_cod_peca, p_quantidade, p_preco_custo, p_taxa_iva);

    UPDATE componente_peca SET stock = stock + p_quantidade WHERE cod_peca = p_cod_peca;

    UPDATE fatura_fornecedor
    SET valor_total_fornecedor = (
        SELECT COALESCE(SUM(quantidade_comprada * preco_custo_unitario * (1 + taxa_iva_aplicada / 100.0)), 0)
        FROM linha_fatura_fornecedor
        WHERE id_fatura_fornecedor = p_id_fatura_fornecedor
    )
    WHERE id_fatura_fornecedor = p_id_fatura_fornecedor;
END;
$$;