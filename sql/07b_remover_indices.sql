CREATE OR REPLACE PROCEDURE remover_indices_autogest()
LANGUAGE plpgsql
AS $$
BEGIN
    DROP INDEX IF EXISTS idx_cliente_nif_hash;
    DROP INDEX IF EXISTS idx_cliente_nome_btree;
    DROP INDEX IF EXISTS idx_veiculo_matricula_hash;
    DROP INDEX IF EXISTS idx_veiculo_vin_hash;
    DROP INDEX IF EXISTS idx_veiculo_marca_modelo_btree;
    DROP INDEX IF EXISTS idx_veiculo_id_cliente_btree;
    DROP INDEX IF EXISTS idx_peca_designacao_btree;
    DROP INDEX IF EXISTS idx_servico_data_btree;
    DROP INDEX IF EXISTS idx_servico_id_cliente_btree;
    DROP INDEX IF EXISTS idx_servico_id_veiculo_btree;
    DROP INDEX IF EXISTS idx_linha_servico_id_servico_btree;
    DROP INDEX IF EXISTS idx_linha_servico_cod_peca_btree;
    DROP INDEX IF EXISTS idx_fatura_cli_data_btree;
    DROP INDEX IF EXISTS idx_fatura_cli_id_cliente_btree;
    DROP INDEX IF EXISTS idx_linha_fat_cli_num_fatura_btree;
    DROP INDEX IF EXISTS idx_linha_fat_cli_cod_peca_btree;
    DROP INDEX IF EXISTS idx_linha_fat_cli_id_veiculo_btree;
    DROP INDEX IF EXISTS idx_linha_fat_cli_id_servico_btree;
    DROP INDEX IF EXISTS idx_fornecedor_nif_hash;
    DROP INDEX IF EXISTS idx_fatura_forn_origem_hash;
    DROP INDEX IF EXISTS idx_fatura_forn_data_btree;
    DROP INDEX IF EXISTS idx_fatura_forn_id_forn_btree;
    DROP INDEX IF EXISTS idx_linha_fat_forn_id_fat_btree;
    DROP INDEX IF EXISTS idx_linha_fat_forn_cod_peca_btree;
END;
$$;

CALL remover_indices_autogest();