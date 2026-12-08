from django import template
import re

register = template.Library()

@register.filter
def limpar_telefone(valor):
    if not valor:
        return ''
    # Remove tudo que não for número
    numeros = re.sub(r'\D', '', str(valor))
    # Adiciona o 55 se não tiver
    if not numeros.startswith('55'):
        numeros = f'55{numeros}'
    return numeros