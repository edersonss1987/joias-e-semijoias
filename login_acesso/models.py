from django.db import models
from django.contrib.auth.models import User


class Modulo(models.Model):
    nome = models.CharField(max_length=50, unique=True)
    url_name = models.CharField(max_length=50, help_text="Nome da rota (ex: 'vendas_list')")
    
    def __str__(self):
        return self.nome

class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil', null=True, blank=True)
    nome_perfil = models.CharField(max_length=50)
    
    def __str__(self):
        return self.nome_perfil

class Permissao(models.Model):
    NIVEIS = (
        ('T', 'Total (Ver e Editar)'),
        ('V', 'Visualizar (Apenas Ver)'),
        ('N', 'Sem Acesso'),
    )
    
    perfil = models.ForeignKey(Perfil, on_delete=models.CASCADE, related_name='permissoes')
    modulo = models.ForeignKey(Modulo, on_delete=models.CASCADE)
    nivel = models.CharField(max_length=1, choices=NIVEIS, default='N')

    class Meta:
        unique_together = ('perfil', 'modulo')
        
    def __str__(self):
        return f"{self.perfil.nome_perfil} - {self.modulo.nome}: {self.get_nivel_display()}"