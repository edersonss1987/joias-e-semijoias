from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('trocar-senha/', views.trocar_senha, name='trocar_senha'),
    
    # Usuários
    path('usuarios/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/criar/', views.criar_usuario, name='criar_usuario'),
    path('usuarios/resetar-senha/<int:user_id>/', views.resetar_senha, name='resetar_senha'),
    
    # Perfis
    path('configuracoes/perfis/', views.listar_perfis, name='listar_perfis'),
    path('configuracoes/perfis/novo/', views.gerenciar_perfil, name='criar_perfil'),
    path('configuracoes/perfis/editar/<int:id>/', views.gerenciar_perfil, name='editar_perfil'),
    
    path('usuarios/editar/<int:user_id>/', views.editar_usuario, name='editar_usuario'),
    path('usuarios/excluir/<int:user_id>/', views.excluir_usuario, name='excluir_usuario'),
]