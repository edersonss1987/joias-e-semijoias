from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import Material, EntradaMaterial, Fornecedor
from .forms import MaterialForm, EntradaMaterialForm, FornecedorForm # Precisamos criar esse último form




@login_required
def lista_materiais(request):
    # Filtra para não mostrar materiais excluídos
    materiais = Material.objects.filter(excluido=False).order_by('nome')
    return render(request, 'fornecedores/lista_materiais.html', {'materiais': materiais})




@login_required
def cadastrar_material(request):
    if request.method == 'POST':
        form = MaterialForm(request.POST, request.FILES) 
        if form.is_valid():
            form.save()
            messages.success(request, 'Material cadastrado com sucesso!')
            return redirect('lista_materiais')
    else:
        form = MaterialForm()
    return render(request, 'fornecedores/form_material.html', {'form': form, 'titulo': 'Novo Material'})


@login_required
def editar_material(request, id):
    material = get_object_or_404(Material, id=id)

    if request.method == 'POST':
        form = MaterialForm(request.POST, request.FILES, instance=material)
        if form.is_valid():
            material_salvo = form.save(commit=False)
            
            # Lógica da lixeira da foto
            if 'foto_clear' in request.POST:
                if material_salvo.foto:
                    material_salvo.foto.delete(save=False)
                material_salvo.foto = None
                
            material_salvo.save()
            messages.success(request, f'Material "{material.nome}" atualizado com sucesso!')
            return redirect('lista_materiais')
    else:
        form = MaterialForm(instance=material)

    return render(request, 'fornecedores/form_material.html', {
        'form': form, 
        'titulo': 'Editar Material',
        'material': material
    })


@login_required
@require_POST
def excluir_material(request, id):
    material = get_object_or_404(Material, id=id)
    material.excluido = True
    material.save()
    messages.success(request, f'Material "{material.nome}" removido do sistema.')
    return redirect('lista_materiais')


@login_required
@require_POST
def excluir_foto_material(request, id):
    material = get_object_or_404(Material, id=id)
    if material.foto:
        material.foto.delete(save=False)
        material.foto = None
        material.save()
        messages.success(request, 'Foto removida.')
    return redirect('editar_material', id=material.id)


def registrar_compra(request):
    if request.method == 'POST':
        form = EntradaMaterialForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Compra registrada e estoque atualizado!')
            return redirect('lista_materiais')
    else:
        form = EntradaMaterialForm()
    
    ultimas_compras = EntradaMaterial.objects.all().order_by('-data_compra')[:10]
    return render(request, 'fornecedores/registrar_compra.html', {'form': form, 'ultimas_compras': ultimas_compras})

@login_required
def cadastrar_fornecedor(request):
    if request.method == 'POST':
        form = FornecedorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fornecedor cadastrado com sucesso!')
            return redirect('lista_fornecedores') # Redireciona para a lista agora
    else:
        form = FornecedorForm()
    return render(request, 'fornecedores/form_fornecedor.html', {'form': form})

@login_required
def editar_fornecedor(request, id):
    fornecedor = get_object_or_404(Fornecedor, id=id)

    if request.method == 'POST':
        form = FornecedorForm(request.POST, instance=fornecedor)
        if form.is_valid():
            form.save()
            messages.success(request, f'Fornecedor "{fornecedor.nome}" atualizado com sucesso!')
            return redirect('lista_fornecedores')
    else:
        form = FornecedorForm(instance=fornecedor)

    return render(request, 'fornecedores/form_fornecedor.html', {
        'form': form, 
        'titulo': 'Editar Fornecedor',
        'fornecedor': fornecedor
    })


@login_required
def lista_fornecedores(request):
    fornecedores = Fornecedor.objects.filter(excluido=False).order_by('nome')
    return render(request, 'fornecedores/lista_fornecedores.html', {'fornecedores': fornecedores})



@login_required
@require_POST
def excluir_fornecedor(request, id):
    fornecedor = get_object_or_404(Fornecedor, id=id)
    fornecedor.excluido = True
    fornecedor.save()
    messages.success(request, f'Fornecedor "{fornecedor.nome}" removido do sistema.')
    return redirect('lista_fornecedores')