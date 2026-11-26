import json
from django.http import HttpResponse
from django.shortcuts import render, redirect
from . import basededados
from .forms import (
    ClienteForm,
    VeiculoForm,
    ComponenteForm,
    ServicoForm,
    FornecedorForm,
    TuningForm,
)


def index(request):
    return render(request, "index.html")


# --- CLIENTES ---
def clientes_view(request):
    erro = None
    if request.method == "POST":
        form = ClienteForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_cliente(
                    cd["nome"], cd["nif"], cd["telemovel"], cd["email"]
                )
                return redirect("clientes")
            except Exception as e:
                erro = str(e)
    else:
        form = ClienteForm()

    clientes = basededados.listar_clientes()
    return render(request, "clientes.html", {
        "form": form,
        "clientes": clientes,
        "erro": erro,
    })


def eliminar_cliente_view(request, cliente_id):
    if request.method == "POST":
        basededados.eliminar_cliente(cliente_id)
    return redirect("clientes")


# --- VEÍCULOS (Com Toggle Vista Normal vs. Materializada) ---
def veiculos_view(request):
    erro = None
    if request.method == "POST":
        form = VeiculoForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_veiculo(
                    cd["matricula"],
                    cd["vin"],
                    cd["marca"],
                    cd["modelo"],
                    cd["ano"],
                    cd["combustivel"],
                    cd["preco_venda"],
                    cd["estado"],
                    cd["id_cliente"],
                )
                return redirect("veiculos")
            except Exception as e:
                erro = str(e)
    else:
        form = VeiculoForm()

    modo_vista = request.GET.get("vista", "normal")
    if modo_vista == "materializada":
        relatorio = basededados.medir_consulta(
            "Relatório por Marca (Vista Materializada)",
            "SELECT * FROM mv_relatorio_veiculos_por_marca;"
        )
    else:
        relatorio = basededados.medir_consulta(
            "Relatório por Marca (Vista Simples)",
            "SELECT * FROM vw_relatorio_veiculos_por_marca;"
        )

    veiculos = basededados.listar_veiculos()
    return render(request, "veiculos.html", {
        "form": form,
        "veiculos": veiculos,
        "relatorio_marca": relatorio,
        "modo_vista": modo_vista,
        "erro": erro,
    })


def eliminar_veiculo_view(request, veiculo_id):
    if request.method == "POST":
        basededados.eliminar_veiculo(veiculo_id)
    return redirect("veiculos")


# --- COMPONENTES / INVENTÁRIO (Com Toggle Vista Normal vs. Materializada) ---
def componentes_view(request):
    erro = None
    if request.method == "POST":
        form = ComponenteForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_componente(
                    cd["cod_peca"],
                    cd["nome_peca"],
                    cd["categoria"],
                    cd["stock_atual"],
                    cd["preco_unitario"],
                    cd["id_taxa_iva"],
                )
                return redirect("componentes")
            except Exception as e:
                erro = str(e)
    else:
        form = ComponenteForm()

    modo_vista = request.GET.get("vista", "normal")
    if modo_vista == "materializada":
        relatorio = basededados.medir_consulta(
            "Top Produtos (Vista Materializada)",
            "SELECT * FROM mv_relatorio_top_produtos LIMIT 15;"
        )
    else:
        relatorio = basededados.medir_consulta(
            "Top Produtos (Vista Simples)",
            "SELECT * FROM vw_relatorio_top_produtos LIMIT 15;"
        )

    componentes = basededados.listar_componentes()
    return render(request, "componentes.html", {
        "form": form,
        "componentes": componentes,
        "relatorio_top": relatorio,
        "modo_vista": modo_vista,
        "erro": erro,
    })


def eliminar_componente_view(request, comp_id):
    if request.method == "POST":
        basededados.eliminar_componente(comp_id)
    return redirect("componentes")


# --- OFICINA / SERVIÇOS ---
def servicos_view(request):
    erro = None
    if request.method == "POST":
        form = ServicoForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_servico(
                    cd["id_cliente"],
                    cd["id_veiculo"],
                    cd["km_registo"],
                    cd["tipo_servico"],
                    cd["descricao_pedido"],
                    cd["estado_servico"],
                )
                return redirect("servicos")
            except Exception as e:
                erro = str(e)
    else:
        form = ServicoForm()

    servicos = basededados.listar_servicos()
    return render(request, "servicos.html", {
        "form": form,
        "servicos": servicos,
        "erro": erro,
    })


def servicos_registados_view(request):
    servicos = basededados.listar_servicos()
    return render(request, "servicos_registados.html", {"servicos": servicos})


def servicos_historico_view(request):
    servicos = basededados.listar_servicos_concluidos_ultimo_mes()
    return render(request, "servicos_historico.html", {"servicos": servicos})


def detalhe_servico_view(request, servico_id):
    servicos = basededados.listar_servicos()
    servico = next((s for s in servicos if s[0] == servico_id), None)
    return render(request, "detalhe_servico.html", {
        "servico": servico,
        "servico_id": servico_id,
    })


# --- FATURAS & FORNECEDORES ---
def faturas_view(request):
    faturas = basededados.listar_faturas()
    return render(request, "faturas.html", {"faturas": faturas})


def fornecedores_view(request):
    erro = None
    if request.method == "POST":
        form = FornecedorForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_fornecedor(
                    cd["nome"], cd["nif"], cd["contacto"]
                )
                return redirect("fornecedores")
            except Exception as e:
                erro = str(e)
    else:
        form = FornecedorForm()

    fornecedores = basededados.listar_fornecedores()
    return render(request, "fornecedores.html", {
        "form": form,
        "fornecedores": fornecedores,
        "erro": erro,
    })


# --- TUNING (MongoDB) ---
def tuning_view(request):
    projetos = basededados.listar_projetos_tuning()
    return render(request, "tuning.html", {"projetos": projetos})


def tuning_pedido_view(request):
    erro = None
    if request.method == "POST":
        form = TuningForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_projeto_tuning({
                    "id_servico_pg": cd["id_servico_pg"],
                    "matricula": cd["matricula"],
                    "stage_preparacao": cd["stage_preparacao"],
                    "potencia_original_cv": cd["potencia_original_cv"],
                    "potencia_alvo_cv": cd["potencia_alvo_cv"],
                    "observacoes": cd["observacoes"],
                })
                return redirect("tuning")
            except Exception as e:
                erro = str(e)
    else:
        form = TuningForm()

    return render(request, "tuning_pedido.html", {
        "form": form,
        "erro": erro,
    })


# --- FICHA 10: DESEMPENHO (ÍNDICES E VISTAS MATERIALIZADAS) ---
def desempenho_view(request):
    mensagem = None
    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "criar_indices":
            basededados.gerir_indices(criar=True)
            mensagem = "Índices secundários criados com sucesso."
        elif acao == "remover_indices":
            basededados.gerir_indices(criar=False)
            mensagem = "Índices secundários removidos (modo sem índices)."
        elif acao == "refresh_mv":
            basededados.refresh_vistas_materializadas()
            mensagem = "Vistas materializadas atualizadas com sucesso."

    resultados = basededados.executar_benchmark()
    return render(request, "desempenho.html", {
        "resultados": resultados,
        "mensagem": mensagem,
    })


# --- FICHA 10: IMPORTAÇÃO E EXPORTAÇÃO JSON (PostgreSQL <-> MongoDB) ---
def gestao_json_view(request):
    mensagem = None
    erro = None
    if request.method == "POST" and request.FILES.get("ficheiro_json"):
        try:
            dados = json.load(request.FILES["ficheiro_json"])
            total = basededados.importar_pecas_json(dados)
            mensagem = f"Sucesso: {total} peças importadas para o PostgreSQL."
        except Exception as e:
            erro = f"Erro na importação JSON: {str(e)}"

    faturas = basededados.listar_faturas()[:20]
    return render(request, "gestao_json.html", {
        "mensagem": mensagem,
        "erro": erro,
        "faturas": faturas,
    })


def exportar_fatura_view(request, num_fatura):
    doc = basededados.exportar_fatura_json(num_fatura)
    if not doc:
        return HttpResponse("Fatura não encontrada.", status=404)

    conteudo = json.dumps(doc, indent=4, ensure_ascii=False, default=str)
    response = HttpResponse(conteudo, content_type="application/json; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="fatura_{num_fatura}.json"'
    return response