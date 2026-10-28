// FICHEIRO NOSQL: Inicialização do MongoDB

db = db.getSiblingDB('autogest_nosql');

// Limpeza prévia
db.projetos_tuning.drop();
db.faturas_exportadas_json.drop();
db.estatisticas_vendas.drop();
db.avaliacoes_servicos.drop();

// 1. Coleção projetos_tuning
db.projetos_tuning.insertMany([
  {
    "id_veiculo_ref": 1,
    "estagio_tuning": "Stage 2",
    "fase_projeto": "Concluído",
    "medicao_dinamometro": {
      "potencia_original_hp": 150,
      "potencia_final_hp": 210,
      "binario_nm": 420,
      "grafico_curva_potencia_file": "curva_p210_v1.pdf"
    },
    "especificacoes_tecnicas_extras": [
      { "item": "Pressão de Turbo Bar", "valor": "1.8" },
      { "item": "Combustível Recomendado", "valor": "98 Octanas" }
    ],
    "data_conclusao": "2026-09-28"
  }
]);

// 2. Coleção faturas_exportadas_json
db.faturas_exportadas_json.insertMany([
  {
    "num_fatura_ext": "FT2026/102",
    "data_exportacao": "2026-09-29T10:30:00Z",
    "cliente": {
      "nome": "João Silva",
      "nif": "251234567"
    },
    "itens_faturados": [
      { "descricao": "Serviço Reparação e Pintura", "qtd": 1, "preco_unitario": 600.00 },
      { "descricao": "Kit Suspensão Desportiva", "qtd": 1, "preco_unitario": 450.00 }
    ],
    "valor_total_com_iva": 1050.00
  }
]);

// 3. Coleção estatisticas_vendas
db.estatisticas_vendas.insertMany([
  {
    "periodo": "2026-W39",
    "tipo_relatorio": "Semanal",
    "total_faturado_veiculos": 35000.00,
    "total_faturado_pecas_oficina": 3200.00,
    "carros_vendidos": 2,
    "servicos_oficina_concluidos": 9
  }
]);

// 4. Coleção avaliacoes_servicos
db.avaliacoes_servicos.insertMany([
  {
    "id_cliente_ref": 1,
    "id_veiculo_ref": 1,
    "classificacao_estrelas": 5,
    "comentario": "Excelente trabalho na reparação e no projeto Stage 2. O carro ficou impecável!",
    "data_avaliacao": "2026-09-29"
  }
]);

print("Base de Dados NoSQL 'autogest_nosql' inicializada com sucesso!");