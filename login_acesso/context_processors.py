from .models import Permissao

def permissoes_context(request):
    if request.user.is_authenticated and hasattr(request.user, 'perfil') and request.user.perfil:
        # Se for Admin, libera tudo automaticamente (retorna True para todos)
        if request.user.is_superuser or request.user.perfil.nome_perfil == 'Administrador':
            return {'is_admin': True}
            
        # Se for outro perfil, busca as permissões no banco
        perms = Permissao.objects.filter(perfil=request.user.perfil).select_related('modulo')
        
        # Dicionário: {'vendas_list': 'T', 'relatorios_lucro': 'N', etc.}
        permissoes_dict = {p.modulo.url_name: p.nivel for p in perms}
        
        return {'permissoes': permissoes_dict, 'is_admin': False}
        
    return {'permissoes': {}, 'is_admin': False}