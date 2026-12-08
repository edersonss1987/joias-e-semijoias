from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Perfil



class UsuarioForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    is_administrador = forms.BooleanField(
        required=False, 
        label="É Administrador?",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    class Meta:
        model = User
        fields = ('email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove o campo username, pois usaremos o email
        self.fields.pop('username', None)
        
        # Adiciona as classes do Bootstrap nos campos de senha
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email'] # Define o username como email
        user.email = self.cleaned_data['email']
        
        if commit:
            user.save()
        return user
    

class EditarUsuarioForm(forms.ModelForm):
    perfil_id = forms.ModelChoiceField(
        queryset=Perfil.objects.all().order_by('nome_perfil'),
        label="Perfil de Acesso",
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True
    )
    
    class Meta:
        model = User
        fields = ['email', 'is_active']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control', 'readonly': True}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Se o usuário já tem um perfil, pré-seleciona ele
        if self.instance and self.instance.pk and hasattr(self.instance, 'perfil'):
            self.fields['perfil_id'].initial = self.instance.perfil.id