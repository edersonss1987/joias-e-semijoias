from django.urls import path
from . import views

urlpatterns = [
    path('whatsapp/', views.lista_whatsapp, name='marketing_whatsapp'),
    path('campanhas/', views.campanhas, name='marketing_campanhas'),
]