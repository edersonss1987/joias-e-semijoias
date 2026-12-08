from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import resolve
from .models import Permissao

class PermissoesMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.user.is_superuser:
            # Pega o nome da rota que o usuário está tentando acessar (ex: 'relatorios_lucro')
            url_name = resolve(request.path_info).url_name
            
            # Se ele tem um perfil, verifica a regra
            if hasattr(request.user, 'perfil') and request.user.perfil:
                try:
                    # Busca a permissão no banco
                    permissao = request.user.perfil.permissoes.get(modulo__url_name=url_name)
                    
                    # Se o nível for 'N' (Sem Acesso), bloqueia
                    if permissao.nivel == 'N':
                        raise PermissionDenied # Exibe o erro 403 (Acesso Negado)
                except Permissao.DoesNotExist:
                    # Se a URL não estiver mapeada na tabela de módulos, deixa passar.
                    # (Isso é útil para URLs como logout, trocar senha, dashboard, etc.)
                    pass

        return self.get_response(request)