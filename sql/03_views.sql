-- A) VISTAS SIMPLES OPERACIONAIS
CREATE OR REPLACE VIEW listar_clientes AS
SELECT c.id_cliente, c.nome, c.nif, c.telemovel, c.email, u.username
FROM cliente c
LEFT JOIN utilizador_app u ON c.id_cliente = u.id_cliente
ORDER BY c.id_cliente DESC;

CREATE OR REPLACE VIEW listar_veiculos AS
SELECT
    v.id_veiculo,
    v.matricula,
    v.vin,
    v.marca,
    v.modelo,
    v.ano_fabrico,
    v.combustivel,
    v.quilometragem_atual,
    v.preco_venda,
    v.estado,
    v.id_cliente,
    COALESCE(c.nome, 'Stand (Sem Proprietário)') AS proprietario
FROM veiculo v
LEFT JOIN cliente c ON v.id_cliente = c.id_cliente
ORDER BY v.id_veiculo DESC;

CREATE OR REPLACE VIEW listar_componentes AS
SELECT
    cp.cod_peca,
    cp.designacao,
    cp.categoria,
    cp.preco_unitario,
    cp.stock,
    cp.stock_seguranca,
    ti.percentagem AS percentagem_iva,
    ti.descricao AS descricao_iva
FROM componente_peca cp
JOIN taxa_iva ti ON cp.id_iva = ti.id_iva
ORDER BY cp.designacao ASC;

CREATE OR REPLACE VIEW listar_servicos_oficina AS
SELECT
    so.id_servico,
    so.data_agendamento,
    so.km_no_registo,
    so.tipo_servico,
    so.descricao_pedido,
    so.valor_mao_obra,
    so.estado_servico,
    c.nome AS cliente_nome,
    c.nif AS cliente_nif,
    v.matricula AS veiculo_matricula,
    v.marca || ' ' || v.modelo AS veiculo_desc,
    so.id_cliente,
    so.id_veiculo
FROM servico_oficina so
JOIN cliente c ON so.id_cliente = c.id_cliente
JOIN veiculo v ON so.id_veiculo = v.id_veiculo
ORDER BY so.data_agendamento DESC;

CREATE OR REPLACE VIEW listar_taxas_iva AS
SELECT id_iva, percentagem, descricao
FROM taxa_iva
ORDER BY percentagem ASC;

CREATE OR REPLACE VIEW listar_fornecedores AS
SELECT id_fornecedor, nome_empresa, nif_fornecedor, contacto
FROM fornecedor
ORDER BY id_fornecedor DESC;

CREATE OR REPLACE VIEW listar_faturas_fornecedor AS
SELECT
    ff.id_fatura_fornecedor,
    ff.num_fatura_origem,
    ff.data_recepcao,
    ff.valor_total_fornecedor,
    f.nome_empresa AS fornecedor_nome,
    ff.id_fornecedor
FROM fatura_fornecedor ff
JOIN fornecedor f ON ff.id_fornecedor = f.id_fornecedor
ORDER BY ff.id_fatura_fornecedor DESC;

CREATE OR REPLACE VIEW listar_linhas_fatura_fornecedor AS
SELECT
    lff.id_linha_fornecedor,
    lff.id_fatura_fornecedor,
    lff.cod_peca,
    cp.designacao,
    lff.quantidade_comprada,
    lff.preco_custo_unitario,
    lff.taxa_iva_aplicada,
    ROUND(lff.quantidade_comprada * lff.preco_custo_unitario, 2) AS subtotal_com_iva,
    cp.preco_unitario AS preco_revenda
FROM linha_fatura_fornecedor lff
JOIN componente_peca cp ON lff.cod_peca = cp.cod_peca
ORDER BY lff.id_linha_fornecedor ASC;

CREATE OR REPLACE VIEW listar_faturas_cliente AS
SELECT
    fc.num_fatura,
    fc.data_emissao,
    fc.valor_total,
    c.nome AS cliente_nome,
    c.nif AS cliente_nif,
    fc.id_cliente
FROM fatura_cliente fc
JOIN cliente c ON fc.id_cliente = c.id_cliente
ORDER BY fc.num_fatura DESC;

CREATE OR REPLACE VIEW listar_linhas_servico AS
SELECT
    ls.id_linha_servico,
    ls.id_servico,
    ls.cod_peca,
    cp.designacao AS peca_designacao,
    ls.quantidade_usada,
    ls.preco_aplicado,
    ls.taxa_iva_aplicada,
    (ls.quantidade_usada * ls.preco_aplicado * (1 + ls.taxa_iva_aplicada / 100.0)) AS subtotal_com_iva
FROM linha_servico ls
JOIN componente_peca cp ON ls.cod_peca = cp.cod_peca;

CREATE OR REPLACE VIEW listar_linhas_fatura_cliente AS
SELECT
    lfc.num_linha,
    lfc.num_fatura,
    CASE
        WHEN lfc.cod_peca IS NOT NULL THEN 'Peça/Componente'
        WHEN lfc.id_veiculo IS NOT NULL THEN 'Veículo'
        WHEN lfc.id_servico IS NOT NULL THEN 'Mão de Obra'
    END AS tipo_item,
    COALESCE(lfc.cod_peca, CAST(lfc.id_veiculo AS VARCHAR), CAST(lfc.id_servico AS VARCHAR)) AS referencia_item,
    COALESCE(cp.designacao, v.marca || ' ' || v.modelo || ' (' || v.matricula || ')', 'Mão de Obra — ' || so.tipo_servico || ' #' || so.id_servico) AS descricao_item,
    lfc.quantidade,
    lfc.preco_aplicado_linha,
    lfc.taxa_iva_aplicada,
    (lfc.quantidade * lfc.preco_aplicado_linha * (1 + lfc.taxa_iva_aplicada / 100.0)) AS subtotal_com_iva
FROM linha_fatura_cliente lfc
LEFT JOIN componente_peca cp ON lfc.cod_peca = cp.cod_peca
LEFT JOIN veiculo v ON lfc.id_veiculo = v.id_veiculo
LEFT JOIN servico_oficina so ON lfc.id_servico = so.id_servico;

-- B) VISTAS SIMPLES DE RELATÓRIOS
CREATE OR REPLACE VIEW vw_relatorio_top_produtos AS
SELECT
    cp.cod_peca,
    cp.designacao,
    cp.categoria,
    COALESCE(v_direta.qtd_vendida, 0) + COALESCE(v_oficina.qtd_usada, 0) AS total_unidades,
    COALESCE(v_direta.receita_sem_iva, 0) + COALESCE(v_oficina.receita_sem_iva, 0) AS receita_total_sem_iva,
    COALESCE(v_direta.receita_com_iva, 0) + COALESCE(v_oficina.receita_com_iva, 0) AS receita_total_com_iva
FROM componente_peca cp
LEFT JOIN (
    SELECT cod_peca,
           SUM(quantidade) AS qtd_vendida,
           SUM(quantidade * preco_aplicado_linha) AS receita_sem_iva,
           SUM(quantidade * preco_aplicado_linha * (1 + taxa_iva_aplicada / 100.0)) AS receita_com_iva
    FROM linha_fatura_cliente lfc
    WHERE lfc.cod_peca IS NOT NULL
      AND NOT EXISTS (
          SELECT 1 FROM linha_fatura_cliente l2
          WHERE l2.num_fatura = lfc.num_fatura AND l2.id_servico IS NOT NULL
      )
    GROUP BY lfc.cod_peca
) v_direta ON cp.cod_peca = v_direta.cod_peca
LEFT JOIN (
    SELECT cod_peca,
           SUM(quantidade_usada) AS qtd_usada,
           SUM(quantidade_usada * preco_aplicado) AS receita_sem_iva,
           SUM(quantidade_usada * preco_aplicado * (1 + taxa_iva_aplicada / 100.0)) AS receita_com_iva
    FROM linha_servico
    GROUP BY cod_peca
) v_oficina ON cp.cod_peca = v_oficina.cod_peca
ORDER BY total_unidades DESC;

-- Relatório agregado do Parque Automóvel por Marca (evita listagem gigante de centenas de milhares de carros)
CREATE OR REPLACE VIEW vw_relatorio_veiculos_por_marca AS
SELECT
    v.marca,
    COUNT(*) AS total_viaturas,
    COUNT(CASE WHEN v.estado = 'Disponível no Stand' THEN 1 END) AS disponiveis_stand,
    COUNT(CASE WHEN v.estado = 'Vendido' THEN 1 END) AS vendidos,
    COUNT(CASE WHEN v.estado IN ('Cliente Exterior', 'Em Oficina') THEN 1 END) AS frota_clientes_oficina,
    COALESCE(SUM(CASE WHEN v.estado = 'Vendido' THEN v.preco_venda ELSE 0 END), 0) AS volume_vendas_marca,
    ROUND(COALESCE(AVG(v.preco_venda), 0), 2) AS preco_medio_marca
FROM veiculo v
GROUP BY v.marca
ORDER BY total_viaturas DESC;

-- C) VISTAS MATERIALIZADAS
DROP MATERIALIZED VIEW IF EXISTS mv_relatorio_top_produtos;
CREATE MATERIALIZED VIEW mv_relatorio_top_produtos AS
SELECT * FROM vw_relatorio_top_produtos;

DROP MATERIALIZED VIEW IF EXISTS mv_relatorio_veiculos_por_marca;
CREATE MATERIALIZED VIEW mv_relatorio_veiculos_por_marca AS
SELECT * FROM vw_relatorio_veiculos_por_marca;

DROP MATERIALIZED VIEW IF EXISTS mv_estatisticas_mensais;
CREATE MATERIALIZED VIEW mv_estatisticas_mensais AS
SELECT
    TO_CHAR(fc.data_emissao, 'YYYY-MM') AS periodo_mensal,
    COUNT(DISTINCT fc.num_fatura) AS total_faturas,
    COUNT(lfc.id_veiculo) AS carros_vendidos,
    COUNT(lfc.id_servico) AS servicos_faturados,
    COALESCE(SUM(CASE WHEN lfc.id_veiculo IS NOT NULL THEN lfc.quantidade * lfc.preco_aplicado_linha * (1 + lfc.taxa_iva_aplicada / 100.0) ELSE 0 END), 0) AS total_faturado_veiculos,
    COALESCE(SUM(CASE WHEN lfc.id_veiculo IS NULL THEN lfc.quantidade * lfc.preco_aplicado_linha * (1 + lfc.taxa_iva_aplicada / 100.0) ELSE 0 END), 0) AS total_faturado_pecas_oficina,
    COALESCE(SUM(lfc.quantidade * lfc.preco_aplicado_linha * (1 + lfc.taxa_iva_aplicada / 100.0)), 0) AS volume_total_faturado
FROM fatura_cliente fc
LEFT JOIN linha_fatura_cliente lfc ON fc.num_fatura = lfc.num_fatura
GROUP BY TO_CHAR(fc.data_emissao, 'YYYY-MM')
ORDER BY periodo_mensal DESC;