-- ============================================================================
-- 08_utilizadores_login.sql
-- Tabela de contas de acesso da aplicação, funções de autenticação/registo
-- e contas iniciais para cada perfil RBAC (cliente, comercial, mecanico, admin).
-- ============================================================================

DROP TABLE IF EXISTS utilizador_app CASCADE;

CREATE TABLE utilizador_app (
    id_utilizador INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(100) NOT NULL,
    nome_completo VARCHAR(150) NOT NULL,
    perfil VARCHAR(20) NOT NULL CHECK (perfil IN ('cliente', 'comercial', 'mecanico', 'admin')),
    id_cliente INT REFERENCES cliente(id_cliente) ON DELETE SET NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE
);

-- Índice B-Tree no username (já garantido pelo UNIQUE, mas explícito para pesquisa)
-- Função de autenticação executada pelo perfil público (u26al8a) com SECURITY DEFINER
DROP FUNCTION IF EXISTS fn_autenticar_utilizador(VARCHAR, VARCHAR);
CREATE OR REPLACE FUNCTION fn_autenticar_utilizador(
    p_username VARCHAR,
    p_password VARCHAR
)
RETURNS TABLE (
    id_utilizador INT,
    username VARCHAR,
    nome_completo VARCHAR,
    perfil VARCHAR,
    id_cliente INT
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    RETURN QUERY
    SELECT
        u.id_utilizador,
        u.username,
        u.nome_completo,
        u.perfil,
        u.id_cliente
    FROM utilizador_app u
    WHERE u.username = p_username
      AND u.password = p_password
      AND u.ativo = TRUE;
END;
$$;

-- Procedimento de auto-registo de novo cliente (cria registo em cliente + utilizador_app)
DROP PROCEDURE IF EXISTS registar_utilizador_cliente(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR);
CREATE OR REPLACE PROCEDURE registar_utilizador_cliente(
    p_nome VARCHAR,
    p_nif VARCHAR,
    p_telemovel VARCHAR,
    p_email VARCHAR,
    p_username VARCHAR,
    p_password VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_id_cliente INT;
    v_id_por_nif INT;
    v_id_por_email INT;
BEGIN
    IF EXISTS (SELECT 1 FROM utilizador_app WHERE username = p_username) THEN
        RAISE EXCEPTION 'O nome de utilizador "%" já está em uso.', p_username;
    END IF;

    SELECT id_cliente INTO v_id_por_nif FROM cliente WHERE nif = p_nif LIMIT 1;
    SELECT id_cliente INTO v_id_por_email FROM cliente WHERE LOWER(email) = LOWER(p_email) LIMIT 1;

    IF v_id_por_nif IS NOT NULL AND v_id_por_email IS NOT NULL AND v_id_por_nif = v_id_por_email THEN
        IF EXISTS (SELECT 1 FROM utilizador_app WHERE id_cliente = v_id_por_nif) THEN
            RAISE EXCEPTION 'Já existe uma conta de acesso associada a este cliente.';
        END IF;
        UPDATE cliente
        SET nome = p_nome, telemovel = p_telemovel
        WHERE id_cliente = v_id_por_nif;
        v_id_cliente := v_id_por_nif;
    ELSIF v_id_por_email IS NOT NULL AND v_id_por_nif IS NULL THEN
        IF EXISTS (SELECT 1 FROM utilizador_app WHERE id_cliente = v_id_por_email) THEN
            RAISE EXCEPTION 'Já existe uma conta de acesso associada a este email.';
        END IF;
        UPDATE cliente
        SET nome = p_nome, nif = p_nif, telemovel = p_telemovel
        WHERE id_cliente = v_id_por_email;
        v_id_cliente := v_id_por_email;
    ELSIF v_id_por_nif IS NOT NULL THEN
        RAISE EXCEPTION 'Já existe um cliente registado com o NIF %.', p_nif;
    ELSIF v_id_por_email IS NOT NULL THEN
        RAISE EXCEPTION 'Já existe um cliente registado com o email %.', p_email;
    ELSE
        INSERT INTO cliente (nome, nif, telemovel, email)
        VALUES (p_nome, p_nif, p_telemovel, p_email)
        RETURNING id_cliente INTO v_id_cliente;
    END IF;

    INSERT INTO utilizador_app (username, password, nome_completo, perfil, id_cliente)
    VALUES (p_username, p_password, p_nome, 'cliente', v_id_cliente);
END;
$$;

DROP FUNCTION IF EXISTS fn_verificar_ficha_cliente_por_email(VARCHAR);
CREATE OR REPLACE FUNCTION fn_verificar_ficha_cliente_por_email(p_email VARCHAR)
RETURNS TABLE (
    existe_ficha BOOLEAN,
    tem_conta BOOLEAN,
    nome VARCHAR,
    nif CHAR(9),
    telemovel VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_id INT;
    v_nome VARCHAR;
    v_nif CHAR(9);
    v_tel VARCHAR;
    v_tem_conta BOOLEAN := FALSE;
BEGIN
    SELECT c.id_cliente, c.nome, c.nif, c.telemovel
    INTO v_id, v_nome, v_nif, v_tel
    FROM cliente c
    WHERE LOWER(c.email) = LOWER(p_email)
    LIMIT 1;

    IF v_id IS NULL THEN
        RETURN QUERY SELECT FALSE, FALSE, NULL::VARCHAR, NULL::CHAR(9), NULL::VARCHAR;
        RETURN;
    END IF;

    SELECT EXISTS (SELECT 1 FROM utilizador_app u WHERE u.id_cliente = v_id) INTO v_tem_conta;
    IF v_tem_conta THEN
        RETURN QUERY SELECT TRUE, TRUE, NULL::VARCHAR, NULL::CHAR(9), NULL::VARCHAR;
    ELSE
        RETURN QUERY SELECT TRUE, FALSE, v_nome, v_nif, v_tel;
    END IF;
END;
$$;

-- Permissões para o perfil visitante público (u26al8a) conseguir autenticar e registar-se
GRANT EXECUTE ON FUNCTION fn_autenticar_utilizador(VARCHAR, VARCHAR) TO u26al8a, u26al8b, u26al8c, u26al8d, u26al8e;
GRANT EXECUTE ON FUNCTION fn_verificar_ficha_cliente_por_email(VARCHAR) TO u26al8a, u26al8e;
GRANT EXECUTE ON PROCEDURE registar_utilizador_cliente(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR) TO u26al8a, u26al8e;
GRANT SELECT, INSERT, UPDATE, DELETE ON utilizador_app TO u26al8e;

-- ============================================================================
-- CONTAS INICIAIS DE TESTE (1 ou mais por cada perfil RBAC)
-- ============================================================================
INSERT INTO utilizador_app (username, password, nome_completo, perfil, id_cliente)
VALUES
    ('cliente1', '1234', 'João Silva (Cliente)', 'cliente', (SELECT id_cliente FROM cliente ORDER BY id_cliente LIMIT 1)),
    ('cliente2', '1234', 'Maria Santos (Cliente)', 'cliente', (SELECT id_cliente FROM cliente ORDER BY id_cliente OFFSET 1 LIMIT 1)),
    ('comercial1', '1234', 'Carlos Mendes (Comercial)', 'comercial', NULL),
    ('mecanico1', '1234', 'Rui Ferreira (Mecânico)', 'mecanico', NULL),
    ('admin1', '1234', 'Administrador AutoGest', 'admin', NULL);
