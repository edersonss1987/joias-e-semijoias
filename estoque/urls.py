from django.urls import path
from . import views

urlpatterns = [
    path('', views.registrar_entrada, name='registrar_entrada'),
    path('excluir/<int:id>/', views.excluir_entrada, name='excluir_entrada'),
]