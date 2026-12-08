from django.db import models
from decimal import Decimal, ROUND_HALF_UP

from clientes.models import Clientes
from produtos.models import Produtos
from simple_history.models import HistoricalRecords # <-- Importação
from django.conf import settings



class Vendas(models.Model):

    STATUS_CHOICES = (
        ('aberta', 'Aberta'),
        ('concluida', 'Concluída'),
        ('cancelada', 'Cancelada'),
    )

    FORMA_PAGAMENTO = (
        ('dinheiro', 'Dinheiro'),
        ('pix', 'PIX'),
        ('credito', 'Cartão de Crédito'),
        ('debito', 'Cartão de Débito'),
        ('transferencia', 'Transferência'),
        ('outro', 'Outro'),
    )

    id = models.AutoField(primary_key=True)

    cliente = models.ForeignKey(
        Clientes,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='vendas'
    )

    data_venda = models.DateTimeField(auto_now_add=True)

    valor_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    desconto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    forma_pagamento = models.CharField(
        max_length=20,
        choices=FORMA_PAGAMENTO,
        blank=True
    )

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='aberta'
    )
    
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)

    observacao = models.TextField(blank=True)
    history = HistoricalRecords()

    # -------- Propriedades auxiliares (não são colunas no banco) --------

    @property
    def total_itens(self):
        """Soma das quantidades de todos os itens da venda."""
        return sum(item.quantidade for item in self.itens.all())

    @property
    def subtotal(self):
        """Soma dos subtotais dos itens (sem desconto)."""
        return sum(item.subtotal for item in self.itens.all())

    @property
    def valor_com_desconto(self):
        """Total final aplicando desconto."""
        return max(self.subtotal - self.desconto, Decimal('0.00'))

    def __str__(self):
        nome_cliente = self.cliente.nome if self.cliente else 'Sem cliente'
        return f'Venda #{self.id} - {nome_cliente}'

    class Meta:
        ordering = ['-data_venda']
        verbose_name = 'Venda'
        verbose_name_plural = 'Vendas'

class ItemVendas(models.Model):

    id = models.AutoField(primary_key=True)

    venda = models.ForeignKey(
        Vendas,
        on_delete=models.CASCADE,   # se a venda some, os itens somem junto
        related_name='itens'
    )

    produto = models.ForeignKey(
        Produtos,
        on_delete=models.PROTECT,   # protege o produto do histórico
        related_name='itens_vendidos'
    )

    quantidade = models.PositiveIntegerField()

    preco_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # NOVO CAMPO AQUI
    custo_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text="Custo do produto no momento da venda (Histórico)"
    )

    @property
    def subtotal(self):
        """Subtotal calculado (quantidade × preço unitário)."""
        return (self.preco_unitario * self.quantidade).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

    def __str__(self):
        return f'{self.produto.nome} x {self.quantidade} - Venda #{self.venda.id}'

    class Meta:
        verbose_name = 'Item de Venda'
        verbose_name_plural = 'Itens de Venda'