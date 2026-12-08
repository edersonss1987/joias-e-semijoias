from django.urls import path
from . import views

urlpatterns = [
    path('lista_materiais/', views.lista_materiais, name='lista_materiais'),
    path('materiais/novo/', views.cadastrar_material, name='cadastrar_material'),
    path('materiais/editar/<int:id>/', views.editar_material, name='editar_material'),
    path('materiais/excluir/<int:id>/', views.excluir_material, name='excluir_material'),
    path('materiais/excluir-foto/<int:id>/', views.excluir_foto_material, name='excluir_foto_material'),    
    path('compras/nova/', views.registrar_compra, name='registrar_compra'),
    path('fornecedores/novo/', views.cadastrar_fornecedor, name='cadastrar_fornecedor'),
    path('fornecedores/', views.lista_fornecedores, name='lista_fornecedores'),
    path('fornecedores/editar/<int:id>/', views.editar_fornecedor, name='editar_fornecedor'),
    path('fornecedores/excluir/<int:id>/', views.excluir_fornecedor, name='excluir_fornecedor'),
]