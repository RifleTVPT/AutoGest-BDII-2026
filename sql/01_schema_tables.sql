DROP TABLE IF EXISTS linha_fatura_fornecedor CASCADE;
DROP TABLE IF EXISTS fatura_fornecedor CASCADE;
DROP TABLE IF EXISTS fornecedor CASCADE;
DROP TABLE IF EXISTS linha_fatura_cliente CASCADE;
DROP TABLE IF EXISTS fatura_cliente CASCADE;
DROP TABLE IF EXISTS linha_servico CASCADE;
DROP TABLE IF EXISTS servico_oficina CASCADE;
DROP TABLE IF EXISTS componente_peca CASCADE;
DROP TABLE IF EXISTS taxa_iva CASCADE;
DROP TABLE IF EXISTS veiculo CASCADE;
DROP TABLE IF EXISTS cliente CASCADE;

-- 1. TABELA CLIENTE (Responsável: André Correia)
CREATE TABLE cliente (
    id_cliente INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    nif CHAR(9) NOT NULL,
    telemovel VARCHAR(15) NOT NULL,
    email VARCHAR(100)
);

-- 2. TABELA VEICULO (Responsável: André Correia)
CREATE TABLE veiculo (
    id_veiculo INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_cliente INT REFERENCES cliente(id_cliente) ON DELETE SET NULL,
    matricula VARCHAR(10) NOT NULL,
    vin VARCHAR(17) NOT NULL,
    marca VARCHAR(50) NOT NULL,
    modelo VARCHAR(50) NOT NULL,
    ano_fabrico INT NOT NULL CHECK (ano_fabrico >= 1886),
    combustivel VARCHAR(20) NOT NULL,
    quilometragem_atual INT NOT NULL DEFAULT 0 CHECK (quilometragem_atual >= 0),
    preco_venda NUMERIC(10,2) CHECK (preco_venda IS NULL OR preco_venda >= 0),
    estado VARCHAR(25) NOT NULL
);

-- 3. TABELA TAXA_IVA (Responsável: Gabriel Soares)
CREATE TABLE taxa_iva (
    id_iva INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    percentagem NUMERIC(4,2) NOT NULL CHECK (percentagem >= 0),
    descricao VARCHAR(50) NOT NULL
);

-- 4. TABELA COMPONENTE_PECA (Responsável: Diogo Martins)
CREATE TABLE componente_peca (
    cod_peca VARCHAR(20) PRIMARY KEY,
    id_iva INT NOT NULL REFERENCES taxa_iva(id_iva),
    designacao VARCHAR(100) NOT NULL,
    categoria VARCHAR(50) NOT NULL,
    preco_unitario NUMERIC(10,2) NOT NULL CHECK (preco_unitario >= 0),
    stock INT NOT NULL DEFAULT 0 CHECK (stock >= 0),
    stock_seguranca INT NOT NULL DEFAULT 5 CHECK (stock_seguranca >= 0)
);

-- 5. TABELA SERVICO_OFICINA (Responsável: Diogo Martins)
CREATE TABLE servico_oficina (
    id_servico INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_cliente INT NOT NULL REFERENCES cliente(id_cliente),
    id_veiculo INT NOT NULL REFERENCES veiculo(id_veiculo),
    data_agendamento TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    km_no_registo INT NOT NULL CHECK (km_no_registo >= 0),
    tipo_servico VARCHAR(50) NOT NULL,
    descricao_pedido VARCHAR(255) NOT NULL,
    valor_mao_obra NUMERIC(10,2) NOT NULL DEFAULT 0.00 CHECK (valor_mao_obra >= 0),
    estado_servico VARCHAR(25) NOT NULL DEFAULT 'Agendado'
);

-- 6. TABELA LINHA_SERVICO (Responsável: Guilherme Costa)
CREATE TABLE linha_servico (
    id_linha_servico INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_servico INT NOT NULL REFERENCES servico_oficina(id_servico) ON DELETE CASCADE,
    cod_peca VARCHAR(20) NOT NULL REFERENCES componente_peca(cod_peca),
    quantidade_usada INT NOT NULL CHECK (quantidade_usada > 0),
    preco_aplicado NUMERIC(10,2) NOT NULL CHECK (preco_aplicado >= 0),
    taxa_iva_aplicada NUMERIC(4,2) NOT NULL CHECK (taxa_iva_aplicada >= 0)
);

-- 7. TABELA FATURA_CLIENTE (Responsável: Guilherme Costa)
CREATE TABLE fatura_cliente (
    num_fatura INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_cliente INT NOT NULL REFERENCES cliente(id_cliente),
    data_emissao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valor_total NUMERIC(10,2) NOT NULL DEFAULT 0.00 CHECK (valor_total >= 0)
);

-- 8. TABELA LINHA_FATURA_CLIENTE (Responsável: Guilherme Costa)
-- Cada linha referencia exatamente uma peça, um veículo ou um serviço de oficina
CREATE TABLE linha_fatura_cliente (
    num_linha INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    num_fatura INT NOT NULL REFERENCES fatura_cliente(num_fatura) ON DELETE CASCADE,
    cod_peca VARCHAR(20) REFERENCES componente_peca(cod_peca),
    id_veiculo INT REFERENCES veiculo(id_veiculo),
    id_servico INT REFERENCES servico_oficina(id_servico),
    quantidade INT NOT NULL DEFAULT 1 CHECK (quantidade > 0),
    preco_aplicado_linha NUMERIC(10,2) NOT NULL CHECK (preco_aplicado_linha >= 0),
    taxa_iva_aplicada NUMERIC(4,2) NOT NULL CHECK (taxa_iva_aplicada >= 0),
    CONSTRAINT chk_tipo_item_linha_fatura CHECK (
        (CASE WHEN cod_peca IS NOT NULL THEN 1 ELSE 0 END +
         CASE WHEN id_veiculo IS NOT NULL THEN 1 ELSE 0 END +
         CASE WHEN id_servico IS NOT NULL THEN 1 ELSE 0 END) = 1
    )
);

-- 9. TABELA FORNECEDOR (Responsável: Gabriel Soares)
CREATE TABLE fornecedor (
    id_fornecedor INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome_empresa VARCHAR(100) NOT NULL,
    nif_fornecedor CHAR(9) NOT NULL,
    contacto VARCHAR(50) NOT NULL
);

-- 10. TABELA FATURA_FORNECEDOR (Responsável: Gabriel Soares)
CREATE TABLE fatura_fornecedor (
    id_fatura_fornecedor INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_fornecedor INT NOT NULL REFERENCES fornecedor(id_fornecedor),
    num_fatura_origem VARCHAR(50) NOT NULL,
    data_recepcao DATE NOT NULL DEFAULT CURRENT_DATE,
    valor_total_fornecedor NUMERIC(10,2) NOT NULL DEFAULT 0.00 CHECK (valor_total_fornecedor >= 0)
);

-- 11. TABELA LINHA_FATURA_FORNECEDOR (Responsável: Guilherme Costa)
CREATE TABLE linha_fatura_fornecedor (
    id_linha_fornecedor INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_fatura_fornecedor INT NOT NULL REFERENCES fatura_fornecedor(id_fatura_fornecedor) ON DELETE CASCADE,
    cod_peca VARCHAR(20) NOT NULL REFERENCES componente_peca(cod_peca),
    quantidade_comprada INT NOT NULL CHECK (quantidade_comprada > 0),
    preco_custo_unitario NUMERIC(10,2) NOT NULL CHECK (preco_custo_unitario >= 0),
    taxa_iva_aplicada NUMERIC(4,2) NOT NULL CHECK (taxa_iva_aplicada >= 0)
);