GRANT USAGE ON SCHEMA public TO u26al8a, u26al8b, u26al8c, u26al8d, u26al8e;

-- 1. Perfil Anónimo / Visitante Público (u26al8a)
GRANT SELECT ON listar_veiculos, listar_componentes, vw_relatorio_veiculos_por_marca, mv_relatorio_veiculos_por_marca, vw_relatorio_top_produtos, mv_relatorio_top_produtos, mv_estatisticas_mensais TO u26al8a;
GRANT USAGE, SELECT ON SEQUENCE cliente_id_cliente_seq TO u26al8a;
GRANT EXECUTE ON PROCEDURE inserir_cliente(VARCHAR, VARCHAR, VARCHAR, VARCHAR) TO u26al8a;

-- 2. Perfil Cliente Final (u26al8b)
GRANT SELECT ON listar_veiculos, listar_componentes, listar_servicos_oficina, listar_linhas_servico, listar_faturas_cliente, listar_linhas_fatura_cliente, vw_relatorio_veiculos_por_marca, mv_relatorio_veiculos_por_marca, vw_relatorio_top_produtos, mv_relatorio_top_produtos, mv_estatisticas_mensais TO u26al8b;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO u26al8b;
GRANT EXECUTE ON PROCEDURE atualizar_cliente, inserir_servico_oficina, inserir_fatura_cliente, inserir_linha_fatura_cliente, inserir_linha_fatura_veiculo TO u26al8b;
GRANT EXECUTE ON FUNCTION fn_exportar_fatura_json(INT), fn_criar_fatura_cliente(INT), fn_registar_veiculo_externo_cliente(INT, VARCHAR, VARCHAR, VARCHAR, VARCHAR, INT, VARCHAR, INT) TO u26al8b;

-- 3. Perfil Gestor Comercial / Stand (u26al8c)
GRANT SELECT ON ALL TABLES IN SCHEMA public TO u26al8c;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO u26al8c;
GRANT EXECUTE ON PROCEDURE inserir_cliente, atualizar_cliente, eliminar_cliente TO u26al8c;
GRANT EXECUTE ON PROCEDURE inserir_veiculo, atualizar_veiculo, atualizar_estado_veiculo, eliminar_veiculo TO u26al8c;
GRANT EXECUTE ON PROCEDURE inserir_componente_peca, atualizar_componente_peca, atualizar_stock_componente, eliminar_componente_peca TO u26al8c;
GRANT EXECUTE ON PROCEDURE inserir_fornecedor, atualizar_fornecedor, eliminar_fornecedor, inserir_fatura_fornecedor, inserir_linha_fatura_fornecedor TO u26al8c;
GRANT EXECUTE ON PROCEDURE inserir_fatura_cliente, inserir_linha_fatura_cliente, inserir_linha_fatura_veiculo, inserir_linha_fatura_servico TO u26al8c;
GRANT EXECUTE ON FUNCTION fn_exportar_fatura_json(INT), fn_criar_fatura_cliente(INT), fn_criar_fatura_fornecedor(INT, VARCHAR, DATE) TO u26al8c;

-- 4. Perfil Mecânico / Oficina & Tuning (u26al8d)
GRANT SELECT ON ALL TABLES IN SCHEMA public TO u26al8d;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO u26al8d;
GRANT EXECUTE ON PROCEDURE inserir_servico_oficina, atualizar_estado_servico, atualizar_mao_obra_servico TO u26al8d;
GRANT EXECUTE ON PROCEDURE atualizar_componente_peca, atualizar_stock_componente TO u26al8d;
GRANT EXECUTE ON PROCEDURE inserir_linha_servico, remover_linha_servico TO u26al8d;
GRANT EXECUTE ON PROCEDURE inserir_fatura_cliente, inserir_linha_fatura_cliente, inserir_linha_fatura_servico TO u26al8d;
GRANT EXECUTE ON FUNCTION fn_criar_fatura_cliente(INT) TO u26al8d;

-- 5. Perfil Administrador / Gestor Global (u26al8e)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO u26al8e;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO u26al8e;
GRANT ALL PRIVILEGES ON ALL PROCEDURES IN SCHEMA public TO u26al8e;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO u26al8e;
