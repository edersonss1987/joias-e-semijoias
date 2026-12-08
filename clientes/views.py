from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Q
from .models import Clientes
from .forms import ClientesForm
from django.contrib.auth.decorators import login_required


@login_required
def clientes_list(request):
    clientes = Clientes.objects.filter(excluido=False)
    busca = request.GET.get('busca', '').strip()
    status = request.GET.get('status', 'ativos')

    if status == 'ativos':
        clientes = clientes.filter(ativo=True)
    elif status == 'inativos':
        clientes = clientes.filter(ativo=False)

    if busca:
        clientes = clientes.filter(
            Q(nome__icontains=busca) |
            Q(celular__icontains=busca) |
            Q(email__icontains=busca)
        )

    clientes = clientes.order_by('-id')

    context = {
        'clientes': clientes,
        'busca': busca,
        'status_filtro': status,
    }
    return render(request, 'clientes/clientes_list.html', context)

@login_required
def clientes_cadastro(request):
    if request.method == 'POST':
        form = ClientesForm(request.POST, request.FILES) 
        if form.is_valid():
            form.save()
            messages.success(request, 'Cliente cadastrado com sucesso!')
            return redirect('clientes_list')
    else:
        form = ClientesForm()
        
    return render(request, 'clientes/clientes_cadastro.html', {'form': form})


@login_required
def clientes_editar(request, id):
    cliente = get_object_or_404(Clientes, id=id)

    if request.method == 'POST':
        form = ClientesForm(request.POST, request.FILES, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, f'Cliente "{cliente.nome}" atualizado com sucesso!')
            return redirect('clientes_list')
    else:
        form = ClientesForm(instance=cliente)

    return render(request, 'clientes/clientes_editar.html', {'form': form, 'cliente': cliente})


@login_required
@require_POST
def clientes_excluir(request, id):
    """Exclui o cliente (Soft Delete - apenas marca como excluído)"""
    cliente = get_object_or_404(Clientes, id=id, excluido=False)
    cliente.excluido = True
    cliente.save(update_fields=['excluido'])
    messages.success(request, 'Cliente excluído do sistema.')
    return redirect('clientes_list')

@login_required
@require_POST
def clientes_excluir_foto(request, id):
    """Exclui a foto do cliente e recarrega a tela de edição"""
    cliente = get_object_or_404(Clientes, id=id)
    
    if cliente.foto:
        cliente.foto.delete(save=False) # Apaga o arquivo físico
        cliente.foto = None
        cliente.save()
        messages.success(request, 'Foto removida com sucesso!')
    else:
        messages.warning(request, 'Este cliente não possui foto.')
        
    return redirect('clientes_editar', id=cliente.id)