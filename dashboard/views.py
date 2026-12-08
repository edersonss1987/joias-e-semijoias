from django.shortcuts import render
from django.db.models import Sum
from clientes.models import Clientes
from produtos.models import Produtos
from vendas.models import Vendas
from django.contrib.auth.decorators import login_required


@login_required
def dashboard(request):
    # 1. Contagem de Clientes e Produtos
    # O exclude(excluido=True) garante que não contamos itens apagados logicamente
    total_clientes = Clientes.objects.filter(ativo=True).count()
    
    produtos_ativos = Produtos.objects.filter(ativo=True, excluido=False)
    total_produtos = produtos_ativos.count()
    produtos_inativos = Produtos.objects.filter(ativo=False, excluido=False).count()

    # 2. Estoque Total (Soma de todas as unidades de produtos ativos)
    total_estoque = produtos_ativos.aggregate(
        total=Sum('estoque')
    )['total'] or 0

    # 3. Últimos Produtos Cadastrados
    # O '-' antes do 'id' significa "ordem decrescente" (do mais novo pro mais velho)
    ultimos_produtos = Produtos.objects.filter(excluido=False).order_by('-id')[:5]

    contexto = {
        'total_clientes': total_clientes,
        'total_produtos': total_produtos,
        'produtos_inativos': produtos_inativos,
        'total_estoque': total_estoque,
        'ultimos_produtos': ultimos_produtos,
    }

    return render(request, 'dashboard/dashboard.html', contexto)