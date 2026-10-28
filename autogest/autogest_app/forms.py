from django import forms

class ClienteForm(forms.Form):
    nome = forms.CharField(label='Nome Completo', max_length=100)
    nif = forms.CharField(label='NIF', max_length=9, min_length=9)
    telemovel = forms.CharField(label='Telemóvel', max_length=15)
    email = forms.EmailField(label='Email', required=False)

class VeiculoForm(forms.Form):
    id_cliente = forms.IntegerField(label='ID do Proprietário (Opcional)', required=False)
    matricula = forms.CharField(label='Matrícula', max_length=10)
    vin = forms.CharField(label='Número de Chassis (VIN)', max_length=17, min_length=17)
    marca = forms.CharField(label='Marca', max_length=50)
    modelo = forms.CharField(label='Modelo', max_length=50)
    ano_fabrico = forms.IntegerField(label='Ano de Fabrico')
    combustivel = forms.ChoiceField(
        label='Combustível',
        choices=[
            ('Gasolina', 'Gasolina'),
            ('Diesel', 'Diesel'),
            ('Híbrido', 'Híbrido'),
            ('Elétrico', 'Elétrico')
        ]
    )
    preco_venda = forms.DecimalField(label='Preço de Venda (€)', max_digits=10, decimal_places=2, required=False)
    estado = forms.ChoiceField(
        label='Estado do Veículo',
        choices=[
            ('Disponível no Stand', 'Disponível no Stand'),
            ('Cliente Exterior', 'Cliente Exterior'),
            ('Em Oficina', 'Em Oficina')
        ]
    )