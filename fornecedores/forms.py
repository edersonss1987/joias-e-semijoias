from django import forms
from .models import Material, EntradaMaterial, Fornecedor

class MaterialForm(forms.ModelForm):
    # Campo virtual para permitir a exclusão da foto se necessário
    foto_clear = forms.BooleanField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Material
        fields = ['nome', 'tipo', 'unidade_medida', 'estoque_minimo', 'foto']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'unidade_medida': forms.TextInput(attrs={'class': 'form-control'}),
            'estoque_minimo': forms.NumberInput(attrs={'class': 'form-control'}),
            'foto': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

class EntradaMaterialForm(forms.ModelForm):
    class Meta:
        model = EntradaMaterial
        fields = ['material', 'fornecedor', 'data_compra', 'quantidade', 'custo_unitario']
        widgets = {
            'material': forms.Select(attrs={'class': 'form-select'}),
            'fornecedor': forms.Select(attrs={'class': 'form-select'}),
            'data_compra': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'quantidade': forms.NumberInput(attrs={'class': 'form-control'}),
            'custo_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

class FornecedorForm(forms.ModelForm):
    class Meta:
        model = Fornecedor
        fields = ['nome', 'cnpj', 'telefone', 'email', 'observacao']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Razão Social ou Nome'}),
            'cnpj': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00.000.000/0000-00'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(11) 99999-9999'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'exemplo@fornecedor.com'}),
            'observacao': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Anotações sobre entregas, prazos, etc...'}),
        }