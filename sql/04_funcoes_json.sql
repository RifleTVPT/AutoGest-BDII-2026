DROP FUNCTION IF EXISTS fn_exportar_fatura_json(INT);

CREATE OR REPLACE FUNCTION fn_exportar_fatura_json(p_num_fatura INT)
RETURNS JSONB
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
AS $$
DECLARE
    v_resultado JSONB;
BEGIN
    SELECT to_jsonb(fatura_doc)
    INTO v_resultado
    FROM (
        SELECT
            fc.num_fatura AS num_fatura_ext,
            NOW() AS data_exportacao,
            (
                SELECT to_jsonb(cli)
                FROM (
                    SELECT c.nome, c.nif, c.telemovel, c.email
                    FROM cliente c
                    WHERE c.id_cliente = fc.id_cliente
                ) cli
            ) AS cliente,
            COALESCE((
                SELECT jsonb_agg(linhas)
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
            ), '[]'::jsonb) AS itens_faturados,
            fc.valor_total AS valor_total_com_iva
        FROM fatura_cliente fc
        WHERE fc.num_fatura = p_num_fatura
    ) fatura_doc;

    RETURN v_resultado;
END;
$$;

-- ============================================================================
-- FUNÇÕES STABLE PARA SINCRONIZAÇÃO PERIÓDICA POSTGRESQL -> MONGODB (Aula 12)
-- ============================================================================
CREATE OR REPLACE FUNCTION obter_estatistica_periodo(
    p_tipo VARCHAR,
    p_inicio TIMESTAMP,
    p_fim TIMESTAMP
)
RETURNS JSONB
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_dados JSONB;
BEGIN
    SELECT jsonb_build_object(
        'periodo_inicio', p_inicio,
        'periodo_fim', p_fim,
        'total_faturas', COUNT(DISTINCT fc.num_fatura),
        'volume_faturado_com_iva', COALESCE(SUM(lfc.quantidade * lfc.preco_aplicado_linha * (1 + lfc.taxa_iva_aplicada / 100.0)), 0),
        'viaturas_vendidas', COUNT(lfc.id_veiculo),
        'servicos_faturados', COUNT(lfc.id_servico),
        'pecas_vendidas', COALESCE(SUM(CASE WHEN lfc.cod_peca IS NOT NULL THEN lfc.quantidade ELSE 0 END), 0)
    )
    INTO v_dados
    FROM fatura_cliente fc
    LEFT JOIN linha_fatura_cliente lfc ON fc.num_fatura = lfc.num_fatura
    WHERE fc.data_emissao >= p_inicio
      AND fc.data_emissao < p_fim;

    RETURN jsonb_build_object('tipo', p_tipo, 'dados', v_dados);
END;
$$;

CREATE OR REPLACE FUNCTION obter_estatistica_dia_anterior()
RETURNS JSONB
LANGUAGE sql
STABLE
AS $$
    SELECT obter_estatistica_periodo(
        'dia_anterior',
        (CURRENT_DATE - INTERVAL '1 day')::timestamp,
        CURRENT_DATE::timestamp
    );
$$;

CREATE OR REPLACE FUNCTION obter_estatistica_semana_anterior()
RETURNS JSONB
LANGUAGE sql
STABLE
AS $$
    SELECT obter_estatistica_periodo(
        'semana_anterior',
        (date_trunc('week', CURRENT_DATE) - INTERVAL '1 week')::timestamp,
        date_trunc('week', CURRENT_DATE)::timestamp
    );
$$;

CREATE OR REPLACE FUNCTION obter_estatistica_mes_anterior()
RETURNS JSONB
LANGUAGE sql
STABLE
AS $$
    SELECT obter_estatistica_periodo(
        'mes_anterior',
        (date_trunc('month', CURRENT_DATE) - INTERVAL '1 month')::timestamp,
        date_trunc('month', CURRENT_DATE)::timestamp
    );
$$;

CREATE OR REPLACE FUNCTION obter_estatistica_ultima_hora()
RETURNS JSONB
LANGUAGE sql
STABLE
AS $$
    SELECT obter_estatistica_periodo(
        'ultima_hora',
        (CURRENT_TIMESTAMP - INTERVAL '1 hour')::timestamp,
        CURRENT_TIMESTAMP::timestamp
    );
$$;
