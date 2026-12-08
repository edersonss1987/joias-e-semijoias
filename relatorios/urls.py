from django.urls import path
from . import views

urlpatterns = [
    path('lucro/', views.relatorios_lucro, name='relatorios_lucro'),
    path('lucro/exportar/', views.relatorios_exportar_lucro, name='relatorios_exportar_lucro'),
    path('lucro-liquido/', views.relatorios_lucro_liquido, name='relatorios_lucro_liquido'),
    path('lucro-liquido/exportar/', views.relatorios_exportar_lucro_liquido, name='relatorios_exportar_lucro_liquido'),
    path('investimento/', views.relatorios_investimento, name='relatorios_investimento'),
    path('investimento/exportar/', views.relatorios_exportar_investimento, name='relatorios_exportar_investimento'),
    path('produtos/', views.relatorios_produtos, name='relatorios_produtos'),
    path('produtos/exportar/', views.relatorios_exportar_produtos, name='relatorios_exportar_produtos'),
    path('pagamentos/', views.relatorios_formas_pagamento, name='relatorios_formas_pagamento'),
    path('pagamentos/exportar/', views.relatorios_exportar_formas_pagamento, name='relatorios_exportar_formas_pagamento'),
    path('estoque/', views.relatorios_estoque, name='relatorios_estoque'),
    path('estoque/exportar/', views.relatorios_exportar_estoque, name='relatorios_exportar_estoque'),
]