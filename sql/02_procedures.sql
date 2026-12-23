-- 1. CLIENTES E VEÍCULOS (Responsável: André Correia)
CREATE OR REPLACE PROCEDURE inserir_cliente(
    p_nome VARCHAR,
    p_nif VARCHAR,
    p_telemovel VARCHAR,
    p_email VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM cliente WHERE nif = p_nif) THEN
        RAISE EXCEPTION 'Este NIF já se encontra registado no sistema.';
    END IF;

    IF EXISTS (SELECT 1 FROM cliente WHERE LOWER(email) = LOWER(p_email)) THEN
        RAISE EXCEPTION 'Este email já se encontra registado no sistema.';
    END IF;

    INSERT INTO cliente (nome, nif, telemovel, email)
    VALUES (p_nome, p_nif, p_telemovel, p_email);
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_cliente(
    p_id_cliente INT,
    p_nome VARCHAR,
    p_nif VARCHAR,
    p_telemovel VARCHAR,
    p_email VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM cliente WHERE nif = p_nif AND id_cliente <> p_id_cliente) THEN
        RAISE EXCEPTION 'Já existe outro cliente registado com o NIF %.', p_nif;
    END IF;

    IF p_email IS NOT NULL AND TRIM(p_email) <> '' AND EXISTS (
        SELECT 1 FROM cliente WHERE LOWER(email) = LOWER(p_email) AND id_cliente <> p_id_cliente
    ) THEN
        RAISE EXCEPTION 'Já existe outro cliente registado com o e-mail %.', p_email;
    END IF;

    UPDATE cliente
    SET nome = p_nome, nif = p_nif, telemovel = p_telemovel, email = p_email
    WHERE id_cliente = p_id_cliente;

    UPDATE utilizador_app
    SET nome_completo = p_nome
    WHERE id_cliente = p_id_cliente;
END;
$$;

CREATE OR REPLACE PROCEDURE eliminar_cliente(p_id_cliente INT)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    DELETE FROM utilizador_app WHERE id_cliente = p_id_cliente;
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
SECURITY DEFINER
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
SECURITY DEFINER
AS $$
BEGIN
    UPDATE veiculo SET estado = p_novo_estado WHERE id_veiculo = p_id_veiculo;
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_veiculo(
    p_id_veiculo INT,
    p_id_cliente INT,
    p_matricula VARCHAR,
    p_vin VARCHAR,
    p_marca VARCHAR,
    p_modelo VARCHAR,
    p_ano_fabrico INT,
    p_combustivel VARCHAR,
    p_quilometragem INT,
    p_preco NUMERIC,
    p_estado VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM veiculo
        WHERE (UPPER(matricula) = UPPER(p_matricula) OR UPPER(vin) = UPPER(p_vin))
          AND id_veiculo <> p_id_veiculo
    ) THEN
        RAISE EXCEPTION 'A matrícula ou o VIN introduzido já se encontra registado noutra viatura.';
    END IF;

    UPDATE veiculo
    SET id_cliente = p_id_cliente,
        matricula = UPPER(p_matricula),
        vin = UPPER(p_vin),
        marca = p_marca,
        modelo = p_modelo,
        ano_fabrico = p_ano_fabrico,
        combustivel = p_combustivel,
        quilometragem_atual = p_quilometragem,
        preco_venda = p_preco,
        estado = p_estado
    WHERE id_veiculo = p_id_veiculo;
END;
$$;

CREATE OR REPLACE FUNCTION fn_registar_veiculo_externo_cliente(
    p_id_cliente INT,
    p_matricula VARCHAR,
    p_vin VARCHAR,
    p_marca VARCHAR,
    p_modelo VARCHAR,
    p_ano_fabrico INT,
    p_combustivel VARCHAR,
    p_km INT DEFAULT 0
)
RETURNS INT
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_id_veiculo INT;
BEGIN
    IF EXISTS (SELECT 1 FROM veiculo WHERE matricula = p_matricula OR vin = p_vin) THEN
        RAISE EXCEPTION 'A matrícula ou o VIN introduzido já se encontra registado no sistema.';
    END IF;

    INSERT INTO veiculo (
        id_cliente, matricula, vin, marca, modelo,
        ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado
    )
    VALUES (
        p_id_cliente, p_matricula, p_vin, p_marca, p_modelo,
        p_ano_fabrico, p_combustivel, GREATEST(COALESCE(p_km, 0), 0), NULL, 'Cliente Exterior'
    )
    RETURNING id_veiculo INTO v_id_veiculo;

    RETURN v_id_veiculo;
END;
$$;

CREATE OR REPLACE PROCEDURE eliminar_veiculo(p_id_veiculo INT)
LANGUAGE plpgsql
SECURITY DEFINER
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
    IF EXISTS (SELECT 1 FROM componente_peca WHERE UPPER(cod_peca) = UPPER(p_cod_peca)) THEN
        RAISE EXCEPTION 'Já existe uma peça registada com o código %. Utilize a opção "+ Stock" para aumentar a quantidade.', p_cod_peca;
    END IF;

    IF EXISTS (SELECT 1 FROM componente_peca WHERE LOWER(designacao) = LOWER(p_designacao)) THEN
        RAISE EXCEPTION 'Já existe uma peça registada com a designação "%". Utilize a opção "+ Stock" na peça existente.', p_designacao;
    END IF;

    INSERT INTO componente_peca (cod_peca, id_iva, designacao, categoria, preco_unitario, stock)
    VALUES (UPPER(p_cod_peca), p_id_iva, p_designacao, p_categoria, p_preco, p_stock);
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
SECURITY DEFINER
AS $$
BEGIN
    IF p_qtd_adicionar <= 0 THEN
        RAISE EXCEPTION 'A quantidade a adicionar ao stock tem de ser positiva.';
    END IF;

    UPDATE componente_peca
    SET stock = stock + p_qtd_adicionar
    WHERE UPPER(cod_peca) = UPPER(p_cod_peca);
END;
$$;

-- Atualiza apenas dados futuros da peça; faturas e linhas de serviço antigas mantêm o preço e IVA congelados
CREATE OR REPLACE PROCEDURE atualizar_componente_peca(
    p_cod_peca VARCHAR,
    p_id_iva INT,
    p_designacao VARCHAR,
    p_categoria VARCHAR,
    p_preco NUMERIC,
    p_stock INT,
    p_stock_seguranca INT
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM componente_peca
        WHERE LOWER(designacao) = LOWER(p_designacao)
          AND UPPER(cod_peca) <> UPPER(p_cod_peca)
    ) THEN
        RAISE EXCEPTION 'Já existe outra peça registada com a designação "%".', p_designacao;
    END IF;

    UPDATE componente_peca
    SET id_iva = p_id_iva,
        designacao = p_designacao,
        categoria = p_categoria,
        preco_unitario = p_preco,
        stock = p_stock,
        stock_seguranca = p_stock_seguranca
    WHERE UPPER(cod_peca) = UPPER(p_cod_peca);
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
SECURITY DEFINER
AS $$
BEGIN
    INSERT INTO servico_oficina (id_cliente, id_veiculo, km_no_registo, tipo_servico, descricao_pedido, estado_servico, valor_mao_obra)
    VALUES (p_id_cliente, p_id_veiculo, p_km, p_tipo, p_descricao, p_estado, p_valor_mao_obra);

    UPDATE veiculo SET quilometragem_atual = p_km WHERE id_veiculo = p_id_veiculo;
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_estado_servico(p_id_servico INT, p_novo_estado VARCHAR)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    UPDATE servico_oficina SET estado_servico = p_novo_estado WHERE id_servico = p_id_servico;
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_mao_obra_servico(
    p_id_servico INT,
    p_valor_mao_obra NUMERIC
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF p_valor_mao_obra < 0 THEN
        RAISE EXCEPTION 'O valor da mão de obra não pode ser negativo.';
    END IF;
    UPDATE servico_oficina SET valor_mao_obra = p_valor_mao_obra WHERE id_servico = p_id_servico;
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
SECURITY DEFINER
AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM fornecedor WHERE nif_fornecedor = p_nif) THEN
        RAISE EXCEPTION 'Este NIF de fornecedor já se encontra registado.';
    END IF;

    IF EXISTS (SELECT 1 FROM fornecedor WHERE LOWER(nome_empresa) = LOWER(p_nome)) THEN
        RAISE EXCEPTION 'Já existe um fornecedor registado com o nome "%".', p_nome;
    END IF;

    INSERT INTO fornecedor (nome_empresa, nif_fornecedor, contacto) VALUES (p_nome, p_nif, p_contacto);
END;
$$;

CREATE OR REPLACE PROCEDURE atualizar_fornecedor(
    p_id_fornecedor INT,
    p_nome VARCHAR,
    p_nif VARCHAR,
    p_contacto VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM fornecedor
        WHERE nif_fornecedor = p_nif AND id_fornecedor <> p_id_fornecedor
    ) THEN
        RAISE EXCEPTION 'Já existe outro fornecedor registado com o NIF %.', p_nif;
    END IF;

    IF EXISTS (
        SELECT 1 FROM fornecedor
        WHERE LOWER(nome_empresa) = LOWER(p_nome) AND id_fornecedor <> p_id_fornecedor
    ) THEN
        RAISE EXCEPTION 'Já existe outro fornecedor registado com o nome "%".', p_nome;
    END IF;

    UPDATE fornecedor
    SET nome_empresa = p_nome,
        nif_fornecedor = p_nif,
        contacto = p_contacto
    WHERE id_fornecedor = p_id_fornecedor;
END;
$$;

CREATE OR REPLACE PROCEDURE eliminar_fornecedor(p_id_fornecedor INT)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    DELETE FROM fornecedor WHERE id_fornecedor = p_id_fornecedor;
END;
$$;

CREATE OR REPLACE PROCEDURE inserir_fatura_fornecedor(
    p_id_fornecedor INT,
    p_num_origem VARCHAR,
    p_data DATE
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    INSERT INTO fatura_fornecedor (id_fornecedor, num_fatura_origem, data_recepcao)
    VALUES (p_id_fornecedor, p_num_origem, p_data);
END;
$$;

CREATE OR REPLACE FUNCTION fn_criar_fatura_fornecedor(
    p_id_fornecedor INT,
    p_num_origem VARCHAR,
    p_data DATE
)
RETURNS INT
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_id_fatura INT;
    v_num_origem VARCHAR(50);
BEGIN
    v_num_origem := NULLIF(TRIM(p_num_origem), '');
    IF v_num_origem IS NULL THEN
        SELECT 'FT-FORN-' || TO_CHAR(CURRENT_DATE, 'YYYY') || '/' || LPAD((COALESCE(MAX(id_fatura_fornecedor), 0) + 1)::TEXT, 5, '0')
        INTO v_num_origem
        FROM fatura_fornecedor;
    ELSIF EXISTS (
        SELECT 1 FROM fatura_fornecedor
        WHERE id_fornecedor = p_id_fornecedor
          AND LOWER(num_fatura_origem) = LOWER(v_num_origem)
    ) THEN
        RAISE EXCEPTION 'Já existe uma fatura com o número "%" para este fornecedor.', v_num_origem;
    END IF;

    INSERT INTO fatura_fornecedor (id_fornecedor, num_fatura_origem, data_recepcao, valor_total_fornecedor)
    VALUES (p_id_fornecedor, v_num_origem, COALESCE(p_data, CURRENT_DATE), 0.00)
    RETURNING id_fatura_fornecedor INTO v_id_fatura;

    RETURN v_id_fatura;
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
SECURITY DEFINER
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
SECURITY DEFINER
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
SECURITY DEFINER
AS $$
BEGIN
    INSERT INTO fatura_cliente (id_cliente, valor_total)
    VALUES (p_id_cliente, p_valor_total);
END;
$$;

CREATE OR REPLACE FUNCTION fn_criar_fatura_cliente(p_id_cliente INT)
RETURNS INT
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_num_fatura INT;
BEGIN
    INSERT INTO fatura_cliente (id_cliente, valor_total)
    VALUES (p_id_cliente, 0.00)
    RETURNING num_fatura INTO v_num_fatura;

    RETURN v_num_fatura;
END;
$$;

-- Linha de PEÇA na fatura
CREATE OR REPLACE PROCEDURE inserir_linha_fatura_cliente(
    p_num_fatura INT,
    p_cod_peca VARCHAR,
    p_quantidade INT
)
LANGUAGE plpgsql
SECURITY DEFINER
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
SECURITY DEFINER
AS $$
DECLARE
    v_preco NUMERIC(10,2);
    v_estado VARCHAR(25);
    v_id_cliente INT;
BEGIN
    SELECT preco_venda, estado INTO v_preco, v_estado FROM veiculo WHERE id_veiculo = p_id_veiculo;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Viatura #% não encontrada.', p_id_veiculo;
    END IF;
    IF v_estado = 'Vendido' THEN
        RAISE EXCEPTION 'Esta viatura já foi vendida e não está disponível para compra.';
    END IF;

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

-- Linha de SERVIÇO DE OFICINA (mão de obra + linhas discriminadas das peças gastas) na fatura
CREATE OR REPLACE PROCEDURE inserir_linha_fatura_servico(
    p_num_fatura INT,
    p_id_servico INT,
    p_taxa_iva NUMERIC DEFAULT 23.00
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_mao_obra NUMERIC(10,2);
BEGIN
    SELECT COALESCE(so.valor_mao_obra, 0)
    INTO v_mao_obra
    FROM servico_oficina so
    WHERE so.id_servico = p_id_servico;

    -- 1. Linha da Mão de Obra do serviço/tuning
    INSERT INTO linha_fatura_cliente (num_fatura, id_servico, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    VALUES (p_num_fatura, p_id_servico, 1, v_mao_obra, p_taxa_iva);

    -- 2. Linhas individuais de cada peça aplicada no serviço (sem voltar a descontar stock)
    INSERT INTO linha_fatura_cliente (num_fatura, cod_peca, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    SELECT p_num_fatura, ls.cod_peca, ls.quantidade_usada, ls.preco_aplicado, ls.taxa_iva_aplicada
    FROM linha_servico ls
    WHERE ls.id_servico = p_id_servico;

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
SECURITY DEFINER
AS $$
BEGIN
    IF p_quantidade <= 0 THEN
        RAISE EXCEPTION 'A quantidade comprada tem de ser superior a zero.';
    END IF;

    INSERT INTO linha_fatura_fornecedor (id_fatura_fornecedor, cod_peca, quantidade_comprada, preco_custo_unitario, taxa_iva_aplicada)
    VALUES (p_id_fatura_fornecedor, UPPER(p_cod_peca), p_quantidade, p_preco_custo, p_taxa_iva);

    UPDATE componente_peca SET stock = stock + p_quantidade WHERE UPPER(cod_peca) = UPPER(p_cod_peca);

    UPDATE fatura_fornecedor
    SET valor_total_fornecedor = (
        SELECT COALESCE(SUM(quantidade_comprada * preco_custo_unitario), 0)
        FROM linha_fatura_fornecedor
        WHERE id_fatura_fornecedor = p_id_fatura_fornecedor
    )
    WHERE id_fatura_fornecedor = p_id_fatura_fornecedor;
END;
$$;