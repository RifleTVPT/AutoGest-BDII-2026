from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('clientes/', views.clientes_view, name='clientes'),
    path('clientes/eliminar/<int:cliente_id>/', views.eliminar_cliente_view, name='eliminar_cliente'),
    path('veiculos/', views.veiculos_view, name='veiculos'),
    path('veiculos/eliminar/<int:veiculo_id>/', views.eliminar_veiculo_view, name='eliminar_veiculo'),
    path('componentes/', views.componentes_view, name='componentes'),
    path('componentes/eliminar/<str:comp_id>/', views.eliminar_componente_view, name='eliminar_componente'),
    path('servicos/', views.servicos_view, name='servicos'),
    path('servicos/registados/', views.servicos_registados_view, name='servicos_registados'),
    path('servicos/historico/', views.servicos_historico_view, name='servicos_historico'),
    path('servicos/<int:servico_id>/detalhe/', views.detalhe_servico_view, name='detalhe_servico'),
    path('faturas/', views.faturas_view, name='faturas'),
    path('fornecedores/', views.fornecedores_view, name='fornecedores'),
    path('tuning/', views.tuning_view, name='tuning'),
    path('tuning/pedido/', views.tuning_pedido_view, name='tuning_pedido'),
    # Novas rotas Ficha 10
    path('desempenho/', views.desempenho_view, name='desempenho'),
    path('json/', views.gestao_json_view, name='gestao_json'),
    path('json/exportar/<int:num_fatura>/', views.exportar_fatura_view, name='exportar_fatura'),
]