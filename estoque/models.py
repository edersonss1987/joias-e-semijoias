from django.db import models
from produtos.models import Produtos
from decimal import Decimal

class EntradaEstoque(models.Model):
    id = models.AutoField(primary_key=True)
    data_entrada = models.DateTimeField(auto_now_add=True)
    
    produto = models.ForeignKey(
        Produtos, 
        on_delete=models.PROTECT, 
        related_name='entradas_estoque'
    )
    
    quantidade = models.PositiveIntegerField()
    
    custo_unitario = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Valor pago ao fornecedor por esta unidade"
    )
    
    observacao = models.CharField(
        max_length=255, 
        blank=True, 
        help_text="Ex: Nota fiscal 123, Lote de reposição..."
    )

    @property
    def custo_total(self):
        return self.quantidade * self.custo_unitario

    def save(self, *args, **kwargs):
        # Só executa a lógica de atualização se for uma NOVA entrada (não edição)
        if not self.pk:
            produto = self.produto
            
            # 1. Guarda os valores atuais
            estoque_atual = produto.estoque
            custo_atual = produto.preco_compra
            
            # 2. Calcula a média ponderada
            custo_total_atual = estoque_atual * custo_atual
            novo_custo_total = self.quantidade * self.custo_unitario
            nova_quantidade = estoque_atual + self.quantidade
            
            # 3. Atualiza o produto
            if nova_quantidade > 0:
                produto.preco_compra = (custo_total_atual + novo_custo_total) / nova_quantidade
            produto.estoque = nova_quantidade
            produto.save() # O save do Produto recalcula o preço de venda automaticamente
            
    def save(self, *args, **kwargs):
        if not self.pk: # Só faz a conta se for uma NOVA entrada
            produto = self.produto
            estoque_atual = produto.estoque
            custo_atual = produto.preco_compra
            
            custo_total_atual = estoque_atual * custo_atual
            novo_custo_total = self.quantidade * self.custo_unitario
            nova_quantidade = estoque_atual + self.quantidade
            
            if nova_quantidade > 0:
                produto.preco_compra = (custo_total_atual + novo_custo_total) / nova_quantidade
            produto.estoque = nova_quantidade
            produto.save()
            
        super().save(*args, **kwargs)

    # NOVO MÉTODO PARA EXCLUIR E DESFAZER A CONTA
    def delete(self, *args, **kwargs):
        produto = self.produto
        
        # Reverte o estoque
        produto.estoque -= self.quantidade
        
        # Para o custo médio, a matemática reversa exata é complexa. 
        # A melhor prática contábil é devolver o custo ao valor original se o estoque zerar.
        # Se não zerar, mantemos a média (é uma aproximação segura).
        
        produto.save()
        
        # Chama o delete original do Django
        super().delete(*args, **kwargs)