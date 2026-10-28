-- FICHEIRO 3: Vistas SQL (PostgreSQL)

-- 1. VISTAS: CLIENTES E VEÍCULOS (Responsável: André Correia)
CREATE OR REPLACE VIEW listar_clientes AS
SELECT id_cliente, nome, nif, telemovel, email
FROM cliente
ORDER BY nome ASC;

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
    COALESCE(c.nome, 'Stand (Sem Proprietário)') AS proprietario_nome
FROM veiculo v
LEFT JOIN cliente c ON v.id_cliente = c.id_cliente
ORDER BY v.id_veiculo DESC;


-- 2. VISTAS: INVENTÁRIO E OFICINA (Responsável: Diogo Martins)
CREATE OR REPLACE VIEW listar_componentes AS
SELECT 
    cp.cod_peca,
    cp.designacao,
    cp.categoria,
    cp.preco_unitario,
    cp.stock,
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
    so.estado_servico,
    c.nome AS cliente_nome,
    c.nif AS cliente_nif,
    v.matricula AS veiculo_matricula,
    v.marca || ' ' || v.modelo AS veiculo_desc
FROM servico_oficina so
JOIN cliente c ON so.id_cliente = c.id_cliente
JOIN veiculo v ON so.id_veiculo = v.id_veiculo
ORDER BY so.data_agendamento DESC;


-- 3. VISTAS: TAXAS E FORNECEDORES (Responsável: Gabriel Soares)
CREATE OR REPLACE VIEW listar_taxas_iva AS
SELECT id_iva, percentagem, descricao
FROM taxa_iva
ORDER BY percentagem ASC;

CREATE OR REPLACE VIEW listar_fornecedores AS
SELECT id_fornecedor, nome_empresa, nif_fornecedor, contacto
FROM fornecedor
ORDER BY nome_empresa ASC;

CREATE OR REPLACE VIEW listar_faturas_fornecedor AS
SELECT 
    ff.id_fatura_fornecedor,
    ff.num_fatura_origem,
    ff.data_recepcao,
    ff.valor_total_fornecedor,
    f.nome_empresa AS fornecedor_nome
FROM fatura_fornecedor ff
JOIN fornecedor f ON ff.id_fornecedor = f.id_fornecedor
ORDER BY ff.data_recepcao DESC;


-- 4. VISTAS: FATURAÇÃO E LINHAS (Responsável: Guilherme Costa)
CREATE OR REPLACE VIEW listar_faturas_cliente AS
SELECT 
    fc.num_fatura,
    fc.data_emissao,
    fc.valor_total,
    c.nome AS cliente_nome,
    c.nif AS cliente_nif,
    fc.id_servico,
    fc.id_veiculo,
    v.matricula AS veiculo_matricula
FROM fatura_cliente fc
JOIN cliente c ON fc.id_cliente = c.id_cliente
LEFT JOIN veiculo v ON fc.id_veiculo = v.id_veiculo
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
    (ls.quantidade_usada * ls.preco_aplicado * (1 + ls.taxa_iva_aplicada / 100)) AS subtotal_com_iva
FROM linha_servico ls
JOIN componente_peca cp ON ls.cod_peca = cp.cod_peca;

CREATE OR REPLACE VIEW listar_linhas_fatura_cliente AS
SELECT 
    lfc.num_linha,
    lfc.num_fatura,
    lfc.cod_peca,
    cp.designacao AS peca_designacao,
    lfc.quantidade,
    lfc.preco_aplicado_linha,
    lfc.taxa_iva_aplicada,
    (lfc.quantidade * lfc.preco_aplicado_linha * (1 + lfc.taxa_iva_aplicada / 100)) AS subtotal_com_iva
FROM linha_fatura_cliente lfc
JOIN componente_peca cp ON lfc.cod_peca = cp.cod_peca;

CREATE OR REPLACE VIEW listar_linhas_fatura_fornecedor AS
SELECT 
    lff.id_linha_fornecedor,
    lff.id_fatura_fornecedor,
    lff.cod_peca,
    cp.designacao AS peca_designacao,
    lff.quantidade_comprada,
    lff.preco_custo_unitario,
    lff.taxa_iva_aplicada,
    (lff.quantidade_comprada * lff.preco_custo_unitario * (1 + lff.taxa_iva_aplicada / 100)) AS subtotal_fornecedor
FROM linha_fatura_fornecedor lff
JOIN componente_peca cp ON lff.cod_peca = cp.cod_peca;