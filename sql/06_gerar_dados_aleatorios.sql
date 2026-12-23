CREATE OR REPLACE PROCEDURE gerar_dados_aleatorios_autogest()
LANGUAGE plpgsql
AS $$
DECLARE
    v_num_clientes      CONSTANT INTEGER := 5000;
    v_num_veiculos      CONSTANT INTEGER := 6000;
    v_num_pecas         CONSTANT INTEGER := 2000;
    v_num_fornecedores  CONSTANT INTEGER := 200;
    v_num_servicos      CONSTANT INTEGER := 15000;
    v_num_faturas_cli   CONSTANT INTEGER := 20000;
    v_num_linhas_fat    CONSTANT INTEGER := 80000;
    v_num_linhas_serv   CONSTANT INTEGER := 50000;
    v_num_faturas_forn  CONSTANT INTEGER := 3000;
    v_num_linhas_forn   CONSTANT INTEGER := 15000;

    v_nomes        CONSTANT VARCHAR[] := ARRAY['Rui','Ana','João','Maria','Pedro','Sofia','Miguel','Inês',
                                               'Tiago','Carla','Bruno','Marta','André','Rita','Luís','Beatriz',
                                               'Hugo','Sara','Nuno','Catarina','Diogo','Gabriel','Guilherme'];
    v_apelidos     CONSTANT VARCHAR[] := ARRAY['Silva','Costa','Ferreira','Santos','Oliveira','Pereira',
                                               'Alves','Rodrigues','Martins','Gomes','Soares','Correia'];
    v_marcas       CONSTANT VARCHAR[] := ARRAY['BMW','Audi','Mercedes-Benz','Volkswagen','Seat','Ford',
                                               'Porsche','Renault','Peugeot','Toyota','Honda'];
    v_modelos      CONSTANT VARCHAR[] := ARRAY['Série 3','A4','Classe C','Golf GTI','Leon Cupra','Focus RS',
                                               '911 Carrera','Mégane RS','308 GT','GR Yaris','Civic Type R'];
    v_combustiveis CONSTANT VARCHAR[] := ARRAY['Gasolina','Diesel','Híbrido','Elétrico'];
    v_estados_v    CONSTANT VARCHAR[] := ARRAY['Disponível no Stand','Vendido','Cliente Exterior','Em Oficina'];
    v_categorias   CONSTANT VARCHAR[] := ARRAY['Motor','Travagem','Suspensão','Escape','Admissão e Turbo',
                                               'Eletrónica/ECU','Filtros e Óleos','Kits Estéticos'];
    v_pecas_base   CONSTANT VARCHAR[] := ARRAY['Filtro de Óleo','Pastilhas Travão','Disco Ventilado','Turbo Híbrido',
                                               'Intercooler Frontal','Kit Coilovers','Linha Escape Inox',
                                               'Filtro Ar Cónico','Vela Ignição Iridium','Kit Embraiagem Reforçada',
                                               'Bomba Combustível Alta Pressão','Downpipe','Reprogramação Stage 1',
                                               'Reprogramação Stage 2','Óleo Sintético 5W30'];
    v_pecas_marca  CONSTANT VARCHAR[] := ARRAY['Bosch','Brembo','Garrett','Bilstein','Akrapovic','K&N',
                                               'NGK','Sachs','Motul','OEM Performance'];
    v_tipos_serv   CONSTANT VARCHAR[] := ARRAY['Revisão','Reparação','Projeto Tuning'];
    v_estados_serv CONSTANT VARCHAR[] := ARRAY['Agendado','Em Diagnóstico','Em Curso','Concluído','Faturado'];
    v_forn_nomes   CONSTANT VARCHAR[] := ARRAY['AutoPeças Ibérica','TurboTech Distribuição','EuroGarage Parts',
                                               'Lusitânia Motorsport','MaxiStock Automóvel','Viseu Peças Lda'];
BEGIN
    -- 1. Taxas de IVA
    INSERT INTO taxa_iva (percentagem, descricao)
    SELECT v, d
    FROM unnest(
        ARRAY[6.00, 13.00, 23.00],
        ARRAY['Taxa Reduzida (6%)', 'Taxa Intermédia (13%)', 'Taxa Normal (23%)']
    ) AS t(v, d);

    -- 2. Clientes
    INSERT INTO cliente (nome, nif, telemovel, email)
    SELECT
        v_nomes[1 + CAST(floor(random() * array_length(v_nomes, 1)) AS INT)] || ' ' ||
        v_apelidos[1 + CAST(floor(random() * array_length(v_apelidos, 1)) AS INT)],
        lpad(CAST(200000000 + s AS VARCHAR), 9, '0'),
        '9' || lpad(CAST(10000000 + CAST(floor(random() * 89999999) AS INT) AS VARCHAR), 8, '0'),
        'cliente' || s || '@autogest.pt'
    FROM generate_series(1, v_num_clientes) AS s;

    -- 3. Veículos
    INSERT INTO veiculo (id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, quilometragem_atual, preco_venda, estado)
    SELECT
        CASE WHEN random() < 0.25 THEN NULL ELSE 1 + CAST(floor(random() * v_num_clientes) AS INT) END,
        lpad(CAST(s % 99 AS VARCHAR), 2, '0') || '-' || chr(65 + (s % 26)) || chr(65 + ((s / 26) % 26)) || '-' || lpad(CAST((s * 7) % 99 AS VARCHAR), 2, '0'),
        'WBA' || lpad(CAST(s AS VARCHAR), 14, '0'),
        v_marcas[1 + CAST(floor(random() * array_length(v_marcas, 1)) AS INT)],
        v_modelos[1 + CAST(floor(random() * array_length(v_modelos, 1)) AS INT)],
        2005 + CAST(floor(random() * 22) AS INT),
        v_combustiveis[1 + CAST(floor(random() * array_length(v_combustiveis, 1)) AS INT)],
        CAST(floor(random() * 250000) AS INT),
        round(CAST(4500 + random() * 65000 AS NUMERIC), 2),
        v_estados_v[1 + CAST(floor(random() * array_length(v_estados_v, 1)) AS INT)]
    FROM generate_series(1, v_num_veiculos) AS s;

    UPDATE veiculo SET id_cliente = NULL WHERE estado = 'Disponível no Stand' AND id_cliente IS NOT NULL;
    UPDATE veiculo SET id_cliente = 1 + CAST(floor(random() * v_num_clientes) AS INT) WHERE estado <> 'Disponível no Stand' AND id_cliente IS NULL;

    -- 4. Componentes / Peças
    INSERT INTO componente_peca (cod_peca, id_iva, designacao, categoria, preco_unitario, stock, stock_seguranca)
    SELECT
        'PC-' || lpad(CAST(s AS VARCHAR), 5, '0'),
        1 + CAST(floor(random() * 3) AS INT),
        v_pecas_base[1 + CAST(floor(random() * array_length(v_pecas_base, 1)) AS INT)] || ' ' ||
        v_pecas_marca[1 + CAST(floor(random() * array_length(v_pecas_marca, 1)) AS INT)] || ' #' || s,
        v_categorias[1 + CAST(floor(random() * array_length(v_categorias, 1)) AS INT)],
        round(CAST(10 + random() * 1490 AS NUMERIC), 2),
        50 + CAST(floor(random() * 150) AS INT),
        5 + CAST(floor(random() * 15) AS INT)
    FROM generate_series(1, v_num_pecas) AS s;

    -- 5. Fornecedores
    INSERT INTO fornecedor (nome_empresa, nif_fornecedor, contacto)
    SELECT
        v_forn_nomes[1 + CAST(floor(random() * array_length(v_forn_nomes, 1)) AS INT)] || ' ' || s,
        lpad(CAST(500000000 + s AS VARCHAR), 9, '0'),
        '232' || lpad(CAST(100000 + CAST(floor(random() * 899999) AS INT) AS VARCHAR), 6, '0')
    FROM generate_series(1, v_num_fornecedores) AS s;

    -- 6. Serviços de Oficina
    INSERT INTO servico_oficina (id_cliente, id_veiculo, data_agendamento, km_no_registo, tipo_servico, descricao_pedido, valor_mao_obra, estado_servico)
    SELECT
        1 + CAST(floor(random() * v_num_clientes) AS INT),
        1 + CAST(floor(random() * v_num_veiculos) AS INT),
        CURRENT_TIMESTAMP - CAST(floor(random() * 730) || ' days' AS INTERVAL),
        10000 + CAST(floor(random() * 220000) AS INT),
        v_tipos_serv[1 + CAST(floor(random() * array_length(v_tipos_serv, 1)) AS INT)],
        'Intervenção técnica agendada via sistema AutoGest #' || s,
        round(CAST(45 + random() * 450 AS NUMERIC), 2),
        v_estados_serv[1 + CAST(floor(random() * array_length(v_estados_serv, 1)) AS INT)]
    FROM generate_series(1, v_num_servicos) AS s;

    -- 7. Linhas de Serviço
    INSERT INTO linha_servico (id_servico, cod_peca, quantidade_usada, preco_aplicado, taxa_iva_aplicada)
    SELECT id_servico, cod_peca, qtd, preco_unitario, 23.00
    FROM (
        SELECT s.id_servico, p.cod_peca, CAST(1 + floor(random() * 4) AS INT) AS qtd, p.preco_unitario
        FROM servico_oficina s
        CROSS JOIN LATERAL (
            SELECT cod_peca, preco_unitario FROM componente_peca ORDER BY random() LIMIT 4
        ) AS p
    ) AS gerado
    ORDER BY random()
    LIMIT v_num_linhas_serv;

    -- 8. Faturas de Clientes
    INSERT INTO fatura_cliente (id_cliente, data_emissao, valor_total)
    SELECT
        1 + CAST(floor(random() * v_num_clientes) AS INT),
        CURRENT_TIMESTAMP - CAST(floor(random() * 730) || ' days' AS INTERVAL),
        round(CAST(50 + random() * 25000 AS NUMERIC), 2)
    FROM generate_series(1, v_num_faturas_cli) AS s;

    -- 9. Linhas de Fatura de Cliente (Peças, Veículos e Serviços)
    INSERT INTO linha_fatura_cliente (num_fatura, cod_peca, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    SELECT num_fatura, cod_peca, qtd, preco_unitario, 23.00
    FROM (
        SELECT fc.num_fatura, p.cod_peca, CAST(1 + floor(random() * 5) AS INT) AS qtd, p.preco_unitario
        FROM fatura_cliente fc
        CROSS JOIN LATERAL (
            SELECT cod_peca, preco_unitario FROM componente_peca ORDER BY random() LIMIT 5
        ) AS p
    ) AS gerado
    ORDER BY random()
    LIMIT (v_num_linhas_fat - 5000);

    INSERT INTO linha_fatura_cliente (num_fatura, id_veiculo, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    SELECT
        1 + CAST(floor(random() * v_num_faturas_cli) AS INT),
        1 + CAST(floor(random() * v_num_veiculos) AS INT),
        1,
        round(CAST(8000 + random() * 45000 AS NUMERIC), 2),
        23.00
    FROM generate_series(1, 2000);

    INSERT INTO linha_fatura_cliente (num_fatura, id_servico, quantidade, preco_aplicado_linha, taxa_iva_aplicada)
    SELECT
        1 + CAST(floor(random() * v_num_faturas_cli) AS INT),
        1 + CAST(floor(random() * v_num_servicos) AS INT),
        1,
        round(CAST(120 + random() * 1500 AS NUMERIC), 2),
        23.00
    FROM generate_series(1, 3000);

    -- 10. Faturas de Fornecedor
    INSERT INTO fatura_fornecedor (id_fornecedor, num_fatura_origem, data_recepcao, valor_total_fornecedor)
    SELECT
        1 + CAST(floor(random() * v_num_fornecedores) AS INT),
        'FT-FORN-2026/' || lpad(CAST(s AS VARCHAR), 5, '0'),
        CURRENT_DATE - CAST(floor(random() * 730) AS INT),
        round(CAST(200 + random() * 8000 AS NUMERIC), 2)
    FROM generate_series(1, v_num_faturas_forn) AS s;

    -- 11. Linhas de Fatura de Fornecedor
    INSERT INTO linha_fatura_fornecedor (id_fatura_fornecedor, cod_peca, quantidade_comprada, preco_custo_unitario, taxa_iva_aplicada)
    SELECT id_fatura_fornecedor, cod_peca, qtd, round(CAST(preco_unitario * 0.65 AS NUMERIC), 2), 23.00
    FROM (
        SELECT ff.id_fatura_fornecedor, p.cod_peca, CAST(5 + floor(random() * 25) AS INT) AS qtd, p.preco_unitario
        FROM fatura_fornecedor ff
        CROSS JOIN LATERAL (
            SELECT cod_peca, preco_unitario FROM componente_peca ORDER BY random() LIMIT 6
        ) AS p
    ) AS gerado
    ORDER BY random()
    LIMIT v_num_linhas_forn;
END;
$$;

CALL gerar_dados_aleatorios_autogest();
REFRESH MATERIALIZED VIEW mv_relatorio_top_produtos;
REFRESH MATERIALIZED VIEW mv_relatorio_veiculos_por_marca;
REFRESH MATERIALIZED VIEW mv_estatisticas_mensais;