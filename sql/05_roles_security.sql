-- FICHEIRO 5: Configuração de Segurança e Group Roles (PostgreSQL)


-- Criar Papéis de Utilizador (Group Roles)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'autogest_anonimo') THEN
        CREATE ROLE autogest_anonimo;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'autogest_cliente') THEN
        CREATE ROLE autogest_cliente;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'autogest_comercial') THEN
        CREATE ROLE autogest_comercial;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'autogest_mecanico') THEN
        CREATE ROLE autogest_mecanico;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'autogest_admin') THEN
        CREATE ROLE autogest_admin WITH SUPERUSER;
    END IF;
END $$;

-- 1. Permissões do Perfil Anónimo (Visitante Público)
GRANT SELECT ON listar_veiculos TO autogest_anonimo;
GRANT SELECT ON listar_componentes TO autogest_anonimo;

-- 2. Permissões do Perfil Cliente Final
GRANT SELECT ON listar_veiculos, listar_componentes, listar_servicos_oficina TO autogest_cliente;
GRANT EXECUTE ON PROCEDURE inserir_servico_oficina TO autogest_cliente;
GRANT EXECUTE ON PROCEDURE inserir_fatura_cliente TO autogest_cliente;
GRANT EXECUTE ON PROCEDURE inserir_linha_fatura_cliente TO autogest_cliente;

-- 3. Permissões do Perfil Gestor Comercial (Stand)
GRANT SELECT ON ALL TABLES IN SCHEMA public TO autogest_comercial;
GRANT EXECUTE ON PROCEDURE inserir_cliente, atualizar_cliente, eliminar_cliente TO autogest_comercial;
GRANT EXECUTE ON PROCEDURE inserir_veiculo, atualizar_estado_veiculo, eliminar_veiculo TO autogest_comercial;
GRANT EXECUTE ON PROCEDURE inserir_fatura_cliente, inserir_linha_fatura_cliente TO autogest_comercial;

-- 4. Permissões do Perfil Mecânico / Oficina & Tuning
GRANT SELECT ON ALL TABLES IN SCHEMA public TO autogest_mecanico;
GRANT EXECUTE ON PROCEDURE inserir_servico_oficina, atualizar_estado_servico TO autogest_mecanico;
GRANT EXECUTE ON PROCEDURE inserir_linha_servico, remover_linha_servico TO autogest_mecanico;

-- 5. Permissões do Administrador (Master)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO autogest_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO autogest_admin;
GRANT ALL PRIVILEGES ON ALL ROUTINES IN SCHEMA public TO autogest_admin;