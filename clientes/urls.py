from django.urls import path
from . import views

#app_name = 'clientes'

urlpatterns = [
    path('', views.clientes_list, name='clientes_list'),
    path('cadastro/', views.clientes_cadastro, name='clientes_cadastro'),
    path('editar/<int:id>/', views.clientes_editar, name='clientes_editar'),
    path('excluir/<int:id>/',views.clientes_excluir, name='clientes_excluir'),
    path('excluir-foto/<int:id>/', views.clientes_excluir_foto, name='clientes_excluir_foto'),
]