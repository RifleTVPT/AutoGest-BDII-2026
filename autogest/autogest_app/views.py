from django.shortcuts import render, redirect
from . import basededados
from .forms import ClienteForm, VeiculoForm

def index(request):
    return render(request, 'index.html', context={})

def clientes(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            basededados.inserir_cliente(
                form.cleaned_data['nome'],
                form.cleaned_data['nif'],
                form.cleaned_data['telemovel'],
                form.cleaned_data['email']
            )
            return redirect('clientes') #atualiza a pagina com o novo cliente inserido na tabela
    else:
        form = ClienteForm()

    context = {
        'form': form,
        'clientes': basededados.listar_clientes(),
    }
    return render(request, 'clientes.html', context=context)

def veiculos(request):
    if request.method == 'POST':
        form = VeiculoForm(request.POST)
        if form.is_valid():
            basededados.inserir_veiculo(
                form.cleaned_data['id_cliente'],
                form.cleaned_data['matricula'],
                form.cleaned_data['vin'],
                form.cleaned_data['marca'],
                form.cleaned_data['modelo'],
                form.cleaned_data['ano_fabrico'],
                form.cleaned_data['combustivel'],
                form.cleaned_data['preco_venda'],
                form.cleaned_data['estado']
            )
            return redirect('veiculos')
    else:
        form = VeiculoForm()

    context = {
        'form': form,
        'veiculos': basededados.listar_veiculos(),
    }
    return render(request, 'veiculos.html', context=context)