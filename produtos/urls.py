from django.urls import path
from . import views

#app_name = 'produtos'

urlpatterns = [
    path('', views.produtos_list, name='produtos_list'),
    path('cadastro/', views.produtos_cadastro, name='produtos_cadastro'),
    path('editar<int:id>/', views.produtos_editar, name='produtos_editar'),
    path('excluir/<int:id>/',views.produtos_excluir, name='produtos_excluir'),
    path('excluir-foto/<int:id>/', views.produtos_excluir_foto, name='produtos_excluir_foto'),
]