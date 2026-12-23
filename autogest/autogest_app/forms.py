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


class ClienteEditarForm(ClienteForm):
    def clean_nif(self):
        nif = (self.cleaned_data.get('nif') or '').strip()
        if not nif.isdigit() or len(nif) != 9:
            raise forms.ValidationError("O NIF tem de conter exatamente 9 dígitos numéricos.")
        return nif

def validar_matricula_portuguesa(matricula):
    m = (matricula or '').strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{2}-[A-Z0-9]{2}-[A-Z0-9]{2}', m):
        raise forms.ValidationError("A matrícula portuguesa tem de seguir o formato AA-00-AA (com os dois hífenes '-').")
    return m


def validar_vin_automovel(vin):
    v = (vin or '').strip().upper()
    if not re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}', v):
        raise forms.ValidationError("O VIN tem de conter exatamente 17 caracteres alfanuméricos e não pode incluir I, O ou Q.")
    return v


class VeiculoForm(forms.Form):
    matricula = forms.CharField(label='Matrícula', max_length=8, min_length=8, widget=forms.TextInput(attrs={'placeholder': 'Ex.: AA-00-AA', 'minlength': '8', 'maxlength': '8', 'autocomplete': 'off'}))
    vin = forms.CharField(label='VIN', max_length=17, min_length=17, widget=forms.TextInput(attrs={'placeholder': '17 caracteres (sem I, O, Q)', 'minlength': '17', 'maxlength': '17', 'autocomplete': 'off'}))
    marca = forms.CharField(label='Marca', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: BMW'}))
    modelo = forms.CharField(label='Modelo', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Série 3'}))
    ano = forms.IntegerField(label='Ano de fabrico', min_value=1886, max_value=date.today().year + 1, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 2022', 'min': '1886', 'max': str(date.today().year + 1)}))
    combustivel = forms.CharField(label='Combustível', max_length=30, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Gasolina'}))
    preco_venda = forms.DecimalField(label='Preço de venda (€)', required=False, decimal_places=2, max_digits=10, min_value=Decimal('0'), widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 24500.00', 'min': '0', 'step': '0.01'}))
    estado = forms.ChoiceField(
        label='Estado',
        choices=[
            ('Disponível no Stand', 'Disponível no Stand'),
            ('Cliente Exterior', 'Cliente Exterior'),
        ],
        initial='Disponível no Stand',
    )
    id_cliente = forms.IntegerField(label='ID do proprietário', required=False, min_value=1, widget=forms.NumberInput(attrs={'placeholder': 'Se Cliente Exterior', 'min': '1'}))

    def clean_matricula(self):
        return validar_matricula_portuguesa(self.cleaned_data['matricula'])

    def clean_vin(self):
        return validar_vin_automovel(self.cleaned_data['vin'])

    def clean(self):
        cleaned = super().clean()
        estado = cleaned.get('estado')
        preco = cleaned.get('preco_venda')
        id_cli = cleaned.get('id_cliente')
        if estado == 'Disponível no Stand':
            if preco is None or preco <= 0:
                self.add_error('preco_venda', "Indique um preço de venda válido (> 0) para viaturas disponíveis no stand.")
            cleaned['id_cliente'] = None
        elif estado == 'Cliente Exterior':
            cleaned['preco_venda'] = None
            if not id_cli:
                self.add_error('id_cliente', "Indique o ID do cliente proprietário para viaturas externas.")
        return cleaned


class VeiculoEditarForm(VeiculoForm):
    quilometragem_atual = forms.IntegerField(
        label='Quilometragem atual (km)',
        min_value=0,
        widget=forms.NumberInput(attrs={'min': '0'}),
    )
    estado = forms.ChoiceField(
        label='Estado',
        choices=[
            ('Disponível no Stand', 'Disponível no Stand'),
            ('Cliente Exterior', 'Cliente Exterior'),
            ('Externo', 'Externo'),
            ('Em Oficina', 'Em Oficina'),
            ('Vendido', 'Vendido'),
        ],
    )

    def clean(self):
        cleaned = forms.Form.clean(self)
        estado = cleaned.get('estado')
        preco = cleaned.get('preco_venda')
        id_cli = cleaned.get('id_cliente')
        if estado == 'Disponível no Stand':
            if preco is None or preco <= 0:
                self.add_error('preco_venda', "Indique um preço de venda válido (> 0) para viaturas disponíveis no stand.")
            cleaned['id_cliente'] = None
        elif estado in ('Cliente Exterior', 'Externo', 'Vendido', 'Em Oficina'):
            if estado in ('Cliente Exterior', 'Externo'):
                cleaned['preco_venda'] = None
            if not id_cli:
                self.add_error('id_cliente', f"Indique o ID do cliente proprietário para viaturas no estado '{estado}'.")
        return cleaned

class ComponenteForm(forms.Form):
    cod_peca = forms.CharField(label='Código da peça', max_length=20, widget=forms.TextInput(attrs={'placeholder': 'Ex.: PC-02001'}))
    nome_peca = forms.CharField(label='Peça / kit', max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Ex.: Filtro de óleo'}))
    categoria = forms.ChoiceField(
        label='Categoria',
        choices=[
            ('Filtros e Óleos', 'Filtros e Óleos'),
            ('Travagem', 'Travagem'),
            ('Suspensão', 'Suspensão'),
            ('Motor & Escape', 'Motor & Escape'),
            ('Eletrónica/ECU', 'Eletrónica/ECU'),
            ('Pneus & Jantes', 'Pneus & Jantes'),
            ('Outros', 'Outros'),
        ],
    )
    stock_atual = forms.IntegerField(label='Quantidade em stock', min_value=0, widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 8', 'min': '0'}))
    preco_unitario = forms.DecimalField(label='Preço unitário (€)', decimal_places=2, max_digits=10, min_value=Decimal('0'), widget=forms.NumberInput(attrs={'placeholder': 'Ex.: 12.50', 'min': '0', 'step': '0.01'}))
    id_taxa_iva = forms.TypedChoiceField(
        label='Taxa de IVA',
        coerce=int,
        choices=[
            (3, '23% — Taxa Normal'),
            (2, '13% — Taxa Intermédia'),
            (1, '6% — Taxa Reduzida'),
        ],
        initial=3,
    )


class ComponenteEditarForm(ComponenteForm):
    stock_seguranca = forms.IntegerField(
        label='Stock de segurança',
        min_value=0,
        initial=5,
        widget=forms.NumberInput(attrs={'min': '0'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cod_peca'].widget.attrs['readonly'] = True
        self.fields['cod_peca'].widget.attrs['style'] = 'opacity: 0.7; cursor: not-allowed;'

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
    contacto = forms.CharField(label='Contacto', max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Ex.: 912 345 678'}))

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


class FornecedorEditarForm(FornecedorForm):
    def clean_nif_fornecedor(self):
        nif = (self.cleaned_data.get('nif_fornecedor') or '').strip()
        if not nif.isdigit() or len(nif) != 9:
            raise forms.ValidationError("O NIF tem de conter exatamente 9 dígitos numéricos.")
        return nif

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
        label='Tipo de projeto (nível de preparação)',
        choices=[
            ('Stage 1', 'Stage 1 (Reprogramação ECU / software sem alterações mecânicas)'),
            ('Stage 2', 'Stage 2 (Reprogramação + admissão e escape desportivo)'),
            ('Full Build', 'Full Build (Preparação completa: turbo, intercooler, suspensão e travagem)'),
            ('Custom', 'Custom (Projeto personalizado à medida)'),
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


class LoginForm(forms.Form):
    username = forms.CharField(
        label='Utilizador',
        max_length=50,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: cliente1, comercial1, mecanico1, admin1', 'autocomplete': 'username'}),
    )
    password = forms.CharField(
        label='Palavra-passe',
        max_length=100,
        widget=forms.PasswordInput(attrs={'placeholder': '••••••', 'autocomplete': 'current-password'}),
    )


class RegistoClienteForm(ClienteForm):
    username = forms.CharField(
        label='Nome de utilizador',
        max_length=50,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: joao.silva', 'autocomplete': 'username'}),
    )
    password = forms.CharField(
        label='Palavra-passe (mín. 8 caracteres, incl. especiais)',
        max_length=100,
        min_length=8,
        widget=forms.PasswordInput(attrs={'placeholder': 'Mín. 8 caracteres com símbolo (ex.: !@#$%)', 'autocomplete': 'new-password'}),
    )

    def clean_password(self):
        pw = self.cleaned_data.get('password', '')
        if len(pw) < 8:
            raise forms.ValidationError("A palavra-passe tem de ter pelo menos 8 caracteres.")
        if not re.search(r'[^A-Za-z0-9]', pw):
            raise forms.ValidationError("A palavra-passe tem de incluir pelo menos um caractere especial (ex.: ! @ # $ % & *).")
        return pw
