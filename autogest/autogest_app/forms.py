import re
from datetime import date
from decimal import Decimal

from django import forms


def validar_nif_portugues(nif):
    if not nif.isdigit() or len(nif) != 9:
        raise forms.ValidationError("O NIF tem de conter exatamente 9 dígitos numéricos.")

    soma = sum(int(digito) * peso for digito, peso in zip(nif[:8], range(9, 1, -1)))
    resto = soma % 11
    digito_controle = 0 if resto < 2 else 11 - resto
    if int(nif[-1]) != digito_controle:
        raise forms.ValidationError("O NIF introduzido não é válido.")


class ClienteForm(forms.Form):
    nome = forms.CharField(
        label='Nome',
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Nome completo'}),
    )
    nif = forms.CharField(
        label='NIF',
        max_length=9,
        widget=forms.TextInput(attrs={'placeholder': '9 dígitos'}),
    )
    telemovel = forms.CharField(
        label='Telemóvel',
        max_length=9,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: 912345678'}),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'placeholder': 'Ex.: nome@email.com'}),
    )

    def clean_nif(self):
        nif = self.cleaned_data.get('nif')
        validar_nif_portugues(nif)
        return nif

    def clean_telemovel(self):
        tel = self.cleaned_data.get('telemovel')
        if not tel.isdigit() or len(tel) != 9 or not tel.startswith('9'):
            raise forms.ValidationError("O número de telemóvel português tem de ter 9 dígitos e começar obrigatoriamente por 9.")
        return tel

class VeiculoForm(forms.Form):
    matricula = forms.CharField(label='Matrícula', max_length=15, min_length=6, widget=forms.TextInput(attrs={'placeholder': 'Ex.: AA-00-AA', 'autocomplete': 'off'}))
    vin = forms.CharField(label='VIN', max_length=17, min_length=17, widget=forms.TextInput(attrs={'placeholder': '17 caracteres', 'autocomplete': 'off'}))
    marca = forms.CharField(label='Marca', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: BMW'}))
    modelo = forms.CharField(label='Modelo', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Série 3'}))
    ano = forms.IntegerField(label='Ano de fabrico', min_value=1886, max_value=date.today().year + 1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 2022', 'min': '1886', 'max': str(date.today().year + 1)}))
    combustivel = forms.CharField(label='Combustível', max_length=30, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Gasolina'}))
    preco_venda = forms.DecimalField(label='Preço de venda (€)', required=False, decimal_places=2, max_digits=10, min_value=Decimal('0'), widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 24500.00', 'min': '0', 'step': '0.01'}))
    estado = forms.CharField(label='Estado', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Disponível'}))
    id_cliente = forms.IntegerField(label='ID do proprietário (opcional)', required=False, min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Deixa vazio se for do stand', 'min': '1'}))

    def clean_matricula(self):
        matricula = self.cleaned_data['matricula'].strip().upper()
        if not re.fullmatch(r'[A-Z0-9]{2}(?:-?[A-Z0-9]{2}){2}', matricula):
            raise forms.ValidationError("Introduza uma matrícula portuguesa com 6 letras/dígitos, por exemplo AA-00-AA.")
        return matricula

    def clean_vin(self):
        vin = self.cleaned_data['vin'].strip().upper()
        if not re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}', vin):
            raise forms.ValidationError("O VIN tem de conter 17 caracteres e não pode incluir I, O ou Q.")
        return vin

class ComponenteForm(forms.Form):
    cod_peca = forms.CharField(label='Código da peça', max_length=20, widget=forms.TextInput(attrs={'placeholder': 'Ex.: FILT-001'}))
    nome_peca = forms.CharField(label='Peça / kit', max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Filtro de óleo'}))
    categoria = forms.CharField(label='Categoria', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Motor'}))
    stock_atual = forms.IntegerField(label='Quantidade em stock', min_value=0, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 8', 'min': '0'}))
    preco_unitario = forms.DecimalField(label='Preço unitário (€)', decimal_places=2, max_digits=10, min_value=Decimal('0'), widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 12.50', 'min': '0', 'step': '0.01'}))
    id_taxa_iva = forms.IntegerField(label='Código IVA', min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Código da taxa de IVA', 'min': '1'}))

class ServicoForm(forms.Form):
    id_cliente = forms.IntegerField(label='ID do cliente', min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 1', 'min': '1'}))
    id_veiculo = forms.IntegerField(label='ID do veículo', min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 1', 'min': '1'}))
    km_registo = forms.IntegerField(label='Quilómetros', min_value=0, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 68500', 'min': '0'}))
    tipo_servico = forms.ChoiceField(label='Tipo de serviço', choices=[
        ('Revisão', 'Revisão'),
        ('Reparação', 'Reparação'),
        ('Projeto Tuning', 'Projeto Tuning'),
    ])
    descricao_pedido = forms.CharField(label='Descrição', max_length=255, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Revisão e mudança de óleo'}))
    estado_servico = forms.ChoiceField(label='Estado', choices=[
        ('Agendado', 'Agendado'),
        ('Em Curso', 'Em Curso'),
        ('Concluído', 'Concluído'),
    ], initial='Agendado')

class FornecedorForm(forms.Form):
    nome_fornecedor = forms.CharField(label='Nome do fornecedor', max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Nome da empresa'}))
    nif_fornecedor = forms.CharField(label='NIF', max_length=9, min_length=9, widget=forms.TextInput(attrs={'placeholder': '9 dígitos'}))
    contacto = forms.CharField(label='Contacto', max_length=15, widget=forms.TextInput(attrs={'placeholder': 'Ex.: 912 345 678'}))

    def clean_nif_fornecedor(self):
        nif = self.cleaned_data['nif_fornecedor']
        validar_nif_portugues(nif)
        return nif

    def clean_contacto(self):
        contacto = self.cleaned_data['contacto'].strip()
        digitos = re.sub(r'\D', '', contacto)
        if len(digitos) < 6:
            raise forms.ValidationError("Introduza um contacto com pelo menos 6 dígitos.")
        if not re.fullmatch(r'[+0-9(). -]+', contacto):
            raise forms.ValidationError("O contacto só pode conter números, espaços e os símbolos + ( ) -.")
        return contacto

class TuningForm(forms.Form):
    id_veiculo_ref = forms.IntegerField(label='ID do veículo', min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 1', 'min': '1'}))
    nome_projeto = forms.CharField(label='Nome do projeto', max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Stage 1'}))
    potencia_original = forms.IntegerField(label='Potência original (CV)', min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 150', 'min': '1'}))
    potencia_alterada = forms.IntegerField(label='Potência final (CV)', min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 190', 'min': '1'}))
    detalhes_modificacao = forms.CharField(label='Descrição das alterações', widget=forms.Textarea(attrs={'placeholder': 'Descreve as alterações realizadas'}))


class TuningRequestForm(forms.Form):
    id_cliente = forms.IntegerField(
        label='ID do cliente',
        min_value=1,
        widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 12', 'min': '1'}),
    )
    id_veiculo = forms.IntegerField(
        label='ID do veículo',
        min_value=1,
        widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 3', 'min': '1'}),
    )
    tipo_projeto = forms.ChoiceField(
        label='Tipo de projeto',
        choices=[
            ('Stage 1', 'Stage 1'),
            ('Stage 2', 'Stage 2'),
            ('Full Build', 'Full Build'),
            ('Custom', 'Custom'),
        ],
        initial='Stage 1',
    )
    objetivo = forms.CharField(
        label='Objetivo do cliente',
        max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: Mais potência e melhor resposta do turbo'}),
    )
    uso_previsto = forms.ChoiceField(
        label='Utilização pretendida',
        choices=[
            ('Estrada', 'Estrada'),
            ('Circuito', 'Circuito'),
            ('Todo-o-terreno', 'Todo-o-terreno'),
            ('Estética', 'Estética / exposição'),
        ],
    )
    alteracoes_desejadas = forms.CharField(
        max_length=1500,
        label='Alterações desejadas',
        widget=forms.Textarea(attrs={'placeholder': 'Descreve as modificações desejadas, peças, setup e objetivos do cliente'}),
    )
    orcamento_estimado = forms.DecimalField(
        label='Orçamento estimado (€)',
        required=False,
        min_value=Decimal('0'),
        decimal_places=2,
        max_digits=10,
        widget=forms.NumberInput(attrs={'placeholder': 'Opcional', 'min': '0', 'step': '0.01'}),
    )
    data_preferencia = forms.DateField(
        label='Data preferencial para contacto',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )