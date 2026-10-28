-- FICHEIRO 2: Stored Procedures e Funções Armazenadas (PostgreSQL)

-- ----------------------------------------------------------------------------
-- PROCEDIMENTOS: CLIENTES E VEÍCULOS (Responsável: André Correia)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE inserir_cliente(
    p_nome VARCHAR,
    p_nif VARCHAR,
    p_telemovel VARCHAR,
    p_email VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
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
    p_km INT,
    p_preco NUMERIC,
    p_estado VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO veiculo (id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado)
    VALUES (p_id_cliente, p_matricula, p_vin, p_marca, p_modelo, p_ano_fabrico, p_combustivel, p_km, p_preco, p_estado);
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


-- ----------------------------------------------------------------------------
-- PROCEDIMENTOS: INVENTÁRIO E OFICINA (Responsável: Diogo Martins)
-- ----------------------------------------------------------------------------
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
    p_descricao TEXT
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO servico_oficina (id_cliente, id_veiculo, km_no_registo, tipo_servico, descricao_pedido)
    VALUES (p_id_cliente, p_id_veiculo, p_km, p_tipo, p_descricao);
    
    -- Atualiza a quilometragem atual do veículo no registo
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


-- ----------------------------------------------------------------------------
-- PROCEDIMENTOS: TAXAS E FORNECEDORES (Responsável: Gabriel Soares)
-- ----------------------------------------------------------------------------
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


-- ----------------------------------------------------------------------------
-- PROCEDIMENTOS: FATURAÇÃO E LINHAS COM ABATE DE STOCK (Responsável: Guilherme Costa)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE inserir_fatura_cliente(
    p_id_cliente INT,
    p_id_servico INT,
    p_id_veiculo INT,
    p_valor_total NUMERIC
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO fatura_cliente (id_cliente, id_servico, id_veiculo, valor_total)
    VALUES (p_id_cliente, p_id_servico, p_id_veiculo, p_valor_total);
END;
$$;

-- Inserir linha na oficina com diminuição automática de stock
CREATE OR REPLACE PROCEDURE inserir_linha_servico(
    p_id_servico INT,
    p_cod_peca VARCHAR,
    p_quantidade INT
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO linha_servico (id_servico, cod_peca, quantidade_usada, preco_aplicado, taxa_iva_aplicada)
    VALUES (p_id_servico, p_cod_peca, p_quantidade, 0, 0); -- Triggers irão congelar os valores

    -- Abate automático no inventário
    UPDATE componente_peca SET stock = stock - p_quantidade WHERE cod_peca = p_cod_peca;
END;
$$;

-- Remover linha da oficina com reposição automática de stock
CREATE OR REPLACE PROCEDURE remover_linha_servico(p_id_linha INT)
LANGUAGE plpgsql
AS $$
DECLARE
    v_cod_peca VARCHAR(20);
    v_qtd INT;
BEGIN
    SELECT cod_peca, quantidade_usada INTO v_cod_peca, v_qtd FROM linha_servico WHERE id_linha_servico = p_id_linha;
    
    DELETE FROM linha_servico WHERE id_linha_servico = p_id_linha;
    
    -- Reposição no inventário
    UPDATE componente_peca SET stock = stock + v_qtd WHERE cod_peca = v_cod_peca;
END;
$$;

-- Inserir linha de fatura de cliente (Venda direta com abate de stock)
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
BEGIN
    SELECT cp.preco_unitario, ti.percentagem INTO v_preco, v_iva
    FROM componente_peca cp
    JOIN taxa_iva ti ON cp.id_iva = ti.id_iva
    WHERE cp.cod_peca = p_cod_peca;

    INSERT INTO linha_fatura_cliente (num_fatura, cod_peca, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    VALUES (p_num_fatura, p_cod_peca, p_quantidade, v_preco, v_iva);

    -- Abate automático no inventário
    UPDATE componente_peca SET stock = stock - p_quantidade WHERE cod_peca = p_cod_peca;
END;
$$;

-- Inserir lote de compras a fornecedor (Incremento automático de stock)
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

    -- Reposição/Incremento automático de stock no inventário
    UPDATE componente_peca SET stock = stock + p_quantidade WHERE cod_peca = p_cod_peca;
END;
$$;