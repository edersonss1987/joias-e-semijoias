from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.contrib import messages
from .models import Perfil, Permissao, Modulo
from .forms import UsuarioForm,EditarUsuarioForm


# Função auxiliar para verificar se é admin
def eh_administrador(user):
    if user.is_superuser:
        return True
    if hasattr(user, 'perfil') and user.perfil is not None:
        return user.perfil.nome_perfil == 'Administrador'
    return False

# --- LOGIN ---
def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        senha = request.POST.get('password')
        user = authenticate(request, email=email, password=senha)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'E-mail ou senha inválidos.')
    
    return render(request, 'login_acesso/login.html')

# --- LOGOUT ---
def logout_view(request):
    logout(request)
    return redirect('login')

# --- CRIAR USUÁRIO (Apenas Admin) ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
def criar_usuario(request):
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Pega o perfil escolhido no formulário (precisamos adicionar esse campo no forms.py)
            perfil_id = request.POST.get('perfil')
            if perfil_id:
                perfil = get_object_or_404(Perfil, id=perfil_id)
                # Associa o usuário ao perfil
                perfil.user = user
                perfil.save()
            else:
                # Cria um perfil padrão se não escolher nenhum
                Perfil.objects.create(user=user, nome_perfil='Vendedor')
            
            messages.success(request, f'Usuário {user.email} criado com sucesso!')
            return redirect('listar_usuarios')
    else:
        form = UsuarioForm()

    perfis = Perfil.objects.all().order_by('nome_perfil')
    return render(request, 'login_acesso/criar_usuario.html', {'form': form, 'perfis': perfis})

# --- TROCAR SENHA (O próprio usuário logado) ---
@login_required
def trocar_senha(request):
    if request.method == 'POST':
        senha_atual = request.POST.get('senha_atual')
        nova_senha = request.POST.get('nova_senha')
        confirmar_senha = request.POST.get('confirmar_senha')

        if not request.user.check_password(senha_atual):
            messages.error(request, 'Senha atual incorreta.')
        elif nova_senha != confirmar_senha:
            messages.error(request, 'As novas senhas não coincidem.')
        elif len(nova_senha) < 6:
            messages.error(request, 'A nova senha deve ter pelo menos 6 caracteres.')
        else:
            request.user.set_password(nova_senha)
            request.user.save()
            messages.success(request, 'Senha alterada com sucesso!')
            return redirect('login')
            
    return render(request, 'login_acesso/trocar_senha.html')

# --- RESETAR SENHA (Admin reseta senha de outro usuário) ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
def resetar_senha(request, user_id):
    user_alvo = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        nova_senha = request.POST.get('nova_senha')
        
        if len(nova_senha) < 6:
            messages.error(request, 'A senha deve ter pelo menos 6 caracteres.')
        else:
            user_alvo.set_password(nova_senha)
            user_alvo.save()
            messages.success(request, f'Senha de {user_alvo.email} resetada com sucesso!')
            return redirect('listar_usuarios')
            
    return render(request, 'login_acesso/resetar_senha.html', {'user_alvo': user_alvo})

# --- LISTAR USUÁRIOS ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
def listar_usuarios(request):
    usuarios = User.objects.all().select_related('perfil').order_by('email')
    return render(request, 'login_acesso/listar_usuarios.html', {'usuarios': usuarios})

# --- LISTAR PERFIS ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
def listar_perfis(request):
    perfis = Perfil.objects.all().order_by('nome_perfil')
    return render(request, 'login_acesso/listar_perfis.html', {'perfis': perfis})

# --- CRIAR/EDITAR PERFIL ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
def gerenciar_perfil(request, id=None):
    perfil = get_object_or_404(Perfil, id=id) if id else None
    modulos = Modulo.objects.all().order_by('nome')

    if request.method == 'POST':
        nome_perfil = request.POST.get('nome_perfil')
        
        if not perfil:
            perfil = Perfil.objects.create(nome_perfil=nome_perfil)
        else:
            perfil.nome_perfil = nome_perfil
            perfil.save()

        for modulo in modulos:
            nivel = request.POST.get(f'nivel_{modulo.id}', 'N')
            Permissao.objects.update_or_create(
                perfil=perfil, modulo=modulo, defaults={'nivel': nivel}
            )
        
        messages.success(request, 'Perfil e permissões salvos com sucesso!')
        return redirect('listar_perfis')

    # Prepara uma lista formatada para o template
    modulos_com_permissoes = []
    for m in modulos:
        nivel_atual = 'N' # Padrão é sem acesso
        if perfil:
            permissao = perfil.permissoes.filter(modulo=m).first()
            if permissao:
                nivel_atual = permissao.nivel
        
        modulos_com_permissoes.append({
            'modulo': m,
            'nivel': nivel_atual
        })

    return render(request, 'login_acesso/form_perfil.html', {
        'perfil': perfil, 
        'modulos_com_permissoes': modulos_com_permissoes
    })
    

from .forms import UsuarioForm, EditarUsuarioForm # <-- Importe o novo form

# --- EDITAR USUÁRIO ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
def editar_usuario(request, user_id):
    user_alvo = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = EditarUsuarioForm(request.POST, instance=user_alvo)
        if form.is_valid():
            usuario_salvo = form.save(commit=False)
            
            # Atualiza o Perfil
            novo_perfil_id = request.POST.get('perfil_id')
            if novo_perfil_id:
                novo_perfil = get_object_or_404(Perfil, id=novo_perfil_id)
                # Remove o perfil antigo se o usuário tiver um
                if hasattr(usuario_salvo, 'perfil'):
                    Perfil.objects.filter(user=usuario_salvo).exclude(id=novo_perfil.id).delete()
                # Vincula o novo perfil ao usuário
                novo_perfil.user = usuario_salvo
                novo_perfil.save()
                
            usuario_salvo.save()
            messages.success(request, f'Usuário {user_alvo.email} atualizado com sucesso!')
            return redirect('listar_usuarios')
    else:
        form = EditarUsuarioForm(instance=user_alvo)
    
    return render(request, 'login_acesso/editar_usuario.html', {'form': form, 'user_alvo': user_alvo})

# --- EXCLUIR / BLOQUEAR ACESSO ---
@login_required
@user_passes_test(eh_administrador, login_url='login')
@require_POST
def excluir_usuario(request, user_id):
    user_alvo = get_object_or_404(User, id=user_id)
    
    if user_alvo == request.user:
        messages.error(request, 'Você não pode excluir o seu próprio usuário.')
    else:
        user_alvo.is_active = False # Bloqueia o login no Django
        user_alvo.save()
        messages.success(request, f'Usuário {user_alvo.email} bloqueado com sucesso!')
        
    return redirect('listar_usuarios')