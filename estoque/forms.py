from django import forms
from .models import EntradaEstoque

class EntradaEstoqueForm(forms.ModelForm):
    class Meta:
        model = EntradaEstoque
        fields = ['produto', 'quantidade', 'custo_unitario', 'observacao']
        
        widgets = {
            'produto': forms.Select(attrs={'class': 'form-select'}),
            'quantidade': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'placeholder': 'Ex: 10'}),
            'custo_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
            'observacao': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nota fiscal, fornecedor, etc...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Mostrar apenas produtos ativos e que não foram excluídos
        self.fields['produto'].queryset = self.fields['produto'].queryset.filter(ativo=True, excluido=False)