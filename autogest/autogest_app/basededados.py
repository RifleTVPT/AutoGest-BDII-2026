import psycopg2
from django.conf import settings

def obter_ligacao():
    db = settings.DATABASES['default']
    return psycopg2.connect(
        dbname=db['NAME'],
        user=db['USER'],
        password=db['PASSWORD'],
        host=db['HOST'],
        port=db['PORT'],
    )

# --- CLIENTES ---
def inserir_cliente(nome, nif, telemovel, email):
    ligacao = obter_ligacao()
    try:
        with ligacao.cursor() as cursor:
            cursor.execute("CALL inserir_cliente(%s, %s, %s, %s);", (nome, nif, telemovel, email))
        ligacao.commit()
    finally:
        ligacao.close()

def listar_clientes():
    ligacao = obter_ligacao()
    try:
        with ligacao.cursor() as cursor:
            cursor.execute("SELECT * FROM listar_clientes;")
            return cursor.fetchall()
    finally:
        ligacao.close()

# --- VEÍCULOS ---
def inserir_veiculo(id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, preco_venda, estado):
    ligacao = obter_ligacao()
    try:
        with ligacao.cursor() as cursor:
            cursor.execute(
                "CALL inserir_veiculo(%s, %s, %s, %s, %s, %s, %s, %s, %s);",
                (id_cliente, matricula, vin, marca, modelo, ano_fabrico, combustivel, preco_venda, estado)
            )
        ligacao.commit()
    finally:
        ligacao.close()

def listar_veiculos():
    ligacao = obter_ligacao()
    try:
        with ligacao.cursor() as cursor:
            cursor.execute("SELECT * FROM listar_veiculos;")
            return cursor.fetchall()
    finally:
        ligacao.close()