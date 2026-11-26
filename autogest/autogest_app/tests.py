from unittest.mock import patch

from django.test import Client, SimpleTestCase

from . import basededados
from .forms import ClienteForm, ComponenteForm, ServicoForm, TuningRequestForm, VeiculoForm


class FormValidationTests(SimpleTestCase):
    def test_cliente_aceita_nif_com_digito_de_controle_valido(self):
        prefixo = '24587029'
        soma = sum(int(digito) * peso for digito, peso in zip(prefixo, range(9, 1, -1)))
        resto = soma % 11
        nif = prefixo + str(0 if resto < 2 else 11 - resto)
        form = ClienteForm(data={
            'nome': 'Ana Silva',
            'nif': nif,
            'telemovel': '912345678',
            'email': 'ana@example.com',
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_cliente_rejeita_nif_com_digito_de_controle_invalido(self):
        form = ClienteForm(data={
            'nome': 'Ana Silva',
            'nif': '123456780',
            'telemovel': '912345678',
            'email': 'ana@example.com',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('nif', form.errors)

    def test_veiculo_normaliza_matricula_e_vin(self):
        form = VeiculoForm(data={
            'matricula': 'aa-00-aa',
            'vin': '1hgcm82633a004352',
            'marca': 'Honda',
            'modelo': 'Accord',
            'ano': '2022',
            'combustivel': 'Gasolina',
            'preco_venda': '12000.00',
            'estado': 'Disponível',
            'id_cliente': '',
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['matricula'], 'AA-00-AA')
        self.assertEqual(form.cleaned_data['vin'], '1HGCM82633A004352')

    def test_veiculo_rejeita_vin_com_comprimento_incorreto(self):
        form = VeiculoForm(data={
            'matricula': 'AA-00-AA',
            'vin': 'VIN-INVALIDO',
            'marca': 'Honda',
            'modelo': 'Accord',
            'ano': '2022',
            'combustivel': 'Gasolina',
            'preco_venda': '12000.00',
            'estado': 'Disponível',
            'id_cliente': '',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('vin', form.errors)

    def test_inventario_rejeita_stock_e_preco_negativos(self):
        form = ComponenteForm(data={
            'cod_peca': 'FILT-001',
            'nome_peca': 'Filtro de óleo',
            'categoria': 'Motor',
            'stock_atual': '-1',
            'preco_unitario': '-2.50',
            'id_taxa_iva': '1',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('stock_atual', form.errors)
        self.assertIn('preco_unitario', form.errors)

    def test_servico_rejeita_estado_fora_das_opcoes(self):
        form = ServicoForm(data={
            'id_cliente': '1',
            'id_veiculo': '1',
            'km_registo': '100',
            'tipo_servico': 'Revisão',
            'descricao_pedido': 'Revisão periódica',
            'estado_servico': 'Estado inventado',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('estado_servico', form.errors)


class DeleteMethodTests(SimpleTestCase):
    @patch('autogest_app.views.basededados.eliminar_cliente')
    def test_eliminar_cliente_nao_aceita_get(self, eliminar_cliente):
        response = self.client.get('/clientes/eliminar/1/')

        self.assertEqual(response.status_code, 405)
        eliminar_cliente.assert_not_called()

    @patch('autogest_app.views.basededados.eliminar_veiculo')
    def test_eliminar_veiculo_nao_aceita_get(self, eliminar_veiculo):
        response = self.client.get('/veiculos/eliminar/1/')

        self.assertEqual(response.status_code, 405)
        eliminar_veiculo.assert_not_called()

    @patch('autogest_app.views.basededados.eliminar_componente')
    def test_eliminar_componente_nao_aceita_get(self, eliminar_componente):
        response = self.client.get('/componentes/eliminar/1/')

        self.assertEqual(response.status_code, 405)
        eliminar_componente.assert_not_called()

    @patch('autogest_app.views.basededados.eliminar_cliente')
    def test_eliminar_cliente_exige_csrf(self, eliminar_cliente):
        client = Client(enforce_csrf_checks=True)
        response = client.post('/clientes/eliminar/1/')

        self.assertEqual(response.status_code, 403)
        eliminar_cliente.assert_not_called()


class CustomerDuplicateTests(SimpleTestCase):
    @patch('autogest_app.views.basededados.listar_clientes', return_value=[])
    @patch('autogest_app.views.basededados.inserir_cliente')
    def test_duplicados_de_cliente_abrem_modal_personalizado(self, inserir_cliente, listar_clientes):
        data = {
            'nome': 'Ana Silva',
            'nif': '245870296',
            'telemovel': '912345678',
            'email': 'ana@example.com',
        }
        duplicados = (
            'Este NIF já se encontra registado.',
            'Este número de telemóvel já se encontra registado.',
            'Este email já se encontra associado a outro cliente.',
        )

        for mensagem in duplicados:
            with self.subTest(mensagem=mensagem):
                inserir_cliente.side_effect = ValueError(mensagem)
                response = self.client.post('/clientes/', data)

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'role="alertdialog"', html=False)
                self.assertContains(response, 'class="modal-overlay active"', html=False)
                self.assertContains(response, mensagem)

        self.assertEqual(inserir_cliente.call_count, len(duplicados))
        listar_clientes.assert_called()

    @patch('autogest_app.views.basededados.listar_clientes', return_value=[])
    def test_erros_de_validacao_de_cliente_abrem_modal_com_label(self, listar_clientes):
        response = self.client.post('/clientes/', {
            'nome': 'Ana Silva',
            'nif': '123456780',
            'telemovel': '912345678',
            'email': 'ana@example.com',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'NIF:')
        self.assertContains(response, 'class="modal-overlay active"', html=False)
        listar_clientes.assert_called_once()

    @patch('autogest_app.basededados.get_pg_connection')
    def test_verifica_duplicado_de_email_antes_de_inserir(self, get_connection):
        conn = get_connection.return_value
        cursor = conn.cursor.return_value
        cursor.fetchone.side_effect = [(False,), (False,), (True,)]

        with self.assertRaisesRegex(ValueError, 'email já se encontra'):
            basededados.inserir_cliente('Ana Silva', '245870291', '912345678', 'ANA@example.com')

        executed_sql = [call.args[0] for call in cursor.execute.call_args_list]
        self.assertEqual(len(executed_sql), 3)
        self.assertTrue(all('INSERT INTO cliente' not in sql for sql in executed_sql))
        conn.rollback.assert_called_once()
        cursor.close.assert_called_once()
        conn.close.assert_called_once()


class WorkshopAndTuningDisplayTests(SimpleTestCase):
    @patch('autogest_app.views.basededados.listar_servicos', return_value=[
        (8, 100000, 'Revisão', 'Agendado', 3, 45, 'Revisão periódica'),
    ])
    def test_oficina_mostra_servicos_demo_e_id_cliente_registado(self, listar_servicos):
        response = self.client.get('/servicos/registados/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cliente #45')
        self.assertContains(response, 'Ford Focus 1.5 TDCi')
        self.assertContains(response, 'D-202')
        self.assertContains(response, 'Revisão periódica')
        self.assertNotContains(response, 'Exemplos de serviços registados')
        listar_servicos.assert_called_once()

    @patch('autogest_app.views.basededados.listar_servicos', return_value=[])
    @patch('autogest_app.views.basededados.listar_servicos_concluidos_ultimo_mes', return_value=[])
    def test_oficina_mostra_registo_e_resumos_com_links_para_listas(self, listar_concluidos, listar_servicos):
        response = self.client.get('/servicos/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '/servicos/registados/')
        self.assertContains(response, '/servicos/historico/')
        self.assertContains(response, 'Serviços registados')
        self.assertContains(response, 'Histórico de serviços concluídos')
        self.assertContains(response, 'servicoForm')
        listar_servicos.assert_called_once()
        listar_concluidos.assert_called_once()

    @patch('autogest_app.views.basededados.listar_servicos', return_value=[])
    @patch('autogest_app.views.basededados.listar_servicos_concluidos_ultimo_mes', return_value=[])
    def test_oficina_tuning_abre_dialogo_personalizado_sem_confirm_nativo(self, listar_concluidos, listar_servicos):
        response = self.client.get('/servicos/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="tuningRedirectModal"', html=False)
        self.assertContains(response, 'Preencher ficha tuning')
        self.assertNotContains(response, 'window.confirm')
        listar_servicos.assert_called_once()
        listar_concluidos.assert_called_once()

    @patch('autogest_app.views.basededados.inserir_servico')
    def test_registo_de_servico_na_pagina_oficina(self, inserir_servico):
        response = self.client.post('/servicos/', data={
            'id_cliente': '12',
            'id_veiculo': '3',
            'km_registo': '96500',
            'tipo_servico': 'Revisão',
            'descricao_pedido': 'Revisão periódica',
            'estado_servico': 'Agendado',
        })

        self.assertRedirects(response, '/servicos/')
        inserir_servico.assert_called_once_with(
            12, 3, 96500, 'Revisão', 'Revisão periódica', 'Agendado',
        )

    @patch('autogest_app.views.basededados.listar_servicos', return_value=[
        (9, 127540, 'Reparação', 'Concluído', 8, 19, 'Radiador e catalisador substituídos'),
        (8, 100000, 'Revisão', 'Agendado', 3, 45, 'Revisão periódica'),
    ])
    def test_historico_mostra_so_servicos_concluidos(self, listar_servicos):
        response = self.client.get('/servicos/historico/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Radiador e catalisador substituídos')
        self.assertContains(response, 'D-102')
        self.assertNotContains(response, 'Revisão periódica')
        listar_servicos.assert_called_once()

    @patch('autogest_app.views.basededados.listar_componentes', return_value=[])
    def test_stock_demo_aparece_dentro_da_listagem_do_inventario(self, listar_componentes):
        response = self.client.get('/componentes/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Inventário Atual')
        self.assertContains(response, 'DEMO-OL-530')
        self.assertContains(response, 'Kit de embraiagem')
        self.assertNotContains(response, 'Stock base recomendado')
        listar_componentes.assert_called_once()

    def test_galeria_tuning_mostra_as_imagens_e_apenas_a_acao_de_registo(self):
        response = self.client.get('/tuning/')

        self.assertEqual(response.status_code, 200)
        for image in (
            'patrol-antes.png',
            'patrol-depois.png',
            'yaris-antes.png',
            'yaris-depois.png',
            'gtr-antes.png',
            'gtr-depois.png',
        ):
            self.assertContains(response, image)
        self.assertContains(response, 'Registar projeto')
        self.assertContains(response, '/tuning/pedido/')
        self.assertNotContains(response, 'Pedidos de tuning em análise')
        self.assertContains(response, 'object-fit: cover')
        self.assertContains(response, '<h3>Antes</h3>', html=True)
        self.assertContains(response, '<h3>Depois</h3>', html=True)
        self.assertEqual(response.content.count(b'<span class="gallery-label">'), 0)
        self.assertContains(response, 'gallery-project')
        self.assertContains(response, 'Transformações')

    def test_formulario_pedido_nao_permita_editar_decisao_da_equipa(self):
        form = TuningRequestForm(data={
            'id_cliente': '12',
            'id_veiculo': '3',
            'tipo_projeto': 'Stage 1',
            'objetivo': 'Melhorar resposta do motor',
            'uso_previsto': 'Estrada',
            'alteracoes_desejadas': 'Reprogramação da centralina',
            'orcamento_estimado': '1500.00',
            'data_preferencia': '',
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn('status_pedido', form.fields)
        self.assertNotIn('observacoes_empregado', form.fields)

    @patch('autogest_app.views.basededados.inserir_projeto_tuning')
    def test_pedido_tuning_e_guardado_com_estado_pendente(self, inserir_projeto_tuning):
        response = self.client.post('/tuning/pedido/', data={
            'id_cliente': '12',
            'id_veiculo': '3',
            'tipo_projeto': 'Stage 1',
            'objetivo': 'Melhorar resposta do motor',
            'uso_previsto': 'Estrada',
            'alteracoes_desejadas': 'Reprogramação da centralina',
            'orcamento_estimado': '1500.00',
            'data_preferencia': '',
        })

        self.assertRedirects(response, '/tuning/?pedido=enviado')
        dados = inserir_projeto_tuning.call_args.args[0]
        self.assertEqual(dados['status_pedido'], 'Pendente')
        self.assertEqual(dados['id_cliente'], 12)
        self.assertEqual(dados['id_veiculo_ref'], 3)

    @patch('autogest_app.views.basededados.inserir_servico')
    def test_oficina_redireciona_projeto_tuning_para_formulario_dedicado(self, inserir_servico):
        response = self.client.post('/servicos/', data={
            'id_cliente': '12',
            'id_veiculo': '3',
            'km_registo': '96500',
            'tipo_servico': 'Projeto Tuning',
            'descricao_pedido': 'Quero propor alterações ao veículo',
            'estado_servico': 'Agendado',
        })

        self.assertRedirects(
            response,
            '/tuning/pedido/?id_cliente=12&id_veiculo=3',
            fetch_redirect_response=False,
        )
        inserir_servico.assert_not_called()

    def test_formulario_tuning_aproveita_cliente_e_veiculo_selecionados_na_oficina(self):
        response = self.client.get('/tuning/pedido/?id_cliente=12&id_veiculo=3')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="12"', html=False)
        self.assertContains(response, 'value="3"', html=False)

    def test_formulario_tuning_tem_fundo_personalizado_e_layout_responsivo(self):
        response = self.client.get('/tuning/pedido/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'tuning-request-page')
        self.assertContains(response, 'gtr-depois.png')
        self.assertContains(response, 'tuning-request-fields')
        self.assertContains(response, 'Enviar ideia para análise')


class HomepageImageTests(SimpleTestCase):
    def test_inicio_usa_imagem_de_oficina_na_primeira_foto_de_evento(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'inicio-oficina.png')
        self.assertContains(response, 'inicio-drift-publico.png')
        self.assertEqual(response.content.count(b'inicio-oficina.png'), 1)
