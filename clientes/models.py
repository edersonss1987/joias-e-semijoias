from django.db import models
from simple_history.models import HistoricalRecords

class Clientes(models.Model):
    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)
    nome = models.CharField(max_length=100)
    data_nascimento = models.DateField(null=True, blank=True, verbose_name="Data de Nascimento")
    email = models.EmailField()
    celular = models.CharField(max_length=20)
    telefone = models.CharField(max_length=20, blank=True)
    cep = models.CharField(max_length=10)
    endereco = models.CharField(max_length=255)
    complemento = models.CharField(max_length=100, blank=True)
    ativo = models.BooleanField(default=True)
    excluido = models.BooleanField(default=False)
    
    # CAMPO DA FOTO
    foto = models.ImageField(upload_to='clientes/fotos/', null=True, blank=True, verbose_name="Foto do Cliente")
    
    history = HistoricalRecords()

    def __str__(self):
        return self.nome