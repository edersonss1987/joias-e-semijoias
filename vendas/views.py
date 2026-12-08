from django.http import JsonResponse
from django.db.models import Q, Sum, Count
from django.db import transaction
from django.utils import timezone
from vendas.models import Vendas, ItemVendas
from produtos.models import Produtos
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from clientes.models import Clientes
from django.template.loader import render_to_string
from datetime import datetime, timedelta
from django.utils.dateparse import parse_date
from django.core.paginator import Paginator
from django.db.models.functions import TruncMonth
import json
from django.contrib.auth.decorators import login_required


# =========================================================
# 1. LISTAGEM / DASHBOARD DE VENDAS
# =========================================================
@login_required
def vendas_list(request):
    hoje = timezone.localdate()

    vendas_hoje = Vendas.objects.filter(
        status='concluida',
        data_venda__date=hoje
    ).count()

    vendas_mes = Vendas.objects.filter(
        status='concluida',
        data_venda__year=hoje.year,
        data_venda__month=hoje.month
    )
    quantidade_vendas_mes = vendas_mes.count()

    faturamento_mes = vendas_mes.aggregate(total=Sum('valor_total'))['total'] or 0
    descontos_mes = vendas_mes.aggregate(total=Sum('desconto'))['total'] or 0

    estoque_total = Produtos.objects.filter(
        ativo=True,
        excluido=False
    ).aggregate(total=Sum('estoque'))['total'] or 0

    ultimas_vendas = Vendas.objects.filter(
        status='concluida'
    ).select_related('cliente').order_by('-data_venda')[:5]

    seis_meses_atras = hoje - timedelta(days=180)
    vendas_por_mes = Vendas.objects.filter(
        status='concluida',
        data_venda__date__gte=seis_meses_atras
    ).annotate(
        mes=TruncMonth('data_venda')
    ).values('mes').annotate(
        total=Sum('valor_total')
    ).order_by('mes')

    labels_grafico = []
    dados_grafico = []
    meses_pt = {1:'Jan', 2:'Fev', 3:'Mar', 4:'Abr', 5:'Mai', 6:'Jun', 
                7:'Jul', 8:'Ago', 9:'Set', 10:'Out', 11:'Nov', 12:'Dez'}
    
    for v in vendas_por_mes:
        if v['mes']:
            labels_grafico.append(f"{meses_pt[v['mes'].month]}/{v['mes'].year}")
            dados_grafico.append(float(v['total']))

    contexto = {
        'vendas_hoje': vendas_hoje,
        'quantidade_vendas_mes': quantidade_vendas_mes,
        'faturamento_mes': faturamento_mes,
        'descontos_mes': descontos_mes,
        'estoque_total': estoque_total,
        'mes_atual': hoje.strftime('%m/%Y'),
        'ultimas_vendas': ultimas_vendas,
        'chart_labels': json.dumps(labels_grafico),
        'chart_data': json.dumps(dados_grafico),
    }
    return render(request, 'vendas/vendas_list.html', contexto)


# =========================================================
# 2. CADASTRO DE VENDA E CARRINHO
# =========================================================
@login_required
def vendas_cadastro(request):
    tipos_peca = Produtos._meta.get_field('tipo_peca').choices

    if request.GET.get('pesquisar_cliente') == '1':
        request.session['busca_cliente'] = request.GET.get('busca_cliente', '').strip()
        request.session['pesquisar_cliente'] = True

    if request.GET.get('pesquisar_produto') == '1':
        request.session['busca_produto'] = request.GET.get('busca_produto', '').strip()
        request.session['tipo_selecionado'] = request.GET.get('tipo', '').strip()
        request.session['pesquisar_produto'] = True

    if 'cliente_id' in request.GET:
        request.session['cliente_venda_id'] = request.GET.get('cliente_id')

    cliente_selecionado = None
    cliente_id = request.session.get('cliente_venda_id')
    if cliente_id:
        cliente_selecionado = Clientes.objects.filter(id=cliente_id, ativo=True).first()
        if not cliente_selecionado:
            request.session.pop('cliente_venda_id', None)

    busca_cliente = request.session.get('busca_cliente', '')
    clientes = Clientes.objects.none()
    if request.session.get('pesquisar_cliente') and busca_cliente:
        clientes = Clientes.objects.filter(ativo=True).filter(
            Q(nome__icontains=busca_cliente) |
            Q(celular__icontains=busca_cliente) |
            Q(email__icontains=busca_cliente)
        ).order_by('nome')[:20]

    busca_produto = request.session.get('busca_produto', '')
    tipo = request.session.get('tipo_selecionado', '')
    produtos = Produtos.objects.none()
    if request.session.get('pesquisar_produto'):
        produtos = Produtos.objects.filter(ativo=True)
        if busca_produto:
            produtos = produtos.filter(
                Q(codigo_peca__icontains=busca_produto) |
                Q(nome__icontains=busca_produto)
            )
        if tipo:
            produtos = produtos.filter(tipo_peca=tipo)
        produtos = produtos.order_by('nome')[:100]

    carrinho = request.session.get('carrinho', {})
    subtotal = Decimal('0.00')
    for item in carrinho.values():
        preco = Decimal(item['preco'])
        quantidade = int(item['quantidade'])
        item['subtotal'] = preco * quantidade
        subtotal += item['subtotal']

    desconto = Decimal(request.session.get('desconto_venda', '0.00'))
    total_com_desconto = max(subtotal - desconto, Decimal('0.00'))

    contexto = {
        'tipos_peca': tipos_peca,
        'clientes': clientes,
        'produtos': produtos,
        'busca_cliente': busca_cliente,
        'busca_produto': busca_produto,
        'tipo_selecionado': tipo,
        'cliente_selecionado': cliente_selecionado,
        'carrinho': carrinho,
        'subtotal': subtotal,
        'desconto': desconto,
        'total_com_desconto': total_com_desconto,
    }
    return render(request, 'vendas/vendas_cadastro.html', contexto)


@login_required
def adicionar_ao_carrinho(request):
    if request.method == 'POST':
        produto_id = request.POST.get('produto_id')
        quantidade = request.POST.get('quantidade', '1')

        try:
            quantidade = int(quantidade)
            if quantidade <= 0: raise ValueError
        except (ValueError, TypeError):
            messages.error(request, 'Informe uma quantidade válida.')
            return redirect('vendas_cadastro')

        produto = get_object_or_404(Produtos, id=produto_id, ativo=True)
        carrinho = request.session.get('carrinho', {})
        chave = str(produto.id)
        quantidade_atual = carrinho.get(chave, {}).get('quantidade', 0)
        nova_quantidade = quantidade_atual + quantidade

        if nova_quantidade > produto.estoque:
            messages.error(request, f'Estoque insuficiente. Disponível: {produto.estoque}.')
            return redirect('vendas_cadastro')

        # --- AQUI ESTÁ A MÁGICA DA FOTO ---
        foto_url = ''
        if produto.foto:
            foto_url = produto.foto.url # Pega a URL da imagem

        carrinho[chave] = {
            'produto_id': produto.id,
            'codigo': produto.codigo_peca,
            'nome': produto.nome,
            'quantidade': nova_quantidade,
            'preco': str(produto.preco),
            'foto': foto_url, # <-- Adiciona a URL da foto na sessão
        }
        request.session['carrinho'] = carrinho
        request.session.modified = True
        messages.success(request, f'{produto.nome} adicionado.')

    return redirect('vendas_cadastro')


@login_required
def alterar_item_carrinho(request, chave):
    if request.method == 'POST':
        carrinho = request.session.get('carrinho', {})
        if chave not in carrinho: return redirect('vendas_cadastro')
            
        try:
            nova_qtd = int(request.POST.get('quantidade', 1))
        except (ValueError, TypeError):
            nova_qtd = 1

        produto = get_object_or_404(Produtos, id=carrinho[chave]['produto_id'])

        if nova_qtd <= 0:
            carrinho.pop(chave, None)
        elif nova_qtd > produto.estoque:
            messages.error(request, f'Estoque insuficiente. Disponível: {produto.estoque}.')
            return redirect('vendas_cadastro')
        else:
            carrinho[chave]['quantidade'] = nova_qtd

        request.session['carrinho'] = carrinho
        request.session.modified = True
    return redirect('vendas_cadastro')



@login_required
def remover_item_carrinho(request, chave):
    carrinho = request.session.get('carrinho', {})
    if chave in carrinho:
        carrinho.pop(chave)
        request.session['carrinho'] = carrinho
        request.session.modified = True
        messages.success(request, 'Item removido.')
    return redirect('vendas_cadastro')

@login_required
def limpar_carrinho(request):
    request.session.pop('carrinho', None)
    request.session.pop('cliente_venda_id', None)
    request.session.pop('desconto_venda', None)
    request.session.modified = True
    messages.success(request, 'Carrinho limpo.')
    return redirect('vendas_cadastro')

@login_required
def selecionar_cliente(request):
    if request.method == 'POST':
        cliente_id = request.POST.get('cliente_id')
        if not cliente_id:
            request.session.pop('cliente_venda_id', None)
        else:
            cliente = Clientes.objects.filter(id=cliente_id, ativo=True).first()
            if cliente:
                request.session['cliente_venda_id'] = cliente.id
        request.session.modified = True
    return redirect('vendas_cadastro')


@login_required
def buscar_clientes_ajax(request):
    termo = request.GET.get('q', '').strip()
    if len(termo) < 2:
        return JsonResponse({'html': ''})
    clientes = Clientes.objects.filter(ativo=True).filter(
        Q(nome__icontains=termo) | Q(celular__icontains=termo) | Q(email__icontains=termo)
    ).order_by('nome')[:15]
    html = render_to_string('vendas/partials/_clientes_lista.html', {'clientes': clientes, 'busca_cliente': termo}, request=request)
    return JsonResponse({'html': html})



@login_required
def aplicar_desconto(request):
    if request.method == 'POST':
        try:
            desconto_str = request.POST.get('desconto', '0').replace(',', '.')
            desconto = Decimal(desconto_str)
        except (ValueError, TypeError):
            messages.error(request, 'Valor inválido.')
            return redirect('vendas_cadastro')

        if desconto < 0:
            messages.error(request, 'Desconto não pode ser negativo.')
            return redirect('vendas_cadastro')

        carrinho = request.session.get('carrinho', {})
        subtotal = sum(Decimal(item['preco']) * int(item['quantidade']) for item in carrinho.values())

        if desconto > subtotal:
            messages.error(request, 'Desconto maior que o subtotal.')
            return redirect('vendas_cadastro')

        request.session['desconto_venda'] = str(desconto)
        request.session.modified = True
        messages.success(request, f'Desconto de R$ {desconto:.2f} aplicado.')
    return redirect('vendas_cadastro')


# =========================================================
# 3. FINALIZAR VENDA (C/ CUSTO CONGELADO)
# =========================================================

@login_required
def finalizar_venda(request):
    if request.method != 'POST': return redirect('vendas_cadastro')
    
    venda = Vendas.objects.create(
    cliente=cliente,
    vendedor=request.user, # <-- Salva o vendedor logado
    forma_pagamento=forma_pagamento,)

    carrinho = request.session.get('carrinho', {})
    cliente_id = request.session.get('cliente_venda_id')
    forma_pagamento = request.POST.get('forma_pagamento', '').strip()

    if not carrinho:
        messages.error(request, 'Carrinho vazio.')
        return redirect('vendas_cadastro')
    if not cliente_id:
        messages.error(request, 'Selecione um cliente.')
        return redirect('vendas_cadastro')
    if forma_pagamento not in [f[0] for f in Vendas.FORMA_PAGAMENTO]:
        messages.error(request, 'Forma de pagamento inválida.')
        return redirect('vendas_cadastro')

    cliente = Clientes.objects.filter(id=cliente_id, ativo=True).first()
    if not cliente:
        messages.error(request, 'Cliente não encontrado.')
        return redirect('vendas_cadastro')

    try:
        with transaction.atomic():
            desconto = Decimal(request.session.get('desconto_venda', '0.00'))
            

            valor_total = Decimal('0.00')

            for item in carrinho.values():
                produto = Produtos.objects.select_for_update().get(id=item['produto_id'])
                qtd = int(item['quantidade'])
                preco = Decimal(item['preco'])

                if produto.estoque < qtd:
                    raise ValueError(f'Estoque insuficiente para "{produto.nome}".')

                # --- CONGELAMENTO DO CUSTO AQUI ---
                ItemVendas.objects.create(
                    venda=venda,
                    produto=produto,
                    quantidade=qtd,
                    preco_unitario=preco,
                    custo_unitario=produto.preco_compra, # Salva o custo atual
                )

                produto.estoque -= qtd
                produto.save(update_fields=['estoque'])
                valor_total += preco * qtd

            venda.valor_total = max(valor_total - desconto, Decimal('0.00'))
            venda.save(update_fields=['valor_total'])

        # Limpa a sessão
        request.session.pop('carrinho', None)
        request.session.pop('cliente_venda_id', None)
        request.session.pop('desconto_venda', None)
        request.session.pop('busca_cliente', None)
        request.session.pop('busca_produto', None)
        request.session.pop('tipo_selecionado', None)
        request.session.pop('pesquisar_cliente', None)
        request.session.pop('pesquisar_produto', None)
        request.session.modified = True

        messages.success(request, f'Venda #{venda.id} concluída! Total: R$ {venda.valor_total:.2f}')
        return redirect('vendas_recibo', id=venda.id)

    except ValueError as e:
        messages.error(request, str(e))
        return redirect('vendas_cadastro')
    except Exception as e:
        messages.error(request, f'Erro ao finalizar: {e}')
        return redirect('vendas_cadastro')


# =========================================================
# 4. AUDITORIA DE VENDAS
# =========================================================
@login_required
def vendas_realizadas(request):
    data_inicio_str = request.GET.get('data_inicio', '')
    data_fim_str = request.GET.get('data_fim', '')
    status_filtro = request.GET.get('status', 'todas')
    busca = request.GET.get('busca', '').strip()

    vendas = Vendas.objects.all().select_related('cliente').prefetch_related('itens__produto').order_by('-data_venda')

    if data_inicio_str:
        data_inicio = parse_date(data_inicio_str)
        if data_inicio:
            vendas = vendas.filter(data_venda__date__gte=data_inicio)
            
    if data_fim_str:
        data_fim = parse_date(data_fim_str)
        if data_fim:
            vendas = vendas.filter(data_venda__date__lte=data_fim)

    if status_filtro in ['concluida', 'cancelada', 'aberta']:
        vendas = vendas.filter(status=status_filtro)

    if busca:
        if busca.isdigit():
            vendas = vendas.filter(Q(id=busca) | Q(cliente__nome__icontains=busca))
        else:
            vendas = vendas.filter(cliente__nome__icontains=busca)

    paginator = Paginator(vendas, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    contexto = {
        'vendas': page_obj,
        'data_inicio': data_inicio_str,
        'data_fim': data_fim_str,
        'status_filtro': status_filtro,
        'busca': busca,
    }

    return render(request, 'vendas/vendas_realizadas.html', contexto)


# =========================================================
# 5. CANCELAR E RECIBO
# =========================================================
@login_required
def cancelar_venda(request, id):
    venda = get_object_or_404(Vendas, id=id)

    if venda.status == 'cancelada':
        messages.warning(request, 'Venda já cancelada.')
        return redirect('vendas_realizadas')

    try:
        with transaction.atomic():
            if venda.status == 'concluida':
                for item in venda.itens.select_related('produto'):
                    produto = Produtos.objects.select_for_update().get(id=item.produto.id)
                    produto.estoque += item.quantidade
                    produto.save(update_fields=['estoque'])

            venda.status = 'cancelada'
            venda.save(update_fields=['status'])
        messages.success(request, f'Venda #{venda.id} cancelada e estoque devolvido.')
    except Exception as e:
        messages.error(request, f'Erro ao cancelar: {e}')

    return redirect('vendas_realizadas')



@login_required
def vendas_recibo(request, id):
    venda = get_object_or_404(Vendas, id=id)
    itens = venda.itens.select_related('produto').all()
    return render(request, 'vendas/vendas_recibo.html', {'venda': venda, 'itens': itens})


# =========================================================
# 6. HISTÓRICO (B.I.)
# =========================================================
@login_required
def vendas_historico(request):
    ano_atual = timezone.now().year
    ano_selecionado = int(request.GET.get('ano', ano_atual))

    vendas_concluidas = Vendas.objects.filter(
        status='concluida',
        data_venda__year=ano_selecionado
    )

    vendas_por_mes = vendas_concluidas.annotate(
        mes=TruncMonth('data_venda')
    ).values('mes').annotate(
        total=Sum('valor_total')
    ).order_by('mes')

    meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
    faturamento_mensal = [0.00] * 12
    
    for v in vendas_por_mes:
        if v['mes']:
            faturamento_mensal[v['mes'].month - 1] = float(v['total'])

    top_produtos = ItemVendas.objects.filter(
        venda__in=vendas_concluidas
    ).values(
        'produto__nome', 
        'produto__codigo_peca'
    ).annotate(
        qtd_vendida=Sum('quantidade'),
        total_vendido=Sum('preco_unitario') * Sum('quantidade')
    ).order_by('-qtd_vendida')[:5]

    top_clientes = vendas_concluidas.values(
        'cliente__nome',
        'cliente__celular'
    ).annotate(
        qtd_compras=Count('id'),
        total_gasto=Sum('valor_total')
    ).order_by('-total_gasto')[:5]

    cancelamentos = Vendas.objects.filter(
        status='cancelada',
        data_venda__year=ano_selecionado
    ).values(
        'cliente__nome',
        'cliente__celular'
    ).annotate(
        qtd_cancelamentos=Count('id')
    ).order_by('-qtd_cancelamentos')[:5]

    data_limite = timezone.now() - timedelta(days=90)
    clientes_ativos = Clientes.objects.filter(ativo=True)
    clientes_inativos = clientes_ativos.exclude(
        id__in=Vendas.objects.filter(
            status='concluida',
            data_venda__gte=data_limite
        ).values_list('cliente_id', flat=True)
    )[:10]

    contexto = {
        'ano_selecionado': ano_selecionado,
        'anos_disponiveis': range(ano_atual - 3, ano_atual + 1),
        'chart_labels': json.dumps(meses_nomes),
        'chart_data': json.dumps(faturamento_mensal),
        'top_produtos': top_produtos,
        'top_clientes': top_clientes,
        'cancelamentos': cancelamentos,
        'clientes_inativos': clientes_inativos,
    }

    return render(request, 'vendas/vendas_historico.html', contexto)