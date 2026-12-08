from django.shortcuts import render,redirect, get_object_or_404
from django.views.decorators.http import require_POST
from . models import Produtos
from django.db.models import Q
from .forms import ProdutosForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required

# Create your views here.

@login_required
def produtos_list(request):

    # Captura os parâmetros enviados pela URL
    busca = request.GET.get('busca', '').strip()
    status = request.GET.get('status', 'todos')

    # Consulta inicial: todos os produtos
    produtos = Produtos.objects.filter(excluido=False)
    
    status = request.GET.get('status', 'ativos')    

    # Aplica o filtro de status
    if status == 'ativos':
        produtos = produtos.filter(ativo=True)

    elif status == 'inativos':
        produtos = produtos.filter(ativo=False)

    # Aplica a pesquisa, caso o usuário tenha digitado algo
    if busca:
        produtos = produtos.filter(
            Q(nome__icontains=busca) |
            Q(codigo_peca__icontains=busca) |
            Q(descricao__icontains=busca)
        )

    # Organiza os produtos pelo ID
    produtos = produtos.order_by('-id')

    contexto = {
        'produtos': produtos,
        'busca': busca,
        'status_filtro': status,
    }

    return render(request, 'produtos/produtos_list.html', contexto)


@login_required
def produtos_cadastro(request):

    if request.method == 'POST':
        # O request.FILES é OBRIGATÓRIO para salvar a imagem
        form = ProdutosForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            messages.success(request, 'Produto cadastrado com sucesso!')
            return redirect('produtos_list')

    else:
        form = ProdutosForm()

    contexto = {
        'form': form
    }

    return render(
        request,
        'produtos/produtos_cadastro.html',
        contexto
    )



@login_required
def produtos_editar(request, id):
    produto = get_object_or_404(Produtos, id=id)

    if request.method == 'POST':
        # O request.FILES é OBRIGATÓRIO para salvar a foto
        form = ProdutosForm(request.POST, request.FILES, instance=produto)

        if form.is_valid():
            # Salva o formulário diretamente (texto + imagem)
            form.save() 
            
            messages.success(request, f'Produto "{produto.nome}" atualizado com sucesso!')
            return redirect('produtos_list')
    else:
        form = ProdutosForm(instance=produto)

    contexto = {
        'form': form,
        'produto': produto
    }

    return render(request, 'produtos/produtos_editar.html', contexto)


@login_required
@require_POST
def produtos_excluir(request, id):

    produto = get_object_or_404(
        Produtos,
        id=id,
        excluido=False
    )

    produto.excluido = True
    produto.save(update_fields=['excluido'])

    return redirect('produtos_list')


@login_required
@require_POST
def produtos_excluir_foto(request, id):
    produto = get_object_or_404(Produtos, id=id)
    
    if produto.foto:
        produto.foto.delete(save=False)
        produto.foto = None
        produto.save()
        messages.success(request, 'Foto do produto removida com sucesso!')
    else:
        messages.warning(request, 'Este produto não possui foto.')
        
    return redirect('produtos_editar', id=produto.id)