from django.core.management.base import BaseCommand
from autogest_app import basededados, basededados_mongo


class Command(BaseCommand):
    help = "Sincroniza estatísticas da última hora do PostgreSQL para o MongoDB."

    def handle(self, *args, **options):
        ultima_hora = basededados.obter_estatistica_ultima_hora(perfil="owner")
        basededados_mongo.atualizar_estatistica_ultima_hora(ultima_hora)
        self.stdout.write(self.style.SUCCESS("Estatística da última hora sincronizada no MongoDB."))
