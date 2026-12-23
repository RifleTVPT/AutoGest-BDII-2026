import json
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from dadosutilizador import PERFIS_DB
from . import basededados
from . import basededados_mongo
from .forms import (
    ClienteForm,
    ClienteEditarForm,
    VeiculoForm,
    VeiculoEditarForm,
    ComponenteForm,
    ComponenteEditarForm,
    ServicoForm,
    FornecedorForm,
    FornecedorEditarForm,
    TuningForm,
    TuningRequestForm,
    LoginForm,
    RegistoClienteForm,
    validar_matricula_portuguesa,
    validar_vin_automovel,
)


def _perfil_sessao(request):
    perfil = request.session.get("perfil_db", "publico")
    if perfil not in PERFIS_DB:
        perfil = "publico"
    return perfil


def _contexto_base(request, extra=None):
    perfil = _perfil_sessao(request)
    ctx = {
        "perfil_atual": perfil,
        "perfil_info": PERFIS_DB[perfil],
        "utilizador_nome": request.session.get("utilizador_nome"),
        "utilizador_username": request.session.get("utilizador_username"),
        "utilizador_id_cliente": request.session.get("utilizador_id_cliente"),
    }
    if extra:
        ctx.update(extra)
    return ctx


def _iniciar_sessao_utilizador(request, conta):
    request.session["perfil_db"] = conta["perfil"]
    request.session["utilizador_username"] = conta["username"]
    request.session["utilizador_nome"] = conta["nome_completo"]
    request.session["utilizador_id_cliente"] = conta["id_cliente"]


def login_view(request):
    erro = None
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                conta = basededados.autenticar_utilizador(cd["username"], cd["password"], perfil="publico")
                if conta and conta["perfil"] in PERFIS_DB:
                    try:
                        conn_teste = basededados.get_pg_connection(conta["perfil"])
                        conn_teste.close()
                    except Exception:
                        erro = "Falha de autenticação na base de dados para este perfil. Verifique as credenciais configuradas para o perfil no servidor PostgreSQL."
                    else:
                        _iniciar_sessao_utilizador(request, conta)
                        return redirect("index")
                erro = "Utilizador ou palavra-passe inválidos."
            except Exception as e:
                erro = str(e)
    else:
        form = LoginForm()

    return render(request, "login.html", _contexto_base(request, {
        "form": form,
        "erro": erro,
    }))


def registo_view(request):
    erro = None
    if request.method == "POST":
        form = RegistoClienteForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.registar_utilizador_cliente(
                    cd["nome"], cd["nif"], cd["telemovel"], cd["email"],
                    cd["username"], cd["password"], perfil="publico"
                )
                conta = basededados.autenticar_utilizador(cd["username"], cd["password"], perfil="publico")
                if conta:
                    _iniciar_sessao_utilizador(request, conta)
                else:
                    request.session["perfil_db"] = "cliente"
                return redirect("index")
            except Exception as e:
                erro = str(e)
    else:
        form = RegistoClienteForm()

    return render(request, "registo.html", _contexto_base(request, {
        "form": form,
        "erro": erro,
    }))


def verificar_email_registo_view(request):
    email = request.GET.get("email", "").strip()
    if not email or "@" not in email:
        return JsonResponse({"existe_ficha": False, "tem_conta": False})
    try:
        info = basededados.verificar_ficha_cliente_por_email(email, perfil="publico")
        return JsonResponse(info)
    except Exception:
        return JsonResponse({"existe_ficha": False, "tem_conta": False})


def logout_view(request):
    request.session.flush()
    return redirect("index")


# --- PÁGINA INICIAL (Pública / Não Autenticada por omissão) ---
def index(request):
    perfil = _perfil_sessao(request)
    erro_registo = None

    if request.method == "POST":
        form_registo = RegistoClienteForm(request.POST)
        if form_registo.is_valid():
            cd = form_registo.cleaned_data
            try:
                basededados.registar_utilizador_cliente(
                    cd["nome"], cd["nif"], cd["telemovel"], cd["email"],
                    cd["username"], cd["password"], perfil="publico"
                )
                conta = basededados.autenticar_utilizador(cd["username"], cd["password"], perfil="publico")
                if conta:
                    _iniciar_sessao_utilizador(request, conta)
                else:
                    request.session["perfil_db"] = "cliente"
                return redirect("index")
            except Exception as e:
                erro_registo = str(e)
    else:
        form_registo = RegistoClienteForm()

    try:
        veiculos_destaque = basededados.listar_veiculos(perfil=perfil, apenas_disponiveis=True, limite=6)
        pecas_destaque = basededados.listar_componentes(perfil=perfil, limite=6)
        resumo_marcas = basededados.listar_resumo_marcas_publico(perfil=perfil)
    except Exception as e:
        if perfil != "publico":
            request.session.flush()
            perfil = "publico"
            erro_registo = f"Sessão terminada por erro de ligação do perfil à base de dados: {e}"
            veiculos_destaque = basededados.listar_veiculos(perfil="publico", apenas_disponiveis=True, limite=6)
            pecas_destaque = basededados.listar_componentes(perfil="publico", limite=6)
            resumo_marcas = basededados.listar_resumo_marcas_publico(perfil="publico")
        else:
            veiculos_destaque, pecas_destaque, resumo_marcas = [], [], []
            erro_registo = str(e)
    estatisticas_mongo = basededados_mongo.obter_estatisticas_dashboard()
    try:
        avaliacoes = basededados_mongo.listar_avaliacoes(limite=4)
    except Exception:
        avaliacoes = []

    return render(
        request,
        "index.html",
        _contexto_base(request, {
            "veiculos_destaque": veiculos_destaque,
            "pecas_destaque": pecas_destaque,
            "resumo_marcas": resumo_marcas,
            "estatisticas_mongo": estatisticas_mongo,
            "avaliacoes": avaliacoes,
            "form_registo": form_registo,
            "erro": erro_registo,
        }),
    )


def avaliacao_stand_view(request):
    perfil = _perfil_sessao(request)
    if perfil != "cliente":
        return redirect("index")
    if request.method == "POST":
        autor = (request.session.get("utilizador_nome") or request.session.get("utilizador_username") or "Cliente").strip()
        classificacao = int(request.POST.get("classificacao", 5) or 5)
        comentario = request.POST.get("comentario", "").strip()
        id_cliente = request.session.get("utilizador_id_cliente")
        if comentario and 1 <= classificacao <= 5:
            basededados_mongo.inserir_avaliacao(autor, classificacao, comentario, id_cliente=id_cliente)
    return redirect("index")


# --- CLIENTES ---
def clientes_view(request):
    perfil = _perfil_sessao(request)
    erro = request.session.pop("erro_acao", None)
    if request.method == "POST":
        form = ClienteForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.inserir_cliente(
                    cd["nome"], cd["nif"], cd["telemovel"], cd["email"], perfil=perfil
                )
                return redirect("clientes")
            except Exception as e:
                erro = str(e)
    else:
        form = ClienteForm()

    q_nif = request.GET.get("nif", "").strip()
    q_nome = request.GET.get("nome", "").strip()
    modo_indices = request.GET.get("indices", "com")
    usar_indices = modo_indices != "sem"
    pesquisa_resultado = None

    try:
        if q_nif or q_nome:
            pesquisa_resultado = basededados.pesquisar_clientes(
                nif=q_nif or None,
                nome=q_nome or None,
                perfil=perfil,
                usar_indices=usar_indices,
            )
            clientes = pesquisa_resultado["linhas"] if pesquisa_resultado else []
        else:
            clientes = basededados.listar_clientes(perfil=perfil)
    except Exception as e:
        clientes = []
        erro = erro or f"Acesso negado para o perfil atual ({PERFIS_DB[perfil]['label']}): {e}"

    return render(request, "clientes.html", _contexto_base(request, {
        "form": form,
        "clientes": clientes,
        "pesquisa_resultado": pesquisa_resultado,
        "modo_indices": modo_indices,
        "q_nif": q_nif,
        "q_nome": q_nome,
        "erro": erro,
    }))


def eliminar_cliente_view(request, cliente_id):
    perfil = _perfil_sessao(request)
    if request.method == "POST":
        try:
            basededados.eliminar_cliente(cliente_id, perfil=perfil)
        except Exception as e:
            msg = str(e)
            if "foreign key" in msg.lower() or "violates" in msg.lower():
                request.session["erro_acao"] = "Não é possível remover este cliente porque existem faturas ou serviços de oficina associados na base de dados."
            else:
                request.session["erro_acao"] = f"Erro ao remover cliente: {msg}"
    return redirect("clientes")


def editar_cliente_view(request, cliente_id):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "admin"):
        request.session["erro_acao"] = "Apenas o Gestor Comercial ou Administrador podem editar fichas de clientes."
        return redirect("clientes")

    registo = basededados.obter_cliente_completo(cliente_id, perfil=perfil)
    if not registo:
        request.session["erro_acao"] = "Cliente não encontrado."
        return redirect("clientes")

    erro = None
    if request.method == "POST":
        form = ClienteEditarForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.atualizar_cliente(
                    cliente_id, cd["nome"], cd["nif"], cd["telemovel"], cd["email"], perfil=perfil
                )
                return redirect("clientes")
            except Exception as e:
                erro = str(e)
    else:
        form = ClienteEditarForm(initial={
            "nome": registo[1],
            "nif": (registo[2] or "").strip(),
            "telemovel": (registo[3] or "").strip(),
            "email": registo[4] or "",
        })

    return render(request, "editar_registo.html", _contexto_base(request, {
        "titulo": f"Editar Ficha de Cliente #{cliente_id}",
        "nota": "Apenas são editáveis os dados da ficha comercial do cliente. Credenciais de acesso (username e palavra-passe) não são expostas nem alteradas neste ecrã.",
        "form": form,
        "voltar_url": "clientes",
        "erro": erro,
    }))


# --- VEÍCULOS ---
def veiculos_view(request):
    perfil = _perfil_sessao(request)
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
                    perfil=perfil,
                )
                return redirect("veiculos")
            except Exception as e:
                erro = str(e)
    else:
        form = VeiculoForm()

    modo_vista = request.GET.get("vista", "normal")
    q_matricula = request.GET.get("matricula", "").strip()
    q_marca = request.GET.get("marca", "").strip()
    modo_indices = request.GET.get("indices", "com")
    usar_indices = modo_indices != "sem"
    pesquisa_resultado = None
    id_cliente_sessao = request.session.get("utilizador_id_cliente")
    erro = erro or request.session.pop("erro_compra", None)

    relatorio = basededados.obter_relatorio_veiculos_marca(
        materializada=(modo_vista == "materializada"),
        perfil=perfil,
    )
    if q_matricula or q_marca:
        pesquisa_resultado = basededados.pesquisar_veiculos(
            matricula=q_matricula or None,
            marca=q_marca or None,
            perfil=perfil,
            usar_indices=usar_indices,
        )
        veiculos = pesquisa_resultado["linhas"] if pesquisa_resultado else []
        if perfil in ("publico", "cliente"):
            veiculos = [v for v in veiculos if str(v[8]) == "Disponível no Stand"]
    else:
        veiculos = basededados.listar_veiculos(
            perfil=perfil,
            apenas_disponiveis=(perfil in ("publico", "cliente")),
        )

    meus_veiculos = []
    if perfil == "cliente" and id_cliente_sessao:
        meus_veiculos = basededados.listar_veiculos_cliente(id_cliente_sessao, perfil=perfil)

    return render(request, "veiculos.html", _contexto_base(request, {
        "form": form,
        "veiculos": veiculos,
        "meus_veiculos": meus_veiculos,
        "relatorio_marca": relatorio,
        "modo_vista": modo_vista,
        "pesquisa_resultado": pesquisa_resultado,
        "modo_indices": modo_indices,
        "q_matricula": q_matricula,
        "q_marca": q_marca,
        "erro": erro,
    }))


def comprar_veiculo_view(request, veiculo_id):
    perfil = _perfil_sessao(request)
    id_cliente = request.session.get("utilizador_id_cliente")
    if perfil != "cliente" or not id_cliente:
        request.session["erro_compra"] = "Apenas clientes autenticados com ficha de cliente associada podem comprar viaturas."
        return redirect("veiculos")
    if request.method == "POST":
        try:
            num_fatura = basededados.comprar_veiculo(id_cliente, veiculo_id, perfil=perfil)
            return redirect(f"/faturas/?detalhe={num_fatura}")
        except Exception as e:
            request.session["erro_compra"] = str(e)
    return redirect("veiculos")


def eliminar_veiculo_view(request, veiculo_id):
    perfil = _perfil_sessao(request)
    if request.method == "POST":
        try:
            basededados.eliminar_veiculo(veiculo_id, perfil=perfil)
        except Exception as e:
            msg = str(e)
            if "foreign key" in msg.lower() or "violates" in msg.lower():
                request.session["erro_compra"] = "Não é possível remover esta viatura porque existem serviços de oficina ou faturas associadas."
            else:
                request.session["erro_compra"] = f"Erro ao remover viatura: {msg}"
    return redirect("veiculos")


def editar_veiculo_view(request, veiculo_id):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "admin"):
        request.session["erro_compra"] = "Apenas o Gestor Comercial ou Administrador podem editar viaturas."
        return redirect("veiculos")

    registo = basededados.obter_veiculo_completo(veiculo_id, perfil=perfil)
    if not registo:
        request.session["erro_compra"] = "Viatura não encontrada."
        return redirect("veiculos")

    erro = None
    if request.method == "POST":
        form = VeiculoEditarForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.atualizar_veiculo(
                    veiculo_id,
                    cd.get("id_cliente"),
                    cd["matricula"],
                    cd["vin"],
                    cd["marca"],
                    cd["modelo"],
                    cd["ano"],
                    cd["combustivel"],
                    cd["quilometragem_atual"],
                    cd.get("preco_venda"),
                    cd["estado"],
                    perfil=perfil,
                )
                return redirect("veiculos")
            except Exception as e:
                erro = str(e)
    else:
        form = VeiculoEditarForm(initial={
            "id_cliente": registo[1],
            "matricula": registo[2],
            "vin": registo[3],
            "marca": registo[4],
            "modelo": registo[5],
            "ano": registo[6],
            "combustivel": registo[7],
            "quilometragem_atual": registo[8],
            "preco_venda": registo[9],
            "estado": registo[10],
        })

    return render(request, "editar_registo.html", _contexto_base(request, {
        "titulo": f"Editar Viatura #{veiculo_id} ({registo[2]})",
        "nota": "A matrícula e o VIN são validados contra duplicados na base de dados. Alterações ao preço de venda não afetam faturas já emitidas.",
        "form": form,
        "voltar_url": "veiculos",
        "erro": erro,
    }))


# --- COMPONENTES / INVENTÁRIO ---
def componentes_view(request):
    perfil = _perfil_sessao(request)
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
                    perfil=perfil,
                )
                return redirect("componentes")
            except Exception as e:
                erro = str(e)
    else:
        form = ComponenteForm()

    modo_vista = request.GET.get("vista", "normal")
    q_codigo = request.GET.get("codigo", "").strip()
    q_designacao = request.GET.get("designacao", "").strip()
    modo_indices = request.GET.get("indices", "com")
    usar_indices = modo_indices != "sem"
    pesquisa_resultado = None
    erro = erro or request.session.pop("erro_compra", None)

    relatorio = basededados.obter_relatorio_top_produtos(
        materializada=(modo_vista == "materializada"),
        perfil=perfil,
    )
    if q_codigo or q_designacao:
        pesquisa_resultado = basededados.pesquisar_componentes(
            cod_peca=q_codigo or None,
            designacao=q_designacao or None,
            perfil=perfil,
            usar_indices=usar_indices,
        )
        componentes = pesquisa_resultado["linhas"] if pesquisa_resultado else []
    else:
        componentes = basededados.listar_componentes(perfil=perfil)

    carrinho = request.session.get("carrinho_pecas", {})

    return render(request, "componentes.html", _contexto_base(request, {
        "form": form,
        "componentes": componentes,
        "relatorio_top": relatorio,
        "modo_vista": modo_vista,
        "pesquisa_resultado": pesquisa_resultado,
        "modo_indices": modo_indices,
        "q_codigo": q_codigo,
        "q_designacao": q_designacao,
        "carrinho_pecas": carrinho,
        "erro": erro,
    }))


def comprar_peca_view(request):
    perfil = _perfil_sessao(request)
    id_cliente = request.session.get("utilizador_id_cliente")
    if perfil != "cliente" or not id_cliente:
        request.session["erro_compra"] = "Apenas clientes autenticados com ficha associada podem comprar peças."
        return redirect("componentes")

    if request.method == "POST":
        acao = request.POST.get("acao", "comprar_agora")
        carrinho = request.session.get("carrinho_pecas", {})

        if acao == "adicionar":
            cod = request.POST.get("cod_peca", "").strip()
            qtd = max(1, int(request.POST.get("quantidade", 1) or 1))
            if cod:
                carrinho[cod] = carrinho.get(cod, 0) + qtd
                request.session["carrinho_pecas"] = carrinho
            return redirect("componentes")

        if acao == "comprar_agora":
            cod = request.POST.get("cod_peca", "").strip()
            qtd = max(1, int(request.POST.get("quantidade", 1) or 1))
            try:
                num_fatura = basededados.comprar_pecas(id_cliente, [(cod, qtd)], perfil=perfil)
                return redirect(f"/faturas/?detalhe={num_fatura}")
            except Exception as e:
                request.session["erro_compra"] = str(e)
            return redirect("componentes")

        if acao == "finalizar_carrinho":
            if not carrinho:
                request.session["erro_compra"] = "O carrinho está vazio."
                return redirect("componentes")
            itens = [(cod, int(qtd)) for cod, qtd in carrinho.items() if int(qtd) > 0]
            try:
                num_fatura = basededados.comprar_pecas(id_cliente, itens, perfil=perfil)
                request.session["carrinho_pecas"] = {}
                return redirect(f"/faturas/?detalhe={num_fatura}")
            except Exception as e:
                request.session["erro_compra"] = str(e)
            return redirect("componentes")

    return redirect("componentes")


def limpar_carrinho_view(request):
    request.session["carrinho_pecas"] = {}
    return redirect("componentes")


def repor_stock_componente_view(request):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "mecanico", "admin"):
        request.session["erro_compra"] = "Sem permissão para repor stock no inventário."
        return redirect("componentes")
    if request.method == "POST":
        cod = request.POST.get("cod_peca", "").strip()
        try:
            qtd = int(request.POST.get("qtd_adicionar", 0) or 0)
            basededados.repor_stock_componente(cod, qtd, perfil=perfil)
        except Exception as e:
            request.session["erro_compra"] = str(e)
    return redirect("componentes")


def eliminar_componente_view(request, comp_id):
    perfil = _perfil_sessao(request)
    if request.method == "POST":
        try:
            basededados.eliminar_componente(comp_id, perfil=perfil)
        except Exception as e:
            msg = str(e)
            if "foreign key" in msg.lower() or "violates" in msg.lower():
                request.session["erro_compra"] = "Não é possível remover esta peça porque já foi utilizada em faturas ou serviços de oficina."
            else:
                request.session["erro_compra"] = f"Erro ao remover peça: {msg}"
    return redirect("componentes")


def editar_componente_view(request, comp_id):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "mecanico", "admin"):
        request.session["erro_compra"] = "Sem permissão para editar componentes do inventário."
        return redirect("componentes")

    registo = basededados.obter_componente_completo(comp_id, perfil=perfil)
    if not registo:
        request.session["erro_compra"] = "Componente não encontrado."
        return redirect("componentes")

    erro = None
    if request.method == "POST":
        form = ComponenteEditarForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.atualizar_componente(
                    registo[0],
                    cd["id_taxa_iva"],
                    cd["nome_peca"],
                    cd["categoria"],
                    cd["preco_unitario"],
                    cd["stock_atual"],
                    cd["stock_seguranca"],
                    perfil=perfil,
                )
                return redirect("componentes")
            except Exception as e:
                erro = str(e)
    else:
        form = ComponenteEditarForm(initial={
            "cod_peca": registo[0],
            "nome_peca": registo[1],
            "categoria": registo[2],
            "preco_unitario": registo[3],
            "stock_atual": registo[4],
            "stock_seguranca": registo[5],
            "id_taxa_iva": registo[6],
        })

    return render(request, "editar_registo.html", _contexto_base(request, {
        "titulo": f"Editar Peça / Componente ({registo[0]})",
        "nota": "Nota contabilística: alterações ao preço unitário ou à taxa de IVA aplicam-se apenas a futuras vendas e serviços; faturas e ordens já emitidas mantêm os valores históricos congelados.",
        "form": form,
        "voltar_url": "componentes",
        "erro": erro,
    }))


# --- OFICINA / SERVIÇOS ---
def _resolver_veiculo_cliente(request, id_cliente, perfil, km_registo=0):
    escolha = request.POST.get("veiculo_escolha", "").strip()
    if escolha == "outro":
        matricula = request.POST.get("ext_matricula", "").strip().upper()
        vin = request.POST.get("ext_vin", "").strip().upper()
        marca = request.POST.get("ext_marca", "").strip()
        modelo = request.POST.get("ext_modelo", "").strip()
        ano = request.POST.get("ext_ano", "").strip()
        combustivel = request.POST.get("ext_combustivel", "").strip()
        if not all([matricula, vin, marca, modelo, ano, combustivel]):
            raise ValueError("Preencha todos os dados do veículo externo (matrícula, VIN, marca, modelo, ano e combustível).")
        try:
            matricula = validar_matricula_portuguesa(matricula)
            vin = validar_vin_automovel(vin)
        except Exception as e:
            raise ValueError(getattr(e, "message", str(e)))
        return basededados.registar_veiculo_externo_cliente(
            id_cliente, matricula, vin, marca, modelo, int(ano), combustivel, km=km_registo, perfil=perfil
        )
    if escolha.isdigit():
        return int(escolha)
    return None


def servicos_view(request):
    perfil = _perfil_sessao(request)
    erro = None
    id_cli_sessao = request.session.get("utilizador_id_cliente")
    veiculo_param = request.GET.get("veiculo") or request.POST.get("veiculo_fixo")
    meus_veiculos = basededados.listar_veiculos_cliente(id_cli_sessao, perfil=perfil) if (perfil == "cliente" and id_cli_sessao) else []

    if request.method == "POST":
        form = ServicoForm(request.POST)
        if perfil == "cliente":
            form.fields["id_veiculo"].required = False
            form.fields["id_cliente"].required = False
        if form.is_valid():
            cd = form.cleaned_data
            id_cli_post = id_cli_sessao if (perfil == "cliente" and id_cli_sessao) else cd["id_cliente"]
            try:
                if perfil == "cliente":
                    id_veic_post = _resolver_veiculo_cliente(request, id_cli_post, perfil, km_registo=cd["km_registo"]) or cd.get("id_veiculo")
                    if not id_veic_post:
                        raise ValueError("Selecione um veículo ou registe um veículo externo.")
                else:
                    cli_row = basededados.obter_cliente_por_id(id_cli_post, perfil=perfil)
                    if not cli_row:
                        raise ValueError(f"O cliente #{id_cli_post} não existe na base de dados.")
                    id_veic_post = cd["id_veiculo"]
                    veic_row = basededados.obter_veiculo_por_id(id_veic_post, perfil=perfil)
                    if not veic_row:
                        raise ValueError(f"O veículo #{id_veic_post} não existe na base de dados.")
                    if veic_row[1] != int(id_cli_post):
                        raise ValueError(f"O veículo #{id_veic_post} não pertence ao cliente #{id_cli_post} ({cli_row[1]}).")
                basededados.inserir_servico(
                    id_cli_post,
                    id_veic_post,
                    cd["km_registo"],
                    cd["tipo_servico"],
                    cd["descricao_pedido"],
                    cd["estado_servico"],
                    perfil=perfil,
                )
                return redirect("servicos")
            except Exception as e:
                erro = str(e)
    else:
        inicial = {}
        if id_cli_sessao:
            inicial["id_cliente"] = id_cli_sessao
        if veiculo_param and str(veiculo_param).isdigit():
            inicial["id_veiculo"] = int(veiculo_param)
            v_match = next((mv for mv in meus_veiculos if mv[0] == int(veiculo_param)), None)
            if v_match and v_match[10] is not None:
                inicial["km_registo"] = v_match[10]
        form = ServicoForm(initial=inicial)

    if perfil == "cliente":
        form.fields["id_cliente"].widget.attrs["readonly"] = True
        if request.GET.get("veiculo"):
            form.fields["id_veiculo"].widget.attrs["readonly"] = True

    data_inicio = request.GET.get("data_inicio", "").strip()
    data_fim = request.GET.get("data_fim", "").strip()
    modo_indices = request.GET.get("indices", "com")
    usar_indices = modo_indices != "sem"
    ver_todos = request.GET.get("ver", "") == "todos"
    pesquisa_resultado = None
    id_cliente_filtro = request.session.get("utilizador_id_cliente") if perfil == "cliente" else None

    try:
        if data_inicio and data_fim:
            pesquisa_resultado = basededados.pesquisar_servicos_periodo(
                data_inicio, data_fim, perfil=perfil, usar_indices=usar_indices, id_cliente=id_cliente_filtro
            )
            servicos = pesquisa_resultado["linhas"]
        else:
            servicos = basededados.listar_servicos(perfil=perfil, id_cliente=id_cliente_filtro)
            if perfil in ("mecanico", "admin") and not ver_todos:
                servicos = [s for s in servicos if str(s[3]).lower() not in ("concluído", "concluido", "faturado")]
        concluidos = basededados.listar_servicos_concluidos_ultimo_mes(perfil=perfil, id_cliente=id_cliente_filtro)
    except Exception as e:
        servicos = []
        concluidos = []
        erro = erro or f"Acesso negado para o perfil atual ({PERFIS_DB[perfil]['label']}): {e}"

    pedidos_tuning_pendentes = []
    if perfil in ("mecanico", "admin"):
        try:
            pedidos_tuning_pendentes = [
                p for p in basededados_mongo.listar_projetos_tuning()
                if p.get("estado") in ("Pedido em Análise", "Orçamento Apresentado")
            ]
        except Exception:
            pedidos_tuning_pendentes = []

    return render(request, "servicos.html", _contexto_base(request, {
        "form": form,
        "meus_veiculos": meus_veiculos,
        "veiculo_fixo": int(veiculo_param) if (veiculo_param and str(veiculo_param).isdigit()) else None,
        "servicos": servicos,
        "servicos_concluidos_ultimo_mes": concluidos,
        "pedidos_tuning_pendentes": pedidos_tuning_pendentes,
        "ver_todos": ver_todos,
        "pesquisa_resultado": pesquisa_resultado,
        "modo_indices": modo_indices,
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "erro": erro,
    }))


def cliente_veiculos_api_view(request):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "mecanico", "admin"):
        return JsonResponse({"erro": "Sem permissão"}, status=403)
    id_cli = request.GET.get("id_cliente", "").strip()
    if not id_cli.isdigit():
        return JsonResponse({"existe": False, "veiculos": []})
    try:
        cli = basededados.obter_cliente_por_id(int(id_cli), perfil=perfil)
        if not cli:
            return JsonResponse({"existe": False, "veiculos": []})
        veiculos = basededados.listar_veiculos_cliente(int(id_cli), perfil=perfil)
        return JsonResponse({
            "existe": True,
            "nome": cli[1],
            "nif": cli[2],
            "veiculos": [
                {
                    "id": v[0],
                    "label": f"#{v[0]} — {v[3]} {v[4]} ({v[1]}) [{v[8]}]",
                    "km": v[10] if len(v) > 10 and v[10] is not None else 0,
                }
                for v in veiculos
            ],
        })
    except Exception:
        return JsonResponse({"existe": False, "veiculos": []})


def servicos_registados_view(request):
    perfil = _perfil_sessao(request)
    servicos = basededados.listar_servicos(perfil=perfil)
    return render(request, "servicos_registados.html", _contexto_base(request, {"servicos": servicos}))


def servicos_historico_view(request):
    perfil = _perfil_sessao(request)
    servicos = basededados.listar_servicos_concluidos_ultimo_mes(perfil=perfil)
    return render(request, "servicos_historico.html", _contexto_base(request, {"servicos": servicos}))


def detalhe_servico_view(request, servico_id):
    perfil = _perfil_sessao(request)
    erro = None
    mensagem = None

    servico = basededados.obter_servico_detalhe(servico_id, perfil=perfil)

    if request.method == "POST":
        acao = request.POST.get("acao")
        try:
            if acao == "adicionar_peca" and perfil in ("mecanico", "admin"):
                cod_peca = request.POST.get("cod_peca", "").strip()
                qtd = max(1, int(request.POST.get("quantidade", 1) or 1))
                basededados.adicionar_peca_servico(servico_id, cod_peca, qtd, perfil=perfil)
                mensagem = f"Peça {cod_peca} adicionada ao serviço e descontada do stock."
            elif acao == "remover_peca" and perfil in ("mecanico", "admin"):
                id_linha = int(request.POST.get("id_linha_servico"))
                basededados.remover_peca_servico(id_linha, perfil=perfil)
                mensagem = "Peça removida e reposta no stock."
            elif acao == "atualizar_estado" and perfil in ("mecanico", "admin"):
                novo_estado = request.POST.get("novo_estado", "Em Curso")
                basededados.atualizar_estado_servico(servico_id, novo_estado, perfil=perfil)
                try:
                    basededados_mongo.sincronizar_estado_tuning_por_servico(servico_id, novo_estado)
                except Exception:
                    pass
                mensagem = f"Estado atualizado para {novo_estado}."
            elif acao == "atualizar_mao_obra" and perfil in ("mecanico", "admin"):
                valor = request.POST.get("valor_mao_obra", "0")
                basededados.atualizar_mao_obra_servico(servico_id, valor, perfil=perfil)
                mensagem = "Valor da mão de obra atualizado."
            elif acao == "faturar_servico" and perfil in ("mecanico", "comercial", "admin"):
                if servico:
                    num_fatura = basededados.faturar_servico(servico[10], servico_id, perfil=perfil)
                    try:
                        basededados_mongo.sincronizar_estado_tuning_por_servico(servico_id, "Faturado")
                    except Exception:
                        pass
                    return redirect(f"/faturas/?detalhe={num_fatura}")
        except Exception as e:
            erro = str(e)
        servico = basededados.obter_servico_detalhe(servico_id, perfil=perfil)

    linhas_servico = basededados.listar_linhas_servico(servico_id, perfil=perfil) if servico else []
    pecas_disponiveis = [p for p in basededados.listar_componentes(perfil=perfil) if p[2] > 0] if perfil in ("mecanico", "admin") else []
    subtotal_pecas = sum(float(l[7]) for l in linhas_servico)
    mao_obra = float(servico[7] or 0) if servico else 0.0

    return render(request, "detalhe_servico.html", _contexto_base(request, {
        "servico": servico,
        "servico_id": servico_id,
        "linhas_servico": linhas_servico,
        "pecas_disponiveis": pecas_disponiveis,
        "subtotal_pecas": round(subtotal_pecas, 2),
        "mao_obra": round(mao_obra, 2),
        "total_estimado": round(subtotal_pecas + mao_obra * 1.23, 2),
        "erro": erro,
        "mensagem": mensagem,
    }))


# --- FATURAS & FORNECEDORES ---
def faturas_view(request):
    perfil = _perfil_sessao(request)
    erro = None
    data_inicio = request.GET.get("data_inicio", "").strip()
    data_fim = request.GET.get("data_fim", "").strip()
    modo_indices = request.GET.get("indices", "com")
    usar_indices = modo_indices != "sem"
    pesquisa_resultado = None
    id_cliente_filtro = request.session.get("utilizador_id_cliente") if perfil == "cliente" else None

    try:
        if data_inicio and data_fim:
            pesquisa_resultado = basededados.pesquisar_faturas_periodo(
                data_inicio, data_fim, perfil=perfil, usar_indices=usar_indices, id_cliente=id_cliente_filtro
            )
            faturas = pesquisa_resultado["linhas"]
        else:
            faturas = basededados.listar_faturas(perfil=perfil, id_cliente=id_cliente_filtro)
    except Exception as e:
        faturas = []
        erro = f"Acesso negado para o perfil atual ({PERFIS_DB[perfil]['label']}): {e}"

    detalhe_num = request.GET.get("detalhe")
    fatura_selecionada = None
    linhas_fatura = []
    if detalhe_num and detalhe_num.isdigit():
        num_int = int(detalhe_num)
        fatura_selecionada = next((f for f in faturas if f[0] == num_int), None)
        if fatura_selecionada:
            linhas_fatura = basededados.listar_linhas_fatura(num_int, perfil=perfil)

    return render(request, "faturas.html", _contexto_base(request, {
        "faturas": faturas,
        "fatura_selecionada": fatura_selecionada,
        "linhas_fatura": linhas_fatura,
        "pesquisa_resultado": pesquisa_resultado,
        "modo_indices": modo_indices,
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "erro": erro,
    }))


def peca_lookup_api_view(request):
    perfil = _perfil_sessao(request)
    cod = request.GET.get("cod_peca", "").strip()
    if not cod or perfil not in ("comercial", "admin"):
        return JsonResponse({"existe": False})
    try:
        peca = basededados.obter_componente_completo(cod, perfil=perfil)
        if not peca:
            return JsonResponse({"existe": False})
        return JsonResponse({
            "existe": True,
            "cod_peca": peca[0],
            "designacao": peca[1],
            "categoria": peca[2],
            "preco_unitario": str(peca[3]),
            "stock": peca[4],
            "id_iva": peca[6],
        })
    except Exception:
        return JsonResponse({"existe": False})


def fornecedores_view(request):
    perfil = _perfil_sessao(request)
    erro = request.session.pop("erro_fornecedor", None)
    form = FornecedorForm()

    if request.method == "POST":
        acao = request.POST.get("acao", "registo_fornecedor")
        if acao == "registo_fatura_fornecedor":
            if perfil not in ("comercial", "admin"):
                erro = "Apenas o Gestor Comercial ou Administrador podem registar faturas de fornecedor."
            else:
                try:
                    id_fornecedor = int(request.POST.get("id_fornecedor", 0) or 0)
                    num_origem = request.POST.get("num_fatura_origem", "").strip()
                    data_recepcao = request.POST.get("data_recepcao", "").strip() or None
                    cods = request.POST.getlist("cod_peca")
                    desigs = request.POST.getlist("designacao")
                    cats = request.POST.getlist("categoria")
                    ivas = request.POST.getlist("id_iva")
                    precos = request.POST.getlist("preco_venda")
                    qtds = request.POST.getlist("quantidade_comprada")

                    if id_fornecedor <= 0:
                        raise ValueError("Selecione um fornecedor válido.")

                    itens = []
                    for idx, cod in enumerate(cods):
                        cod_limpo = (cod or "").strip().upper()
                        if not cod_limpo:
                            continue
                        itens.append({
                            "cod_peca": cod_limpo,
                            "designacao": (desigs[idx] if idx < len(desigs) else "").strip(),
                            "categoria": (cats[idx] if idx < len(cats) else "Outros").strip(),
                            "id_iva": int((ivas[idx] if idx < len(ivas) else 3) or 3),
                            "preco_venda": float((precos[idx] if idx < len(precos) else 0) or 0),
                            "quantidade": int((qtds[idx] if idx < len(qtds) else 0) or 0),
                        })

                    id_fat = basededados.registar_fatura_fornecedor_lote(
                        id_fornecedor=id_fornecedor,
                        num_origem=num_origem,
                        data_recepcao=data_recepcao,
                        itens=itens,
                        perfil=perfil,
                    )
                    return redirect(f"/fornecedores/?detalhe={id_fat}")
                except Exception as e:
                    erro = str(e)
        else:
            form = FornecedorForm(request.POST)
            if form.is_valid():
                cd = form.cleaned_data
                try:
                    basededados.inserir_fornecedor(
                        cd["nome_fornecedor"], cd["nif_fornecedor"], cd["contacto"], perfil=perfil
                    )
                    return redirect("fornecedores")
                except Exception as e:
                    erro = str(e)

    try:
        fornecedores = basededados.listar_fornecedores(perfil=perfil)
    except Exception as e:
        fornecedores = []
        erro = erro or f"Acesso negado para o perfil atual ({PERFIS_DB[perfil]['label']}): {e}"

    faturas_fornecedor = []
    linhas_fatura_detalhe = []
    detalhe_id = request.GET.get("detalhe")
    if perfil in ("comercial", "admin"):
        try:
            faturas_fornecedor = basededados.listar_faturas_fornecedor(perfil=perfil, limite=30)
            if detalhe_id:
                linhas_fatura_detalhe = basededados.listar_linhas_fatura_fornecedor(int(detalhe_id), perfil=perfil)
        except Exception as e:
            erro = erro or str(e)

    return render(request, "fornecedores.html", _contexto_base(request, {
        "form": form,
        "fornecedores": fornecedores,
        "faturas_fornecedor": faturas_fornecedor,
        "detalhe_id": detalhe_id,
        "linhas_fatura_detalhe": linhas_fatura_detalhe,
        "erro": erro,
    }))


def editar_fornecedor_view(request, fornecedor_id):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "admin"):
        return redirect("fornecedores")

    registo = basededados.obter_fornecedor_por_id(fornecedor_id, perfil=perfil)
    if not registo:
        return redirect("fornecedores")

    erro = None
    if request.method == "POST":
        form = FornecedorEditarForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                basededados.atualizar_fornecedor(
                    fornecedor_id, cd["nome_fornecedor"], cd["nif_fornecedor"], cd["contacto"], perfil=perfil
                )
                return redirect("fornecedores")
            except Exception as e:
                erro = str(e)
    else:
        form = FornecedorEditarForm(initial={
            "nome_fornecedor": registo[1],
            "nif_fornecedor": (registo[2] or "").strip(),
            "contacto": (registo[3] or "").strip(),
        })

    return render(request, "editar_registo.html", _contexto_base(request, {
        "titulo": f"Editar Fornecedor #{fornecedor_id}",
        "nota": "O NIF e o nome da empresa são validados contra duplicados existentes na base de dados.",
        "form": form,
        "voltar_url": "fornecedores",
        "erro": erro,
    }))


def eliminar_fornecedor_view(request, fornecedor_id):
    perfil = _perfil_sessao(request)
    if perfil not in ("comercial", "admin"):
        request.session["erro_fornecedor"] = "Sem permissão para remover fornecedores."
        return redirect("fornecedores")
    if request.method == "POST":
        try:
            basededados.eliminar_fornecedor(fornecedor_id, perfil=perfil)
        except Exception as e:
            msg = str(e)
            if "foreign key" in msg.lower() or "violates" in msg.lower():
                request.session["erro_fornecedor"] = "Não é possível remover este fornecedor porque existem faturas de fornecedor associadas na base de dados."
            else:
                request.session["erro_fornecedor"] = f"Erro ao remover fornecedor: {msg}"
    return redirect("fornecedores")


# --- TUNING (MongoDB) ---
def tuning_view(request):
    perfil = _perfil_sessao(request)
    erro = None
    if request.method == "POST":
        if perfil not in ("mecanico", "admin"):
            erro = "Apenas Mecânicos ou Administradores podem registar fichas técnicas de tuning."
            form = TuningForm()
        else:
            form = TuningForm(request.POST)
            if form.is_valid():
                cd = form.cleaned_data
                try:
                    basededados_mongo.inserir_projeto_tuning(
                        id_veiculo_ref=cd["id_veiculo_ref"],
                        nome_projeto=cd["nome_projeto"],
                        potencia_original=cd["potencia_original"],
                        potencia_alterada=cd["potencia_alterada"],
                        detalhes_modificacao=cd["detalhes_modificacao"],
                    )
                    return redirect("tuning")
                except Exception as e:
                    erro = str(e)
    else:
        form = TuningForm()

    q_projeto = request.GET.get("projeto", "").strip()
    try:
        projetos = basededados_mongo.listar_projetos_tuning()
        if perfil == "cliente":
            id_cli_sessao = request.session.get("utilizador_id_cliente")
            meus_ids = {v[0] for v in basededados.listar_veiculos_cliente(id_cli_sessao, perfil=perfil)} if id_cli_sessao else set()
            projetos = [
                p for p in projetos
                if (p.get("pedido_origem") or {}).get("id_cliente") == id_cli_sessao
                or p.get("id_veiculo_ref") in meus_ids
            ]
        if q_projeto:
            termo = q_projeto.lower()
            projetos = [
                p for p in projetos
                if termo in str(p.get("nome_projeto", "")).lower()
                or termo in str(p.get("detalhes_modificacao", "")).lower()
            ]
    except Exception as e:
        projetos = []
        erro = erro or f"Erro ao ligar ao MongoDB: {e}"

    return render(request, "tuning.html", _contexto_base(request, {
        "form": form,
        "projetos": projetos,
        "q_projeto": q_projeto,
        "erro": erro,
    }))


def tuning_pedido_view(request):
    perfil = _perfil_sessao(request)
    if perfil == "publico":
        return redirect("login")
    erro = None
    id_cli_sessao = request.session.get("utilizador_id_cliente")
    veiculo_param = request.GET.get("veiculo") or request.POST.get("veiculo_fixo")
    meus_veiculos = basededados.listar_veiculos_cliente(id_cli_sessao, perfil=perfil) if (perfil == "cliente" and id_cli_sessao) else []

    if request.method == "POST":
        form = TuningRequestForm(request.POST)
        if perfil == "cliente":
            form.fields["id_cliente"].required = False
            form.fields["id_veiculo"].required = False
        if form.is_valid():
            cd = form.cleaned_data
            id_cli_final = id_cli_sessao if (perfil == "cliente" and id_cli_sessao) else cd["id_cliente"]
            try:
                if veiculo_param and str(veiculo_param).isdigit():
                    id_veic_final = int(veiculo_param)
                elif perfil == "cliente":
                    id_veic_final = _resolver_veiculo_cliente(request, id_cli_final, perfil, km_registo=0) or cd.get("id_veiculo")
                    if not id_veic_final:
                        raise ValueError("Selecione um veículo ou registe um veículo externo.")
                else:
                    cli_row = basededados.obter_cliente_por_id(id_cli_final, perfil=perfil)
                    if not cli_row:
                        raise ValueError(f"O cliente #{id_cli_final} não existe na base de dados.")
                    id_veic_final = cd["id_veiculo"]
                    veic_row = basededados.obter_veiculo_por_id(id_veic_final, perfil=perfil)
                    if not veic_row:
                        raise ValueError(f"O veículo #{id_veic_final} não existe na base de dados.")
                    if veic_row[1] != int(id_cli_final):
                        raise ValueError(f"O veículo #{id_veic_final} não pertence ao cliente #{id_cli_final} ({cli_row[1]}).")

                basededados_mongo.inserir_projeto_tuning(
                    id_veiculo_ref=id_veic_final,
                    nome_projeto=f"{cd['tipo_projeto']} — {cd['objetivo']}",
                    potencia_original=150,
                    potencia_alterada=185,
                    detalhes_modificacao=cd["alteracoes_desejadas"],
                    estado="Pedido em Análise",
                    dados_cliente_pedido={
                        "id_cliente": id_cli_final,
                        "uso_previsto": cd["uso_previsto"],
                        "orcamento_estimado": float(cd["orcamento_estimado"]) if cd.get("orcamento_estimado") else None,
                        "data_preferencia": cd["data_preferencia"].isoformat() if cd.get("data_preferencia") else None,
                    },
                )
                return redirect("tuning")
            except Exception as e:
                erro = str(e)
    else:
        inicial = {}
        if id_cli_sessao:
            inicial["id_cliente"] = id_cli_sessao
        if veiculo_param and str(veiculo_param).isdigit():
            inicial["id_veiculo"] = int(veiculo_param)
        form = TuningRequestForm(initial=inicial)

    if perfil == "cliente" and id_cli_sessao:
        form.fields["id_cliente"].widget.attrs["readonly"] = True
    if veiculo_param and str(veiculo_param).isdigit():
        form.fields["id_veiculo"].widget.attrs["readonly"] = True

    return render(request, "tuning_pedido.html", _contexto_base(request, {
        "form": form,
        "meus_veiculos": meus_veiculos,
        "veiculo_fixo": int(veiculo_param) if (veiculo_param and str(veiculo_param).isdigit()) else None,
        "erro": erro,
    }))


def tuning_detalhe_view(request, projeto_id):
    perfil = _perfil_sessao(request)
    erro = None
    mensagem = None

    projeto = basededados_mongo.obter_projeto_tuning(projeto_id)
    if not projeto:
        return redirect("tuning")
    if perfil == "cliente":
        id_cli_sessao = request.session.get("utilizador_id_cliente")
        meus_ids = {v[0] for v in basededados.listar_veiculos_cliente(id_cli_sessao, perfil=perfil)} if id_cli_sessao else set()
        if (projeto.get("pedido_origem") or {}).get("id_cliente") != id_cli_sessao and projeto.get("id_veiculo_ref") not in meus_ids:
            return redirect("tuning")

    if request.method == "POST":
        if perfil not in ("mecanico", "admin"):
            erro = "Apenas Mecânicos ou Administradores podem atualizar a evolução do projeto."
        else:
            acao = request.POST.get("acao")
            try:
                if acao == "adicionar_leitura":
                    fase = request.POST.get("fase", "").strip()
                    pot = int(request.POST.get("potencia_cv", 0))
                    binario = request.POST.get("binario_nm", "").strip()
                    pressao = request.POST.get("pressao_turbo_bar", "").strip()
                    basededados_mongo.adicionar_leitura_dinamometro(
                        projeto_id,
                        fase,
                        pot,
                        binario_nm=int(binario) if binario else None,
                        pressao_turbo_bar=float(pressao) if pressao else None,
                    )
                    basededados_mongo.atualizar_estado_projeto_tuning(
                        projeto_id,
                        projeto.get("estado") or "Em Preparação",
                        potencia_alterada=pot,
                    )
                    mensagem = f"Leitura '{fase}' ({pot} CV) registada no MongoDB."
                elif acao == "atualizar_estado":
                    novo_estado = request.POST.get("novo_estado", "Em Preparação")
                    basededados_mongo.atualizar_estado_projeto_tuning(projeto_id, novo_estado)
                    mensagem = f"Estado do projeto atualizado para '{novo_estado}'."
                elif acao == "criar_ordem_servico":
                    if projeto.get("id_servico_pg") or projeto.get("estado") == "Concluído":
                        raise ValueError("Este projeto já tem ordem de serviço aberta ou já foi concluído.")
                    pedido = projeto.get("pedido_origem") or {}
                    id_cli = pedido.get("id_cliente") or request.POST.get("id_cliente")
                    id_veic = projeto.get("id_veiculo_ref")
                    if not id_cli:
                        raise ValueError("Indique o ID do cliente para abrir a ordem de serviço na oficina.")
                    basededados.inserir_servico(
                        int(id_cli),
                        int(id_veic),
                        0,
                        "Projeto Tuning",
                        f"[Tuning #{projeto_id}] {projeto.get('nome_projeto')}",
                        "Em Curso",
                        perfil=perfil,
                    )
                    id_serv_criado = basededados.obter_ultimo_id_servico_veiculo(int(id_veic), perfil=perfil)
                    basededados_mongo.atualizar_estado_projeto_tuning(projeto_id, "Em Curso", id_servico_pg=id_serv_criado)
                    mensagem = f"Ordem de serviço #{id_serv_criado} aberta na Oficina (PostgreSQL). O estado do tuning passa agora a acompanhar a oficina."
            except Exception as e:
                erro = str(e)
            projeto = basededados_mongo.obter_projeto_tuning(projeto_id)

    return render(request, "tuning_detalhe.html", _contexto_base(request, {
        "projeto": projeto,
        "erro": erro,
        "mensagem": mensagem,
    }))


# --- DESEMPENHO (ÍNDICES E VISTAS MATERIALIZADAS) ---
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
    return render(request, "desempenho.html", _contexto_base(request, {
        "resultados": resultados,
        "mensagem": mensagem,
    }))


# --- IMPORTAÇÃO E EXPORTAÇÃO JSON (PostgreSQL <-> MongoDB) ---
def gestao_json_view(request):
    perfil = _perfil_sessao(request)
    mensagem = None
    erro = None
    if request.method == "POST" and request.FILES.get("ficheiro_json"):
        if perfil not in ("admin", "comercial"):
            erro = "Apenas o Administrador ou Gestor Comercial podem importar peças de fornecedores via JSON."
        else:
            try:
                dados = json.load(request.FILES["ficheiro_json"])
                total = basededados.importar_pecas_json(dados, perfil=perfil)
                mensagem = f"Sucesso: {total} peças importadas para o PostgreSQL."
            except Exception as e:
                erro = f"Erro na importação JSON: {str(e)}"

    id_cliente_filtro = request.session.get("utilizador_id_cliente") if perfil == "cliente" else None
    try:
        faturas = basededados.listar_faturas(perfil=perfil, id_cliente=id_cliente_filtro)[:20]
    except Exception:
        faturas = []

    try:
        faturas_mongo = basededados_mongo.listar_faturas_exportadas(limite=10)
    except Exception:
        faturas_mongo = []

    return render(request, "gestao_json.html", _contexto_base(request, {
        "mensagem": mensagem,
        "erro": erro,
        "faturas": faturas,
        "faturas_mongo": faturas_mongo,
    }))


def exportar_fatura_view(request, num_fatura):
    perfil = _perfil_sessao(request)
    doc = basededados.obter_fatura_json_pg(num_fatura, perfil=perfil)
    if not doc:
        return HttpResponse("Fatura não encontrada.", status=404)

    try:
        basededados_mongo.guardar_fatura_exportada(num_fatura, doc)
    except Exception:
        pass

    conteudo = json.dumps(doc, indent=4, ensure_ascii=False, default=str)
    response = HttpResponse(conteudo, content_type="application/json; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="fatura_{num_fatura}.json"'
    return response
