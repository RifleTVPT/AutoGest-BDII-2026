CREATE OR REPLACE FUNCTION fn_exportar_fatura_json(p_num_fatura INT)
RETURNS JSON
LANGUAGE plpgsql
AS $$
DECLARE
    v_resultado JSON;
BEGIN
    SELECT row_to_json(fatura_doc)
    INTO v_resultado
    FROM (
        SELECT
            fc.num_fatura AS num_fatura_ext,
            NOW() AS data_exportacao,
            (
                SELECT row_to_json(cli)
                FROM (
                    SELECT c.nome, c.nif, c.telemovel, c.email
                    FROM cliente c
                    WHERE c.id_cliente = fc.id_cliente
                ) cli
            ) AS cliente,
            COALESCE((
                SELECT json_agg(linhas)
                FROM (
                    SELECT
                        CASE
                            WHEN lfc.cod_peca IS NOT NULL THEN 'Peça/Componente'
                            WHEN lfc.id_veiculo IS NOT NULL THEN 'Veículo'
                            WHEN lfc.id_servico IS NOT NULL THEN 'Serviço Oficina'
                        END AS tipo_item,
                        COALESCE(lfc.cod_peca, CAST(lfc.id_veiculo AS VARCHAR), CAST(lfc.id_servico AS VARCHAR)) AS referencia,
                        COALESCE(cp.designacao, v.marca || ' ' || v.modelo || ' (' || v.matricula || ')', so.tipo_servico || ' #' || so.id_servico) AS descricao,
                        lfc.quantidade AS qtd,
                        lfc.preco_aplicado_linha AS preco_unitario,
                        lfc.taxa_iva_aplicada AS iva
                    FROM linha_fatura_cliente lfc
                    LEFT JOIN componente_peca cp ON lfc.cod_peca = cp.cod_peca
                    LEFT JOIN veiculo v ON lfc.id_veiculo = v.id_veiculo
                    LEFT JOIN servico_oficina so ON lfc.id_servico = so.id_servico
                    WHERE lfc.num_fatura = fc.num_fatura
                ) linhas
            ), CAST('[]' AS json)) AS itens_faturados,
            fc.valor_total AS valor_total_com_iva
        FROM fatura_cliente fc
        WHERE fc.num_fatura = p_num_fatura
    ) fatura_doc;

    RETURN v_resultado;
END;
$$;