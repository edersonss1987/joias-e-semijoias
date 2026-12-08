from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from functools import wraps

def requer_permissao(modulo_url_name, nivel_necessario='V'):
    """
    Uso: @requer_permissao('relatorios_lucro', 'V')
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            # Admin tem passe livre
            if request.user.is_superuser or (hasattr(request.user, 'perfil') and request.user.perfil.nome_perfil == 'Administrador'):
                return view_func(request, *args, **kwargs)

            # Verifica a permissão do Vendedor/Gerente
            if hasattr(request.user, 'perfil') and request.user.perfil:
                try:
                    permissao = request.user.perfil.permissoes.get(modulo__url_name=modulo_url_name)
                    if permissao.nivel == 'N':
                        raise PermissionDenied # Erro 403 (Acesso Negado)
                        
                    if nivel_necessario == 'T' and permissao.nivel != 'T':
                        raise PermissionDenied
                        
                except Exception:
                    raise PermissionDenied
            else:
                raise PermissionDenied

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator