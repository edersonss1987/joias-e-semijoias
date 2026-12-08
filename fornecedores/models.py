from django.db import models
from decimal import Decimal

class Fornecedor(models.Model):
    nome = models.CharField(max_length=150)
    cnpj = models.CharField(max_length=18, blank=True, null=True)
    telefone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    observacao = models.TextField(blank=True, null=True)
    excluido = models.BooleanField(default=False) 

    def __str__(self):
        return self.nome

class Material(models.Model):
    TIPOS = (
        ('embalagem', 'Embalagem (Sacolas, Caixas)'),        
        ('escritorio', 'Escritório (Papel, Caneta)'),
        ('marketing', 'Marketing (Tags, Cartões)'),
        ('outros', 'Outros'),
    )

    nome = models.CharField(max_length=100)
    tipo = models.CharField(max_length=20, choices=TIPOS, default='embalagem')
    unidade_medida = models.CharField(max_length=10, default='un', help_text="Ex: un, rolo, cx")
    estoque_atual = models.IntegerField(default=0)
    estoque_minimo = models.IntegerField(default=10, help_text="Alerta quando atingir este valor")
    foto = models.ImageField(upload_to='materiais/fotos/', null=True, blank=True, verbose_name="Foto do Material")
    
    # NOVOS CAMPOS AQUI
    ativo = models.BooleanField(default=True)
    excluido = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.nome} (Estoque: {self.estoque_atual})"

class EntradaMaterial(models.Model):
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='entradas')
    fornecedor = models.ForeignKey(Fornecedor, on_delete=models.PROTECT)
    data_compra = models.DateField()
    quantidade = models.IntegerField()
    custo_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    @property
    def custo_total(self):
        return self.quantidade * self.custo_unitario

    def save(self, *args, **kwargs):
        # Se for uma nova entrada, atualiza o estoque do material
        if not self.pk:
            self.material.estoque_atual += self.quantidade
            self.material.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Compra: {self.quantidade}x {self.material.nome}"