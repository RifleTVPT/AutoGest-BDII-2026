-- FICHEIRO 4: Triggers e Funções (PostgreSQL)

-- 1. TRIGGER: CONGELAR PREÇO E IVA NA LINHA DE SERVIÇO (Responsável: Guilherme Costa)
CREATE OR REPLACE FUNCTION fn_congelar_preco_e_iva_linha_servico()
RETURNS TRIGGER 
LANGUAGE plpgsql
AS $$
DECLARE
    v_preco NUMERIC(10,2);
    v_percentagem_iva NUMERIC(4,2);
BEGIN
    SELECT cp.preco_unitario, ti.percentagem
    INTO v_preco, v_percentagem_iva
    FROM componente_peca cp
    JOIN taxa_iva ti ON cp.id_iva = ti.id_iva
    WHERE cp.cod_peca = NEW.cod_peca;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Erro: O componente/peça % não existe no inventário!', NEW.cod_peca;
    END IF;

    IF NEW.preco_aplicado IS NULL OR NEW.preco_aplicado = 0 THEN
        NEW.preco_aplicado := v_preco;
    END IF;

    IF NEW.taxa_iva_aplicada IS NULL OR NEW.taxa_iva_aplicada = 0 THEN
        NEW.taxa_iva_aplicada := v_percentagem_iva;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_congelar_preco_e_iva_linha_servico ON linha_servico;

CREATE TRIGGER trg_congelar_preco_e_iva_linha_servico
BEFORE INSERT ON linha_servico
FOR EACH ROW
EXECUTE FUNCTION fn_congelar_preco_e_iva_linha_servico();


-- 2. TRIGGER: VALIDAR STOCK DISPONÍVEL ANTES DA INSERÇÃO (Responsável: Diogo Martins)
CREATE OR REPLACE FUNCTION fn_validar_stock_disponivel()
RETURNS TRIGGER 
LANGUAGE plpgsql
AS $$
DECLARE
    v_stock_atual INT;
    v_designacao VARCHAR(100);
    v_qtd_pedida INT;
BEGIN
    IF TG_TABLE_NAME = 'linha_servico' THEN
        v_qtd_pedida := NEW.quantidade_usada;
    ELSIF TG_TABLE_NAME = 'linha_fatura_cliente' THEN
        v_qtd_pedida := NEW.quantidade;
    END IF;

    SELECT stock, designacao
    INTO v_stock_atual, v_designacao
    FROM componente_peca
    WHERE cod_peca = NEW.cod_peca;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Erro: A peça com código % não foi encontrada no inventário!', NEW.cod_peca;
    END IF;

    IF v_stock_atual < v_qtd_pedida THEN
        RAISE EXCEPTION 'Stock Insuficiente! A peça "%" (Cód: %) apenas tem % unidade(s) em stock, mas tentou alocar/vender % unidade(s).',
            v_designacao, NEW.cod_peca, v_stock_atual, v_qtd_pedida;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validar_stock_linha_servico ON linha_servico;

CREATE TRIGGER trg_validar_stock_linha_servico
BEFORE INSERT OR UPDATE ON linha_servico
FOR EACH ROW
EXECUTE FUNCTION fn_validar_stock_disponivel();

DROP TRIGGER IF EXISTS trg_validar_stock_linha_fatura ON linha_fatura_cliente;

CREATE TRIGGER trg_validar_stock_linha_fatura
BEFORE INSERT OR UPDATE ON linha_fatura_cliente
FOR EACH ROW
EXECUTE FUNCTION fn_validar_stock_disponivel();