from django import forms
from .models import Clientes

class ClientesForm(forms.ModelForm):
    
    # CAMPO VIRTUAL PARA APAGAR A FOTO
    foto_clear = forms.BooleanField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Clientes
        fields = [
            'nome',
            'data_nascimento',
            'email',
            'celular',
            'telefone',
            'cep',
            'endereco',
            'complemento',
            'ativo',
            'foto',
        ]

        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome completo'}),
            'data_nascimento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'exemplo@email.com'}),
            'celular': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(11) 99999-9999'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(11) 3333-3333'}),
            'cep': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00000-000', 'maxlength': '9', 'id': 'id_cep'}),
            'endereco': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Rua, Avenida, 165'}),
            'complemento': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Casa, apartamento, bloco...'}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
            'foto': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.is_bound:
            self.fields['ativo'].initial = True

        # Formata a data
        self.fields['data_nascimento'].input_formats = ['%Y-%m-%d', '%d/%m/%Y']