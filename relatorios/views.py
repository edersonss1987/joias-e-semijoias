from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.db.models import Sum, Count, Q, F, ExpressionWrapper, DecimalField
from decimal import Decimal
import csv
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.urls import reverse

from vendas.models import Vendas, ItemVendas
from produtos.models import Produtos
from django.contrib.auth.decorators import login_required
from fornecedores.models import EntradaMaterial
from login_acesso.decorators import requer_permissao


# =========================================================
# 1. RELATÓRIO DE LUCRO BRUTO
# =========================================================
@login_required
@requer_permissao('relatorios_lucro', 'V')
def relatorios_lucro(request):
    hoje = timezone.localdate()
    data_inicio_str = request.GET.get('data_inicio', hoje.replace(day=1).strftime('%Y-%m-%d'))
    data_fim_str = request.GET.get('data_fim', hoje.strftime('%Y-%m-%d'))

    data_inicio = parse_date(data_inicio_str)
    data_fim = parse_date(data_fim_str)

    vendas = Vendas.objects.filter(status='concluida')
    if data_inicio:
        vendas = vendas.filter(data_venda__date__gte=data_inicio)
    if data_fim:
        vendas = vendas.filter(data_venda__date__lte=data_fim)

    faturamento = vendas.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
    descontos = vendas.aggregate(total=Sum('desconto'))['total'] or Decimal('0.00')

    itens_vendidos = ItemVendas.objects.filter(venda__in=vendas).select_related('produto')
    
    custo_total = Decimal('0.00')
    for item in itens_vendidos:
        # ALTERADO: Usa o custo congelado da venda
        custo_total += (item.custo_unitario * item.quantidade)

    lucro_bruto = faturamento - custo_total
    margem = (lucro_bruto / faturamento * 100) if faturamento > 0 else Decimal('0.00')

    contexto = {
        'data_inicio': data_inicio_str,
        'data_fim': data_fim_str,
        'faturamento': faturamento,
        'descontos': descontos,
        'custo_total': custo_total,
        'lucro_bruto': lucro_bruto,
        'margem': margem,
        'qtd_vendas': vendas.count(),
        'url_exportar': reverse('relatorios_exportar_lucro'),
    }
    return render(request, 'relatorios/relatorios_lucro.html', contexto)



@login_required
def relatorios_exportar_lucro(request):
    formato = request.GET.get('formato', 'csv')
    data_inicio_str = request.GET.get('data_inicio')
    data_fim_str = request.GET.get('data_fim')

    data_inicio = parse_date(data_inicio_str) if data_inicio_str else None
    data_fim = parse_date(data_fim_str) if data_fim_str else None

    vendas = Vendas.objects.filter(status='concluida')
    if data_inicio:
        vendas = vendas.filter(data_venda__date__gte=data_inicio)
    if data_fim:
        vendas = vendas.filter(data_venda__date__lte=data_fim)

    faturamento = vendas.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
    descontos = vendas.aggregate(total=Sum('desconto'))['total'] or Decimal('0.00')
    
    itens_vendidos = ItemVendas.objects.filter(venda__in=vendas).select_related('produto')
    custo_total = sum((item.custo_unitario * item.quantidade) for item in itens_vendidos)
    
    lucro_bruto = faturamento - custo_total
    margem = (lucro_bruto / faturamento * 100) if faturamento > 0 else Decimal('0.00')

    cabecalho = [
        'Data Início', 'Data Fim', 'Qtd Vendas', 
        'Faturamento Bruto (R$)', 'Descontos (R$)', 'Faturamento Líquido (R$)', 
        'Custo CMV (R$)', 'Lucro Bruto (R$)', 'Margem (%)'
    ]
    
    linha_dados = [
        data_inicio_str, data_fim_str, vendas.count(),
        float(faturamento + descontos), float(descontos), float(faturamento),
        float(custo_total), float(lucro_bruto), float(margem)
    ]

    if formato == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="relatorio_lucro.csv"'
        writer = csv.writer(response, delimiter=';')
        writer.writerow(cabecalho)
        writer.writerow(linha_dados)
        return response

    elif formato == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = "Lucro Bruto"

        for col_num, column_title in enumerate(cabecalho, 1):
            celula = ws.cell(row=1, column=col_num, value=column_title)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill(start_color="0D6EFD", end_color="0D6EFD", fill_type="solid")
            celula.alignment = Alignment(horizontal="center", vertical="center")

        for col_num, cell_value in enumerate(linha_dados, 1):
            celula = ws.cell(row=2, column=col_num, value=cell_value)
            if 4 <= col_num <= 8:
                celula.number_format = 'R$ #,##0.00'
            elif col_num == 9:
                celula.number_format = '0.00"%"'
            else:
                celula.alignment = Alignment(horizontal="center")

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 2

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="relatorio_lucro.xlsx"'
        wb.save(response)
        return response

    return HttpResponse('Formato inválido', status=400)


# =========================================================
# 2. RELATÓRIO DE LUCRO LÍQUIDO
# =========================================================

@login_required
def relatorios_lucro_liquido(request):
    hoje = timezone.localdate()
    data_inicio_str = request.GET.get('data_inicio', hoje.replace(day=1).strftime('%Y-%m-%d'))
    data_fim_str = request.GET.get('data_fim', hoje.strftime('%Y-%m-%d'))

    data_inicio = parse_date(data_inicio_str)
    data_fim = parse_date(data_fim_str)

    # 1. Faturamento e Descontos (Vendas)
    vendas = Vendas.objects.filter(status='concluida')
    if data_inicio:
        vendas = vendas.filter(data_venda__date__gte=data_inicio)
    if data_fim:
        vendas = vendas.filter(data_venda__date__lte=data_fim)

    faturamento = vendas.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
    descontos = vendas.aggregate(total=Sum('desconto'))['total'] or Decimal('0.00')

    # 2. Custos (Produtos + Taxa Maquininha)
    itens_vendidos = ItemVendas.objects.filter(venda__in=vendas).select_related('produto')
    
    custo_produtos = Decimal('0.00')
    custo_taxa_maquininha = Decimal('0.00')

    for item in itens_vendidos:
        custo_produtos += (item.custo_unitario * item.quantidade)
        
        valor_pago_pelo_item = item.preco_unitario * item.quantidade
        percentual_taxa = item.produto.taxa_maquininha / Decimal('100')
        custo_taxa_maquininha += (valor_pago_pelo_item * percentual_taxa)

    # 3. Custos (Insumos / Embalagens)
    insumos = EntradaMaterial.objects.all()
    if data_inicio:
        insumos = insumos.filter(data_compra__gte=data_inicio)
    if data_fim:
        insumos = insumos.filter(data_compra__lte=data_fim)

    # A MÁGICA ACONTECE AQUI: Multiplicando colunas no banco de dados
    # Criamos uma "expressão" de quantidade * custo_unitario
    custo_insumos = insumos.aggregate(
        total=Sum(
            ExpressionWrapper(
                F('quantidade') * F('custo_unitario'), 
                output_field=DecimalField()
            )
        )
    )['total'] or Decimal('0.00')

    # 4. Lucro Líquido (Faturamento - Todos os Custos)
    lucro_liquido = faturamento - custo_produtos - custo_taxa_maquininha - custo_insumos
    margem_liquida = (lucro_liquido / faturamento * 100) if faturamento > 0 else Decimal('0.00')

    contexto = {
        'data_inicio': data_inicio_str,
        'data_fim': data_fim_str,
        'faturamento': faturamento,
        'descontos': descontos,
        'custo_produtos': custo_produtos,
        'custo_taxa': custo_taxa_maquininha,
        'custo_insumos': custo_insumos,
        'lucro_liquido': lucro_liquido,
        'margem_liquida': margem_liquida,
        'qtd_vendas': vendas.count(),
        'url_exportar': reverse('relatorios_exportar_lucro_liquido'),
    }

    return render(request, 'relatorios/relatorios_lucro_liquido.html', contexto)


@login_required
def relatorios_exportar_lucro_liquido(request):
    formato = request.GET.get('formato', 'csv')
    data_inicio_str = request.GET.get('data_inicio')
    data_fim_str = request.GET.get('data_fim')

    data_inicio = parse_date(data_inicio_str) if data_inicio_str else None
    data_fim = parse_date(data_fim_str) if data_fim_str else None

    vendas = Vendas.objects.filter(status='concluida')
    if data_inicio:
        vendas = vendas.filter(data_venda__date__gte=data_inicio)
    if data_fim:
        vendas = vendas.filter(data_venda__date__lte=data_fim)

    faturamento = vendas.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
    descontos = vendas.aggregate(total=Sum('desconto'))['total'] or Decimal('0.00')
    
    itens_vendidos = ItemVendas.objects.filter(venda__in=vendas).select_related('produto')
    custo_produtos = Decimal('0.00')
    custo_taxa_maquininha = Decimal('0.00')

    for item in itens_vendidos:
        custo_produtos += (item.custo_unitario * item.quantidade)
        valor_pago_pelo_item = item.preco_unitario * item.quantidade
        percentual_taxa = item.produto.taxa_maquininha / Decimal('100')
        custo_taxa_maquininha += (valor_pago_pelo_item * percentual_taxa)

    lucro_liquido = faturamento - custo_produtos - custo_taxa_maquininha
    margem_liquida = (lucro_liquido / faturamento * 100) if faturamento > 0 else Decimal('0.00')

    cabecalho = [
        'Data Início', 'Data Fim', 'Qtd Vendas', 
        'Faturamento Bruto (R$)', 'Descontos (R$)', 'Faturamento Líquido (R$)', 
        'Custo Peças (R$)', 'Taxa Maquininha (R$)', 'Lucro Líquido (R$)', 'Margem Líquida (%)'
    ]
    
    linha_dados = [
        data_inicio_str, data_fim_str, vendas.count(),
        float(faturamento + descontos), float(descontos), float(faturamento),
        float(custo_produtos), float(custo_taxa_maquininha), float(lucro_liquido), float(margem_liquida)
    ]

    if formato == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="relatorio_lucro_liquido.csv"'
        writer = csv.writer(response, delimiter=';')
        writer.writerow(cabecalho)
        writer.writerow(linha_dados)
        return response

    elif formato == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = "Lucro Líquido"

        for col_num, column_title in enumerate(cabecalho, 1):
            celula = ws.cell(row=1, column=col_num, value=column_title)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill(start_color="198754", end_color="198754", fill_type="solid")
            celula.alignment = Alignment(horizontal="center", vertical="center")

        for col_num, cell_value in enumerate(linha_dados, 1):
            celula = ws.cell(row=2, column=col_num, value=cell_value)
            if 4 <= col_num <= 9:
                celula.number_format = 'R$ #,##0.00'
            elif col_num == 10:
                celula.number_format = '0.00"%"'
            else:
                celula.alignment = Alignment(horizontal="center")

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 2

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="relatorio_lucro_liquido.xlsx"'
        wb.save(response)
        return response

    return HttpResponse('Formato inválido', status=400)


# =========================================================
# 3. RELATÓRIO DE INVESTIMENTO
# =========================================================

@login_required
def relatorios_investimento(request):
    hoje = timezone.localdate()
    data_inicio_str = request.GET.get('data_inicio', hoje.replace(day=1).strftime('%Y-%m-%d'))
    data_fim_str = request.GET.get('data_fim', hoje.strftime('%Y-%m-%d'))
    
    fornecedor_filtro = request.GET.get('fornecedor', '')
    tipo_filtro = request.GET.get('tipo', '')

    data_inicio = parse_date(data_inicio_str)
    data_fim = parse_date(data_fim_str)

    produtos = Produtos.objects.filter(excluido=False)

    if data_inicio:
        produtos = produtos.filter(created_at__date__gte=data_inicio)
    if data_fim:
        produtos = produtos.filter(created_at__date__lte=data_fim)
    if fornecedor_filtro:
        produtos = produtos.filter(fornecedor__icontains=fornecedor_filtro)
    if tipo_filtro:
        produtos = produtos.filter(tipo_peca=tipo_filtro)

    investimento_total = Decimal('0.00')
    valor_potencial_venda = Decimal('0.00')
    total_pecas = 0

    for p in produtos:
        investimento_total += (p.preco_compra * p.estoque)
        valor_potencial_venda += (p.preco * p.estoque)
        total_pecas += p.estoque

    margem_potencial = valor_potencial_venda - investimento_total
    ticket_medio = (investimento_total / total_pecas) if total_pecas > 0 else Decimal('0.00')

    tipos_peca = Produtos._meta.get_field('tipo_peca').choices
    fornecedores = Produtos.objects.filter(excluido=False).values_list('fornecedor', flat=True).distinct().order_by('fornecedor')

    contexto = {
        'data_inicio': data_inicio_str,
        'data_fim': data_fim_str,
        'fornecedor_filtro': fornecedor_filtro,
        'tipo_filtro': tipo_filtro,
        'tipos_peca': tipos_peca,
        'fornecedores': fornecedores,
        'investimento_total': investimento_total,
        'valor_potencial_venda': valor_potencial_venda,
        'margem_potencial': margem_potencial,
        'total_pecas': total_pecas,
        'ticket_medio': ticket_medio,
        'produtos': produtos,
        'url_exportar': reverse('relatorios_exportar_investimento'),
    }
    return render(request, 'relatorios/relatorios_investimento.html', contexto)



@login_required
def relatorios_exportar_investimento(request):
    formato = request.GET.get('formato', 'csv')
    data_inicio_str = request.GET.get('data_inicio')
    data_fim_str = request.GET.get('data_fim')
    fornecedor_filtro = request.GET.get('fornecedor', '')
    tipo_filtro = request.GET.get('tipo', '')

    data_inicio = parse_date(data_inicio_str) if data_inicio_str else None
    data_fim = parse_date(data_fim_str) if data_fim_str else None

    produtos = Produtos.objects.filter(excluido=False)
    if data_inicio:
        produtos = produtos.filter(created_at__date__gte=data_inicio)
    if data_fim:
        produtos = produtos.filter(created_at__date__lte=data_fim)
    if fornecedor_filtro:
        produtos = produtos.filter(fornecedor__icontains=fornecedor_filtro)
    if tipo_filtro:
        produtos = produtos.filter(tipo_peca=tipo_filtro)

    cabecalho = [
        'Código', 'Produto', 'Fornecedor', 'Tipo', 'Qtd Estoque', 
        'Custo Unitário (R$)', 'Custo Total (R$)', 'Preço Venda (R$)', 'Margem Potencial (R$)'
    ]
    
    linhas = []
    investimento_total = Decimal('0.00')
    
    for p in produtos:
        custo_total = p.preco_compra * p.estoque
        margem = (p.preco - p.preco_compra) * p.estoque
        investimento_total += custo_total
        
        linhas.append([
            p.codigo_peca,
            p.nome,
            p.fornecedor,
            p.get_tipo_peca_display(),
            p.estoque,
            float(p.preco_compra),
            float(custo_total),
            float(p.preco),
            float(margem)
        ])

    if formato == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="relatorio_investimento.csv"'
        writer = csv.writer(response, delimiter=';')
        writer.writerow(cabecalho)
        writer.writerows(linhas)
        writer.writerow(['', '', '', '', '', 'TOTAL:', float(investimento_total), '', ''])
        return response

    elif formato == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = "Investimento"

        for col_num, column_title in enumerate(cabecalho, 1):
            celula = ws.cell(row=1, column=col_num, value=column_title)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill(start_color="0D6EFD", end_color="0D6EFD", fill_type="solid")
            celula.alignment = Alignment(horizontal="center", vertical="center")

        for row_num, linha in enumerate(linhas, 2):
            for col_num, cell_value in enumerate(linha, 1):
                celula = ws.cell(row=row_num, column=col_num, value=cell_value)
                if col_num in [6, 7, 8, 9]:
                    celula.number_format = 'R$ #,##0.00'
                elif col_num == 5:
                    celula.alignment = Alignment(horizontal="center")

        row_total = len(linhas) + 2
        ws.cell(row=row_total, column=6, value="TOTAL:").font = Font(bold=True)
        ws.cell(row=row_total, column=7, value=float(investimento_total)).font = Font(bold=True)
        ws.cell(row=row_total, column=7).number_format = 'R$ #,##0.00'

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 2

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="relatorio_investimento.xlsx"'
        wb.save(response)
        return response

    return HttpResponse('Formato inválido', status=400)


# =========================================================
# 4. RELATÓRIO DE PRODUTOS MAIS VENDIDOS
# =========================================================

@login_required
def relatorios_produtos(request):
    hoje = timezone.localdate()
    data_inicio_str = request.GET.get('data_inicio', hoje.replace(day=1).strftime('%Y-%m-%d'))
    data_fim_str = request.GET.get('data_fim', hoje.strftime('%Y-%m-%d'))
    tipo_filtro = request.GET.get('tipo', '')

    data_inicio = parse_date(data_inicio_str)
    data_fim = parse_date(data_fim_str)

    itens = ItemVendas.objects.filter(venda__status='concluida')
    if data_inicio:
        itens = itens.filter(venda__data_venda__date__gte=data_inicio)
    if data_fim:
        itens = itens.filter(venda__data_venda__date__lte=data_fim)
    if tipo_filtro:
        itens = itens.filter(produto__tipo_peca=tipo_filtro)

    produtos_vendidos = itens.values(
        'produto__id', 
        'produto__nome', 
        'produto__codigo_peca', 
        'produto__tipo_peca',
        'produto__preco_compra'
    ).annotate(
        qtd_vendida=Sum('quantidade'),
        faturamento=Sum('preco_unitario'),
    ).order_by('-qtd_vendida')

    lista_produtos = []
    total_faturado = Decimal('0.00')
    total_lucro = Decimal('0.00')

    for p in produtos_vendidos:
        itens_produto = itens.filter(produto__id=p['produto__id'])
        
        faturamento_produto = sum((i.preco_unitario * i.quantidade) for i in itens_produto)
        # ALTERADO: Usa o custo congelado da venda
        custo_produto = sum((i.custo_unitario * i.quantidade) for i in itens_produto)
        lucro_produto = faturamento_produto - custo_produto

        p['faturamento_real'] = faturamento_produto
        p['lucro_real'] = lucro_produto
        p['tipo_display'] = dict(Produtos._meta.get_field('tipo_peca').choices).get(p['produto__tipo_peca'])

        lista_produtos.append(p)
        total_faturado += faturamento_produto
        total_lucro += lucro_produto

    tipos_peca = Produtos._meta.get_field('tipo_peca').choices

    contexto = {
        'data_inicio': data_inicio_str,
        'data_fim': data_fim_str,
        'tipo_filtro': tipo_filtro,
        'tipos_peca': tipos_peca,
        'produtos': lista_produtos,
        'total_faturado': total_faturado,
        'total_lucro': total_lucro,
        'url_exportar': reverse('relatorios_exportar_produtos'),
    }

    return render(request, 'relatorios/relatorios_produtos.html', contexto)


@login_required
def relatorios_exportar_produtos(request):
    formato = request.GET.get('formato', 'csv')
    data_inicio_str = request.GET.get('data_inicio')
    data_fim_str = request.GET.get('data_fim')
    tipo_filtro = request.GET.get('tipo', '')

    data_inicio = parse_date(data_inicio_str) if data_inicio_str else None
    data_fim = parse_date(data_fim_str) if data_fim_str else None

    itens = ItemVendas.objects.filter(venda__status='concluida')
    if data_inicio:
        itens = itens.filter(venda__data_venda__date__gte=data_inicio)
    if data_fim:
        itens = itens.filter(venda__data_venda__date__lte=data_fim)
    if tipo_filtro:
        itens = itens.filter(produto__tipo_peca=tipo_filtro)

    produtos_vendidos = itens.values(
        'produto__codigo_peca', 
        'produto__nome', 
        'produto__tipo_peca'
    ).annotate(
        qtd_vendida=Sum('quantidade'),
    ).order_by('-qtd_vendida')

    cabecalho = ['Código', 'Produto', 'Tipo', 'Qtd Vendida', 'Faturamento (R$)', 'Lucro Gerado (R$)']
    linhas = []

    for p in produtos_vendidos:
        itens_produto = itens.filter(produto__codigo_peca=p['produto__codigo_peca'])
        faturamento = sum((i.preco_unitario * i.quantidade) for i in itens_produto)
        # ALTERADO: Usa o custo congelado da venda
        custo = sum((i.custo_unitario * i.quantidade) for i in itens_produto)
        lucro = faturamento - custo
        
        tipo_display = dict(Produtos._meta.get_field('tipo_peca').choices).get(p['produto__tipo_peca'])

        linhas.append([
            p['produto__codigo_peca'],
            p['produto__nome'],
            tipo_display,
            p['qtd_vendida'],
            float(faturamento),
            float(lucro)
        ])

    if formato == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="relatorio_produtos.csv"'
        writer = csv.writer(response, delimiter=';')
        writer.writerow(cabecalho)
        writer.writerows(linhas)
        return response

    elif formato == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = "Produtos Vendidos"

        for col_num, column_title in enumerate(cabecalho, 1):
            celula = ws.cell(row=1, column=col_num, value=column_title)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill(start_color="0D6EFD", end_color="0D6EFD", fill_type="solid")
            celula.alignment = Alignment(horizontal="center", vertical="center")

        for row_num, linha in enumerate(linhas, 2):
            for col_num, cell_value in enumerate(linha, 1):
                celula = ws.cell(row=row_num, column=col_num, value=cell_value)
                if col_num in [5, 6]:
                    celula.number_format = 'R$ #,##0.00'
                elif col_num == 4:
                    celula.alignment = Alignment(horizontal="center")

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 2

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="relatorio_produtos.xlsx"'
        wb.save(response)
        return response

    return HttpResponse('Formato inválido', status=400)


# =========================================================
# 5. RELATÓRIO DE FORMAS DE PAGAMENTO
# =========================================================

@login_required
def relatorios_formas_pagamento(request):
    hoje = timezone.localdate()
    data_inicio_str = request.GET.get('data_inicio', hoje.replace(day=1).strftime('%Y-%m-%d'))
    data_fim_str = request.GET.get('data_fim', hoje.strftime('%Y-%m-%d'))

    data_inicio = parse_date(data_inicio_str)
    data_fim = parse_date(data_fim_str)

    vendas = Vendas.objects.filter(status='concluida')
    if data_inicio:
        vendas = vendas.filter(data_venda__date__gte=data_inicio)
    if data_fim:
        vendas = vendas.filter(data_venda__date__lte=data_fim)

    faturamento_total = vendas.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')

    resumo_pagamentos = vendas.values('forma_pagamento').annotate(
        qtd_vendas=Count('id'),
        total=Sum('valor_total')
    ).order_by('-total')

    lista_pagamentos = []
    for item in resumo_pagamentos:
        forma_display = dict(Vendas.FORMA_PAGAMENTO).get(item['forma_pagamento'], 'Não Informado')
        porcentagem = (item['total'] / faturamento_total * 100) if faturamento_total > 0 else Decimal('0.00')
        ticket_medio = (item['total'] / item['qtd_vendas']) if item['qtd_vendas'] > 0 else Decimal('0.00')

        lista_pagamentos.append({
            'forma': forma_display,
            'qtd_vendas': item['qtd_vendas'],
            'total': item['total'],
            'porcentagem': porcentagem,
            'ticket_medio': ticket_medio
        })

    contexto = {
        'data_inicio': data_inicio_str,
        'data_fim': data_fim_str,
        'faturamento_total': faturamento_total,
        'pagamentos': lista_pagamentos,
        'url_exportar': reverse('relatorios_exportar_formas_pagamento'),
    }

    return render(request, 'relatorios/relatorios_formas_pagamento.html', contexto)

@login_required
def relatorios_exportar_formas_pagamento(request):
    formato = request.GET.get('formato', 'csv')
    data_inicio_str = request.GET.get('data_inicio')
    data_fim_str = request.GET.get('data_fim')

    data_inicio = parse_date(data_inicio_str) if data_inicio_str else None
    data_fim = parse_date(data_fim_str) if data_fim_str else None

    vendas = Vendas.objects.filter(status='concluida')
    if data_inicio:
        vendas = vendas.filter(data_venda__date__gte=data_inicio)
    if data_fim:
        vendas = vendas.filter(data_venda__date__lte=data_fim)

    faturamento_total = vendas.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')

    resumo = vendas.values('forma_pagamento').annotate(
        qtd_vendas=Count('id'),
        total=Sum('valor_total')
    ).order_by('-total')

    cabecalho = ['Forma de Pagamento', 'Qtd Vendas', 'Total Recebido (R$)', 'Ticket Médio (R$)', 'Porcentagem (%)']
    linhas = []

    for item in resumo:
        forma_display = dict(Vendas.FORMA_PAGAMENTO).get(item['forma_pagamento'], 'Não Informado')
        porcentagem = (item['total'] / faturamento_total * 100) if faturamento_total > 0 else Decimal('0.00')
        ticket_medio = (item['total'] / item['qtd_vendas']) if item['qtd_vendas'] > 0 else Decimal('0.00')

        linhas.append([
            forma_display,
            item['qtd_vendas'],
            float(item['total']),
            float(ticket_medio),
            float(porcentagem)
        ])

    if formato == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="relatorio_pagamentos.csv"'
        writer = csv.writer(response, delimiter=';')
        writer.writerow(cabecalho)
        writer.writerows(linhas)
        return response

    elif formato == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = "Formas de Pagamento"

        for col_num, column_title in enumerate(cabecalho, 1):
            celula = ws.cell(row=1, column=col_num, value=column_title)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill(start_color="0D6EFD", end_color="0D6EFD", fill_type="solid")
            celula.alignment = Alignment(horizontal="center", vertical="center")

        for row_num, linha in enumerate(linhas, 2):
            for col_num, cell_value in enumerate(linha, 1):
                celula = ws.cell(row=row_num, column=col_num, value=cell_value)
                if col_num in [3, 4]:
                    celula.number_format = 'R$ #,##0.00'
                elif col_num == 5:
                    celula.number_format = '0.00"%"'
                elif col_num == 2:
                    celula.alignment = Alignment(horizontal="center")

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 2

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="relatorio_pagamentos.xlsx"'
        wb.save(response)
        return response

    return HttpResponse('Formato inválido', status=400)


# =========================================================
# 6. RELATÓRIO DE POSIÇÃO DE ESTOQUE
# =========================================================

@login_required
def relatorios_estoque(request):
    busca = request.GET.get('busca', '').strip()
    tipo_filtro = request.GET.get('tipo', '')
    fornecedor_filtro = request.GET.get('fornecedor', '')

    produtos = Produtos.objects.filter(ativo=True, excluido=False)

    if busca:
        produtos = produtos.filter(
            Q(nome__icontains=busca) | 
            Q(codigo_peca__icontains=busca)
        )
    if tipo_filtro:
        produtos = produtos.filter(tipo_peca=tipo_filtro)
    if fornecedor_filtro:
        produtos = produtos.filter(fornecedor__icontains=fornecedor_filtro)

    produtos = produtos.order_by('nome')

    custo_total_estoque = Decimal('0.00')
    valor_venda_total = Decimal('0.00')
    total_pecas = 0

    for p in produtos:
        custo_total_estoque += (p.preco_compra * p.estoque)
        valor_venda_total += (p.preco * p.estoque)
        total_pecas += p.estoque

    lucro_potencial = valor_venda_total - custo_total_estoque

    tipos_peca = Produtos._meta.get_field('tipo_peca').choices
    fornecedores = Produtos.objects.filter(excluido=False).values_list('fornecedor', flat=True).distinct().order_by('fornecedor')

    contexto = {
        'busca': busca,
        'tipo_filtro': tipo_filtro,
        'fornecedor_filtro': fornecedor_filtro,
        'tipos_peca': tipos_peca,
        'fornecedores': fornecedores,
        'produtos': produtos,
        'custo_total': custo_total_estoque,
        'valor_venda': valor_venda_total,
        'lucro_potencial': lucro_potencial,
        'total_pecas': total_pecas,
        'url_exportar': reverse('relatorios_exportar_estoque'),
    }

    return render(request, 'relatorios/relatorios_estoque.html', contexto)


@login_required
def relatorios_exportar_estoque(request):
    formato = request.GET.get('formato', 'csv')
    busca = request.GET.get('busca', '').strip()
    tipo_filtro = request.GET.get('tipo', '')
    fornecedor_filtro = request.GET.get('fornecedor', '')

    produtos = Produtos.objects.filter(ativo=True, excluido=False)
    if busca:
        produtos = produtos.filter(Q(nome__icontains=busca) | Q(codigo_peca__icontains=busca))
    if tipo_filtro:
        produtos = produtos.filter(tipo_peca=tipo_filtro)
    if fornecedor_filtro:
        produtos = produtos.filter(fornecedor__icontains=fornecedor_filtro)

    produtos = produtos.order_by('nome')

    cabecalho = [
        'Código', 'Produto', 'Tipo', 'Fornecedor', 'Qtd Estoque', 
        'Custo Unit. (R$)', 'Custo Total (R$)', 'Preço Venda (R$)', 'Potencial Venda (R$)', 'Lucro Esperado (R$)'
    ]
    linhas = []
    custo_total_geral = Decimal('0.00')
    venda_total_geral = Decimal('0.00')

    for p in produtos:
        custo_total = p.preco_compra * p.estoque
        venda_total = p.preco * p.estoque
        lucro = venda_total - custo_total
        
        custo_total_geral += custo_total
        venda_total_geral += venda_total

        tipo_display = dict(Produtos._meta.get_field('tipo_peca').choices).get(p.tipo_peca, '')

        linhas.append([
            p.codigo_peca,
            p.nome,
            tipo_display,
            p.fornecedor,
            p.estoque,
            float(p.preco_compra),
            float(custo_total),
            float(p.preco),
            float(venda_total),
            float(lucro)
        ])

    if formato == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="relatorio_estoque.csv"'
        writer = csv.writer(response, delimiter=';')
        writer.writerow(cabecalho)
        writer.writerows(linhas)
        writer.writerow(['', '', '', '', '', 'TOTAIS:', float(custo_total_geral), '', float(venda_total_geral), float(venda_total_geral - custo_total_geral)])
        return response

    elif formato == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = "Posição de Estoque"

        for col_num, column_title in enumerate(cabecalho, 1):
            celula = ws.cell(row=1, column=col_num, value=column_title)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill(start_color="0D6EFD", end_color="0D6EFD", fill_type="solid")
            celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for row_num, linha in enumerate(linhas, 2):
            for col_num, cell_value in enumerate(linha, 1):
                celula = ws.cell(row=row_num, column=col_num, value=cell_value)
                if col_num in [6, 7, 8, 9, 10]:
                    celula.number_format = 'R$ #,##0.00'
                elif col_num == 5:
                    celula.alignment = Alignment(horizontal="center")

        row_total = len(linhas) + 2
        ws.cell(row=row_total, column=6, value="TOTAIS:").font = Font(bold=True)
        ws.cell(row=row_total, column=7, value=float(custo_total_geral)).font = Font(bold=True)
        ws.cell(row=row_total, column=7).number_format = 'R$ #,##0.00'
        ws.cell(row=row_total, column=9, value=float(venda_total_geral)).font = Font(bold=True)
        ws.cell(row=row_total, column=9).number_format = 'R$ #,##0.00'
        ws.cell(row=row_total, column=10, value=float(venda_total_geral - custo_total_geral)).font = Font(bold=True)
        ws.cell(row=row_total, column=10).number_format = 'R$ #,##0.00'

        for col in ws.columns:
            max_length = max(len(str(cell.value)) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 2

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="relatorio_estoque.xlsx"'
        wb.save(response)
        return response

    return HttpResponse('Formato inválido', status=400)