from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta
from urllib.parse import quote

from clientes.models import Clientes
from vendas.models import Vendas
from django.contrib.auth.decorators import login_required


@login_required
def lista_whatsapp(request):
    hoje = timezone.localdate()
    mes_atual = hoje.month
    
    # --- 1. ANIVERSARIANTES DO MÊS ---
    aniversariantes = Clientes.objects.filter(
        ativo=True, 
        excluido=False, 
        data_nascimento__month=mes_atual
    ).order_by('data_nascimento__day')

    lista_aniversariantes = []
    for c in aniversariantes:
        telefone = ''.join(filter(str.isdigit, c.celular))
        if len(telefone) >= 10:
            if not telefone.startswith('55'):
                telefone = f'55{telefone}'
            
            mensagem = f"Olá {c.nome.split()[0]}, tudo bem? Passando para desejar um feliz aniversário! 🎉 Como presente, preparamos um cupom especial de 10% de desconto para você escolher uma joia nova. Válido este mês!"
            
            link_whatsapp = f"https://wa.me/{telefone}?text={quote(mensagem)}"
            
            lista_aniversariantes.append({
                'cliente': c,
                'dia': c.data_nascimento.day,
                'link': link_whatsapp
            })

    # --- 2. CLIENTES INATIVOS (Reativação) ---
    data_limite = hoje - timedelta(days=60)
    
    clientes_inativos = Clientes.objects.filter(
        ativo=True, 
        excluido=False,
        created_at__lte=data_limite 
    ).exclude(
        id__in=Vendas.objects.filter(
            status='concluida',
            data_venda__gte=data_limite
        ).values_list('cliente_id', flat=True)
    ).order_by('nome')

    lista_inativos = []
    for c in clientes_inativos:
        telefone = ''.join(filter(str.isdigit, c.celular))
        if len(telefone) >= 10:
            if not telefone.startswith('55'):
                telefone = f'55{telefone}'
                
            mensagem = f"Olá {c.nome.split()[0]}, sentimos sua falta! 🥺 Temos novidades lindas na Gederlu Joias e separamos uma condição especial para você voltar a brilhar com a gente. Vem conferir!"
            
            link_whatsapp = f"https://wa.me/{telefone}?text={quote(mensagem)}"
            
            lista_inativos.append({
                'cliente': c,
                'link': link_whatsapp
            })

    contexto = {
        'aniversariantes': lista_aniversariantes,
        'inativos': lista_inativos,
        'mes_nome': hoje.strftime('%B').capitalize(),
    }

    return render(request, 'marketing/lista_whatsapp.html', contexto)



#_________________________________________________________________________________________________________
@login_required
def campanhas(request):
    # Pega os filtros da tela
    publico = request.GET.get('publico', 'todos')
    texto_mensagem = request.GET.get('mensagem', '')

    # Query base: clientes ativos e não excluídos
    clientes = Clientes.objects.filter(ativo=True, excluido=False)

    # Aplica filtros de público (Sugestões prontas para datas)
    if publico == 'todos':
        pass # Já está pegando todos
    elif publico == 'mulheres':
        # Supondo que você possa adicionar um campo "sexo" no futuro, 
        # mas por agora vamos usar todos como exemplo
        pass 
    elif publico == 'vip':
        # Clientes que mais compram (pegaremos os top 20 por exemplo)
        pass

    lista_disparo = []
    
    # Se o usuário clicou em "Gerar Lista" ou se já tem mensagem
    if texto_mensagem:
        for c in clientes:
            telefone = ''.join(filter(str.isdigit, c.celular))
            if len(telefone) >= 10:
                if not telefone.startswith('55'):
                    telefone = f'55{telefone}'
                
                # Substitui o [NOME] pelo primeiro nome do cliente
                msg_personalizada = texto_mensagem.replace('[NOME]', c.nome.split()[0])
                
                link_whatsapp = f"https://wa.me/{telefone}?text={quote(msg_personalizada)}"
                
                lista_disparo.append({
                    'cliente': c,
                    'link': link_whatsapp
                })

    contexto = {
        'publico_atual': publico,
        'mensagem_atual': texto_mensagem,
        'lista_disparo': lista_disparo,
        'total_contatos': len(lista_disparo),
    }

    return render(request, 'marketing/campanhas.html', contexto)