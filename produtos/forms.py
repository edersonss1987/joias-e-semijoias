from django import forms
from .models import Produtos
from fornecedores.models import Fornecedor

class ProdutosForm(forms.ModelForm):
    
    # 1. DECLARA O CAMPO VIRTUAL AQUI (Fora do Meta)
    foto_clear = forms.BooleanField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Produtos
        fields = [
            'nome',
            'codigo_peca',
            'tipo_peca',
            'descricao',
            'estoque',
            'preco_compra',
            'percentual_de_acrescimo',
            'taxa_maquininha',
            'fornecedor',
            'ativo',
            'foto',
            # 'foto_clear' foi removido daqui, pois já foi declarado acima
            'codigo_barras',
        ]

        widgets = {
            'nome': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nome do produto'
            }),
            'codigo_peca': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: PUL001'
            }),
            'tipo_peca': forms.Select(attrs={
                'class': 'form-select'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descrição do produto'
            }),
            'estoque': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'Quantidade'
            }),
            'preco_compra': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': '0.00'
            }),
            'percentual_de_acrescimo': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'Ex: 100'
            }),
            'taxa_maquininha': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'Ex: 3.50'
            }),
            
            'fornecedor': forms.Select(attrs={'class': 'form-select'}),
            
            'ativo': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'role': 'switch'
            }),
            'foto': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
            'codigo_barras': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Leia o código de barras'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.is_bound:
            self.fields['ativo'].initial = True

        # SE FOR EDIÇÃO (o objeto já existe), bloqueia a edição do estoque e custo
        if self.instance and self.instance.pk:
            self.fields['estoque'].widget.attrs['readonly'] = True
            self.fields['preco_compra'].widget.attrs['readonly'] = True
            self.fields['estoque'].help_text = "O estoque só pode ser alterado pela tela de Entrada de Estoque."
            self.fields['preco_compra'].help_text = "O custo é atualizado automaticamente pelas entradas de estoque."
            self.fields['fornecedor'].queryset = Fornecedor.objects.filter(excluido=False).order_by('nome')
            self.fields['fornecedor'].empty_label = "Selecione um fornecedor..."