CREATE OR REPLACE PROCEDURE criar_indices_autogest()
LANGUAGE plpgsql
AS $$
BEGIN
    -- CLIENTE
    CREATE INDEX IF NOT EXISTS idx_cliente_nif_hash ON cliente USING HASH (nif);
    CREATE INDEX IF NOT EXISTS idx_cliente_nome_btree ON cliente (nome);

    -- VEICULO
    CREATE INDEX IF NOT EXISTS idx_veiculo_matricula_hash ON veiculo USING HASH (matricula);
    CREATE INDEX IF NOT EXISTS idx_veiculo_vin_hash ON veiculo USING HASH (vin);
    CREATE INDEX IF NOT EXISTS idx_veiculo_marca_modelo_btree ON veiculo (marca, modelo);
    CREATE INDEX IF NOT EXISTS idx_veiculo_id_cliente_btree ON veiculo (id_cliente);

    -- COMPONENTE_PECA
    CREATE INDEX IF NOT EXISTS idx_peca_designacao_btree ON componente_peca (designacao);

    -- SERVICO_OFICINA
    CREATE INDEX IF NOT EXISTS idx_servico_data_btree ON servico_oficina (data_agendamento);
    CREATE INDEX IF NOT EXISTS idx_servico_id_cliente_btree ON servico_oficina (id_cliente);
    CREATE INDEX IF NOT EXISTS idx_servico_id_veiculo_btree ON servico_oficina (id_veiculo);

    -- LINHA_SERVICO (Chaves de JOIN)
    CREATE INDEX IF NOT EXISTS idx_linha_servico_id_servico_btree ON linha_servico (id_servico);
    CREATE INDEX IF NOT EXISTS idx_linha_servico_cod_peca_btree ON linha_servico (cod_peca);

    -- FATURA_CLIENTE
    CREATE INDEX IF NOT EXISTS idx_fatura_cli_data_btree ON fatura_cliente (data_emissao);
    CREATE INDEX IF NOT EXISTS idx_fatura_cli_id_cliente_btree ON fatura_cliente (id_cliente);

    -- LINHA_FATURA_CLIENTE (Chaves de JOIN)
    CREATE INDEX IF NOT EXISTS idx_linha_fat_cli_num_fatura_btree ON linha_fatura_cliente (num_fatura);
    CREATE INDEX IF NOT EXISTS idx_linha_fat_cli_cod_peca_btree ON linha_fatura_cliente (cod_peca);
    CREATE INDEX IF NOT EXISTS idx_linha_fat_cli_id_veiculo_btree ON linha_fatura_cliente (id_veiculo);
    CREATE INDEX IF NOT EXISTS idx_linha_fat_cli_id_servico_btree ON linha_fatura_cliente (id_servico);

    -- FORNECEDOR
    CREATE INDEX IF NOT EXISTS idx_fornecedor_nif_hash ON fornecedor USING HASH (nif_fornecedor);

    -- FATURA_FORNECEDOR
    CREATE INDEX IF NOT EXISTS idx_fatura_forn_origem_hash ON fatura_fornecedor USING HASH (num_fatura_origem);
    CREATE INDEX IF NOT EXISTS idx_fatura_forn_data_btree ON fatura_fornecedor (data_recepcao);
    CREATE INDEX IF NOT EXISTS idx_fatura_forn_id_forn_btree ON fatura_fornecedor (id_fornecedor);

    -- LINHA_FATURA_FORNECEDOR (Chaves de JOIN)
    CREATE INDEX IF NOT EXISTS idx_linha_fat_forn_id_fat_btree ON linha_fatura_fornecedor (id_fatura_fornecedor);
    CREATE INDEX IF NOT EXISTS idx_linha_fat_forn_cod_peca_btree ON linha_fatura_fornecedor (cod_peca);
END;
$$;

CALL criar_indices_autogest();