
from django.db import models
from decimal import Decimal, ROUND_HALF_UP
from simple_history.models import HistoricalRecords # <-- Importação
from fornecedores.models import Fornecedor



class Produtos(models.Model):

    choices = (
        ('correntes', 'Correntes'),
        ('colares', 'Colares'),
        ('pulseiras', 'Pulseiras'),
        ('brincos', 'Brincos'),
        ('aneis', 'Anéis'),
        ('outros', 'Outros'),
    )

    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)
    nome = models.CharField(max_length=150)
    codigo_peca = models.CharField(max_length=20, unique=True)
    descricao = models.TextField(blank=True)
    estoque = models.PositiveIntegerField(default=0)
    preco_compra = models.DecimalField(max_digits=10,decimal_places=2)
    percentual_de_acrescimo = models.PositiveIntegerField(default=0)
    preco = models.DecimalField(max_digits=10,decimal_places=2,default=0)
    tipo_peca = models.CharField(max_length=20,choices=choices)
    fornecedor = models.ForeignKey(Fornecedor, on_delete=models.SET_NULL, null=True, blank=True, related_name='produtos' )
    ativo = models.BooleanField(default=True)
    excluido = models.BooleanField(default=False)
    history = HistoricalRecords()
    preco_compra = models.DecimalField(max_digits=10, decimal_places=2)
    percentual_de_acrescimo = models.PositiveIntegerField(default=0)
    foto = models.ImageField(upload_to='produtos/fotos/',null=True,blank=True,verbose_name="Foto da Peça")   
    codigo_barras = models.CharField(max_length=50,blank=True,null=True,verbose_name="Código de Barras (EAN)")
    
    # NOVO CAMPO AQUI
    taxa_maquininha = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.00, 
        help_text="Taxa da operadora de cartão (%)"
    )
    
    preco = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    # ... (resto dos campos) ...

    def save(self, *args, **kwargs):
        # Calculando o preço de venda (Compra + %Acrescimo + %TaxaMaquininha)
        margem_lucro = Decimal(self.percentual_de_acrescimo) / Decimal('100')
        taxa_cartao = Decimal(self.taxa_maquininha) / Decimal('100')
        
        # A soma dos percentuais (ex: 100% de lucro + 5% de taxa = 105%)
        percentual_total = margem_lucro + taxa_cartao

        self.preco = (
            self.preco_compra * (Decimal('1') + percentual_total)
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nome} - {self.codigo_peca}'
    
