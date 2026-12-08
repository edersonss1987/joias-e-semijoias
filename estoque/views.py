from django.shortcuts import render, redirect,get_object_or_404
from django.contrib import messages
from .forms import EntradaEstoqueForm
from .models import EntradaEstoque
from django.contrib import messages
from django.contrib.auth.decorators import login_required


@login_required
def registrar_entrada(request):
    if request.method == 'POST':
        form = EntradaEstoqueForm(request.POST)
        if form.is_valid():
            entrada = form.save()
            messages.success(request, f'Entrada de {entrada.quantidade} un. de {entrada.produto.nome} registrada com sucesso!')
            return redirect('registrar_entrada')
    else:
        form = EntradaEstoqueForm()

    # Lista das últimas 15 entradas
    ultimas_entradas = EntradaEstoque.objects.all()[:15]

    contexto = {
        'form': form,
        'ultimas_entradas': ultimas_entradas,
    }

    return render(request, 'estoque/registrar_entrada.html', contexto)



@login_required
def excluir_entrada(request, id):
    entrada = get_object_or_404(EntradaEstoque, id=id)
    
    if request.method == 'POST':
        try:
            # O método delete() que criamos no model vai desfazer o estoque
            entrada.delete()
            messages.success(request, 'Entrada excluída e estoque corrigido com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir entrada: {e}')
            
        return redirect('registrar_entrada') # ou para a tela de histórico
    
    return redirect('registrar_entrada')