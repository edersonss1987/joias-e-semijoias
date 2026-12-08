# vendas/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.vendas_list, name='vendas_list'),
    path('cadastro/', views.vendas_cadastro, name='vendas_cadastro'),
    path('adicionar-carrinho/', views.adicionar_ao_carrinho, name='adicionar_ao_carrinho'),
    
    # NOVAS ROTAS
    path('realizadas/', views.vendas_realizadas, name='vendas_realizadas'),# auditoria de venda
    path('historico/', views.vendas_historico, name='vendas_historico'), # O B.I.
    path('alterar-item/<str:chave>/', views.alterar_item_carrinho, name='alterar_item_carrinho'),
    path('remover-item/<str:chave>/', views.remover_item_carrinho, name='remover_item_carrinho'),
    path('limpar-carrinho/', views.limpar_carrinho, name='limpar_carrinho'),
    path('selecionar-cliente/', views.selecionar_cliente, name='selecionar_cliente'),
    path('finalizar-venda/', views.finalizar_venda, name='finalizar_venda'),
    path('cancelar/<int:id>/', views.cancelar_venda, name='cancelar_venda'),
    path('aplicar-desconto/', views.aplicar_desconto, name='aplicar_desconto'),
    path('buscar-clientes/', views.buscar_clientes_ajax, name='buscar_clientes_ajax'),
    path('recibo/<int:id>/', views.vendas_recibo, name='vendas_recibo'),
]