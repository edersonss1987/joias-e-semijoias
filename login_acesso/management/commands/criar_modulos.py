from django.core.management.base import BaseCommand
from login_acesso.models import Modulo

class Command(BaseCommand):
    help = 'Cria os módulos padrão do sistema'

    def handle(self, *args, **kwargs):
        modulos = [
            ('Dashboard', 'dashboard'),
            ('Clientes', 'clientes_list'),
            ('Produtos', 'produtos_list'),
            ('Fornecedores', 'lista_fornecedores'),
            ('Insumos', 'lista_materiais'),
            ('Vendas', 'vendas_list'),
            ('Relatórios', 'relatorios_lucro'),
            ('Marketing', 'marketing_whatsapp'),
            ('Usuários', 'listar_usuarios'),
        ]

        for nome, url in modulos:
            obj, created = Modulo.objects.get_or_create(nome=nome, url_name=url)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Módulo "{nome}" criado.'))
            else:
                self.stdout.write(self.style.WARNING(f'Módulo "{nome}" já existia.'))

        self.stdout.write(self.style.SUCCESS('Todos os módulos foram processados com sucesso!'))