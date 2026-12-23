from django.core.management.base import BaseCommand
from autogest_app import basededados, basededados_mongo


class Command(BaseCommand):
    help = "Sincroniza estatísticas periódicas (dia, semana e mês anterior) do PostgreSQL para o MongoDB."

    def handle(self, *args, **options):
        dia = basededados.obter_estatistica_dia_anterior(perfil="owner")
        semana = basededados.obter_estatistica_semana_anterior(perfil="owner")
        mes = basededados.obter_estatistica_mes_anterior(perfil="owner")
        basededados_mongo.atualizar_estatisticas_periodicas(dia, semana, mes)
        self.stdout.write(self.style.SUCCESS("Estatísticas periódicas (dia/semana/mês) sincronizadas no MongoDB."))
