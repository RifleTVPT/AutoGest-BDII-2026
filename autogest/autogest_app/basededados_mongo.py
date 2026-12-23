from datetime import datetime, timezone
import pymongo
from dadosutilizador import MONGO_URI, MONGO_DB_NAME


def get_mongo_client():
    """Cria e devolve um cliente PyMongo com timeout curto para falhar rápido se indisponível."""
    return pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)


def get_mongo_db():
    """Devolve a instância da base de dados MongoDB configurada (autogest_nosql)."""
    client = get_mongo_client()
    return client[MONGO_DB_NAME]


# ============================================================================
# SEQUÊNCIAS E OPERAÇÕES CRUD GENÉRICAS (Aulas 3, 4 e 5)
# ============================================================================
def nextval(nome):
    """Implementa uma sequência numérica em MongoDB através da coleção 'sequencias'."""
    bd = get_mongo_db()
    seq_doc = bd.sequencias.find_one_and_update(
        {"_id": nome},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=pymongo.ReturnDocument.AFTER,
    )
    return seq_doc["seq"]


def insere_doc(col, camps, vals):
    """Insere um documento na coleção `col` atribuindo `_id` sequencial via `nextval`."""
    campos = ["_id"] + list(camps)
    valores = [nextval(col)] + list(vals)
    doc = dict(zip(campos, valores))
    bd = get_mongo_db()
    res = bd[col].insert_one(doc)
    return res.inserted_id


def atualiza_doc(col, filtro, atualizacao, multi=False):
    """Atualiza um ou vários documentos na coleção `col`."""
    bd = get_mongo_db()
    update_op = atualizacao if any(k.startswith("$") for k in atualizacao) else {"$set": atualizacao}
    if multi:
        res = bd[col].update_many(filtro, update_op)
    else:
        res = bd[col].update_one(filtro, update_op)
    return res.modified_count


def elimina_doc(col, filtro, multi=False):
    """Remove um ou vários documentos da coleção `col`."""
    bd = get_mongo_db()
    if multi:
        res = bd[col].delete_many(filtro)
    else:
        res = bd[col].delete_one(filtro)
    return res.deleted_count


def consulta_docs(col, filtro=None, projecao=None, ordenacao=None, limite=None):
    """Consulta documentos na coleção `col` com filtro, projeção, ordenação e limite opcionais."""
    bd = get_mongo_db()
    cursor = bd[col].find(filtro or {}, projecao)
    if ordenacao:
        cursor = cursor.sort(ordenacao)
    if limite:
        cursor = cursor.limit(limite)
    return list(cursor)


# ============================================================================
# COLEÇÃO 1: projetos_tuning (Arrays embutidos + subdocumentos)
# ============================================================================
def listar_projetos_tuning(filtro=None, limite=None):
    """Lista os projetos de tuning registados no MongoDB, do mais recente para o mais antigo."""
    docs = consulta_docs("projetos_tuning", filtro=filtro, ordenacao=[("_id", -1)], limite=limite)
    for d in docs:
        d["id"] = d.get("_id")
    return docs


def inserir_projeto_tuning(
    id_veiculo_ref,
    nome_projeto,
    potencia_original,
    potencia_alterada,
    detalhes_modificacao,
    estado="Em Execução",
    dados_cliente_pedido=None,
):
    """Regista um projeto de tuning com leitura inicial de dinamómetro embutida."""
    leituras_iniciais = [
        {
            "fase": "Stock (Original)",
            "potencia_cv": int(potencia_original),
            "binario_nm": None,
            "pressao_turbo_bar": None,
            "registado_em": datetime.now(timezone.utc),
        },
        {
            "fase": "Alvo / Final",
            "potencia_cv": int(potencia_alterada),
            "binario_nm": None,
            "pressao_turbo_bar": None,
            "registado_em": datetime.now(timezone.utc),
        },
    ]

    campos = [
        "id_veiculo_ref",
        "nome_projeto",
        "potencia_original",
        "potencia_alterada",
        "detalhes_modificacao",
        "estado",
        "leituras_dinamometro",
        "data_criacao",
    ]
    valores = [
        int(id_veiculo_ref),
        nome_projeto,
        int(potencia_original),
        int(potencia_alterada),
        detalhes_modificacao,
        estado,
        leituras_iniciais,
        datetime.now(timezone.utc),
    ]

    if dados_cliente_pedido:
        campos.append("pedido_origem")
        valores.append(dados_cliente_pedido)

    return insere_doc("projetos_tuning", campos, valores)


def adicionar_leitura_dinamometro(projeto_id, fase, potencia_cv, binario_nm=None, pressao_turbo_bar=None):
    """Adiciona uma nova leitura ao array embutido `leituras_dinamometro` usando `$push`."""
    leitura = {
        "fase": fase,
        "potencia_cv": int(potencia_cv),
        "binario_nm": binario_nm,
        "pressao_turbo_bar": pressao_turbo_bar,
        "registado_em": datetime.now(timezone.utc),
    }
    return atualiza_doc(
        "projetos_tuning",
        {"_id": int(projeto_id)},
        {"$push": {"leituras_dinamometro": leitura}},
    )


def atualizar_leitura_dinamometro(projeto_id, fase, potencia_cv, binario_nm=None, pressao_turbo_bar=None):
    """Atualiza uma leitura específica dentro do array `leituras_dinamometro` com `arrayFilters`."""
    bd = get_mongo_db()
    res = bd.projetos_tuning.update_one(
        {"_id": int(projeto_id)},
        {
            "$set": {
                "leituras_dinamometro.$[elem].potencia_cv": int(potencia_cv),
                "leituras_dinamometro.$[elem].binario_nm": binario_nm,
                "leituras_dinamometro.$[elem].pressao_turbo_bar": pressao_turbo_bar,
            }
        },
        array_filters=[{"elem.fase": fase}],
    )
    return res.modified_count


def remover_leitura_dinamometro(projeto_id, fase):
    """Remove uma leitura do array `leituras_dinamometro` usando `$pull`."""
    return atualiza_doc(
        "projetos_tuning",
        {"_id": int(projeto_id)},
        {"$pull": {"leituras_dinamometro": {"fase": fase}}},
    )


def obter_projeto_tuning(projeto_id):
    docs = consulta_docs("projetos_tuning", {"_id": int(projeto_id)}, limite=1)
    if not docs:
        return None
    doc = docs[0]
    doc["id"] = doc.get("_id")
    return doc


def atualizar_estado_projeto_tuning(projeto_id, novo_estado, id_servico_pg=None, potencia_alterada=None):
    campos_set = {"estado": novo_estado}
    if id_servico_pg is not None:
        campos_set["id_servico_pg"] = int(id_servico_pg)
    if potencia_alterada is not None:
        campos_set["potencia_alterada"] = int(potencia_alterada)
    return atualiza_doc(
        "projetos_tuning",
        {"_id": int(projeto_id)},
        {"$set": campos_set},
    )


def sincronizar_estado_tuning_por_servico(id_servico_pg, novo_estado_servico):
    estado_mongo = "Concluído" if novo_estado_servico in ("Concluído", "Concluido", "Faturado") else novo_estado_servico
    bd = get_mongo_db()
    res = bd.projetos_tuning.update_many(
        {"id_servico_pg": int(id_servico_pg)},
        {"$set": {"estado": estado_mongo}},
    )
    return res.modified_count


# ============================================================================
# COLEÇÃO 2: faturas_exportadas (Snapshots JSON vindos do PostgreSQL)
# ============================================================================
def guardar_fatura_exportada(num_fatura, doc):
    """Guarda ou atualiza o snapshot JSON da fatura na coleção `faturas_exportadas`."""
    bd = get_mongo_db()
    existente = bd.faturas_exportadas.find_one({"num_fatura_ext": int(num_fatura)})
    agora = datetime.now(timezone.utc)
    if existente:
        atualiza_doc(
            "faturas_exportadas",
            {"_id": existente["_id"]},
            {"snapshot": doc, "atualizado_em": agora},
        )
        return existente["_id"]

    return insere_doc(
        "faturas_exportadas",
        ["num_fatura_ext", "snapshot", "exportado_em"],
        [int(num_fatura), doc, agora],
    )


def listar_faturas_exportadas(limite=10):
    """Lista os snapshots de faturas exportadas para MongoDB."""
    return consulta_docs("faturas_exportadas", ordenacao=[("_id", -1)], limite=limite)


# ============================================================================
# COLEÇÃO 3: estatisticas_vendas (Sincronização periódica PG -> MongoDB)
# ============================================================================
def obter_colecao_estatisticas():
    """Devolve a coleção `estatisticas_vendas`."""
    return get_mongo_db()["estatisticas_vendas"]


def obter_estatisticas_dashboard():
    """Lê os documentos pré-calculados de `estatisticas_vendas` sem falhar se MongoDB estiver offline."""
    try:
        return consulta_docs("estatisticas_vendas", projecao={"_id": 0})
    except Exception:
        return []


def atualizar_estatisticas(estatistica_dia_anterior, estatistica_semana_anterior, estatistica_mes_anterior):
    """Substitui de forma idempotente os 3 documentos diários em `estatisticas_vendas`."""
    colecao = obter_colecao_estatisticas()
    colecao.delete_many({"tipo": {"$in": ["dia_anterior", "semana_anterior", "mes_anterior"]}})

    campos = ["tipo", "dados", "atualizado_em"]
    agora = datetime.now(timezone.utc)
    for estatistica in (estatistica_dia_anterior, estatistica_semana_anterior, estatistica_mes_anterior):
        valores = [
            estatistica["tipo"],
            estatistica.get("dados", estatistica.get("produtos", {})),
            agora,
        ]
        insere_doc("estatisticas_vendas", campos, valores)


def atualizar_estatisticas_periodicas(estatistica_dia_anterior, estatistica_semana_anterior, estatistica_mes_anterior):
    """Alias utilizado pelo comando `popular_mongo.py` para atualizar os 3 documentos diários."""
    return atualizar_estatisticas(
        estatistica_dia_anterior,
        estatistica_semana_anterior,
        estatistica_mes_anterior,
    )


def atualizar_estatistica_ultima_hora(estatistica):
    """Substitui de forma idempotente apenas o documento `ultima_hora` em `estatisticas_vendas`."""
    colecao = obter_colecao_estatisticas()
    colecao.delete_many({"tipo": "ultima_hora"})

    campos = ["tipo", "dados", "atualizado_em"]
    valores = [
        estatistica["tipo"],
        estatistica.get("dados", estatistica.get("produtos", {})),
        datetime.now(timezone.utc),
    ]
    insere_doc("estatisticas_vendas", campos, valores)


# ============================================================================
# COLEÇÃO 4: avaliacoes_stand (Avaliações e comentários públicos)
# ============================================================================
def listar_avaliacoes(limite=4):
    """Lista as avaliações públicas dos clientes."""
    return consulta_docs("avaliacoes_stand", projecao={"_id": 0}, ordenacao=[("_id", -1)], limite=limite)


def inserir_avaliacao(autor, classificacao, comentario, id_cliente=None):
    """Regista uma avaliação de cliente na coleção `avaliacoes_stand`."""
    campos = ["autor", "classificacao", "comentario", "data_avaliacao"]
    valores = [autor, int(classificacao), comentario, datetime.now(timezone.utc)]
    if id_cliente is not None:
        campos.append("id_cliente")
        valores.append(int(id_cliente))
    return insere_doc("avaliacoes_stand", campos, valores)


# ============================================================================
# INICIALIZAÇÃO: ÍNDICES E VALIDAÇÃO DE SCHEMA (Aulas 5 e 7)
# ============================================================================
def inicializar_indices_e_validacoes():
    """Cria índices e regras `$jsonSchema` nas coleções principais do MongoDB."""
    bd = get_mongo_db()

    # Índices para consultas frequentes (Estratégia ESR - Aula 7)
    bd.projetos_tuning.create_index([("id_veiculo_ref", pymongo.ASCENDING)])
    bd.faturas_exportadas.create_index([("num_fatura_ext", pymongo.ASCENDING)], unique=True)
    bd.estatisticas_vendas.create_index([("tipo", pymongo.ASCENDING)], unique=True)
    bd.avaliacoes_stand.create_index([("classificacao", pymongo.DESCENDING)])

    # Validação de schema em `avaliacoes_stand` (Aula 5)
    try:
        if "avaliacoes_stand" not in bd.list_collection_names():
            bd.create_collection("avaliacoes_stand")
        bd.command({
            "collMod": "avaliacoes_stand",
            "validator": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["autor", "classificacao", "comentario"],
                    "properties": {
                        "autor": {"bsonType": "string"},
                        "classificacao": {
                            "bsonType": "int",
                            "minimum": 1,
                            "maximum": 5,
                            "description": "A classificação tem de estar entre 1 e 5",
                        },
                        "comentario": {"bsonType": "string"},
                    },
                }
            },
            "validationLevel": "strict",
            "validationAction": "error",
        })
    except Exception:
        pass
