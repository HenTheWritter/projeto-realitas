import contextlib
import io
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd
import main
from campanhas import agentes_disponiveis_campanha, agentes_da_campanha, vincular_agente_campanha, menu_campanha
from combate import Combate, bonus_criatura, criar_participante, ordenar_iniciativa, rolar_iniciativa
from entradas import escolher_indice, ler_inteiro
from mestre import alterar_recurso, menu_mestre, calcular_novo_recurso
from persistencia import carregar_tabela, salvar_tabela, salvar_sessao
from estatisticas import gerar_estatisticas

ROOT = Path(__file__).resolve().parents[1]


class TestRealitas(unittest.TestCase):
    def setUp(self):
        """Verifica o comportamento de setUp no contexto do projeto."""
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        for p in ROOT.glob('*.csv'):
            shutil.copy(p, self.tmp.name)
        os.chdir(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir, self.cwd)
        self.mestre = {'id': 2, 'nome': 'Mestre teste'}
        self.jogador = {'id': 3, 'nome': 'Jogador teste'}
        salvar_tabela(pd.DataFrame([{'id': 1, 'id_campanha': 1, 'id_usuario': 3}]), 'campanha_membros.csv')
        salvar_tabela(pd.DataFrame([{'id': 1, 'id_campanha': 1, 'id_personagem': 1}]), 'campanha_agentes.csv')

    def ficha(self, id=1):
        """Verifica o comportamento de ficha no contexto do projeto."""
        return carregar_tabela('personagens.csv').set_index('id').loc[id]

    def interagir(self, func, entradas):
        """Verifica o comportamento de interagir no contexto do projeto."""
        output = io.StringIO()
        with patch('builtins.input', side_effect=entradas), contextlib.redirect_stdout(output):
            func()
        return output.getvalue()

    def test_mestre_vincula_proprio_e_de_jogador(self):
        """Verifica o comportamento de test mestre vincula proprio e de jogador no contexto do projeto."""
        salvar_tabela(pd.DataFrame(columns=['id','id_campanha','id_personagem']), 'campanha_agentes.csv')
        self.assertEqual(set(agentes_disponiveis_campanha(1, self.mestre)['id']), {1, 2})
        out = self.interagir(lambda: menu_mestre(self.mestre, 1), ['3','abc','9','1','1','1','0','0'])
        self.assertIn('Ykaro Rickdate', out)
        self.assertIn('Gelly Gelado', out)
        self.assertIn('STATUS DA MESA', out)
        self.assertEqual(set(agentes_da_campanha(1)['id']), {1, 2})
        self.assertEqual(self.ficha(1)['id_usuario'], 3)
        self.assertEqual(self.ficha(2)['id_usuario'], 2)
        alterar_recurso(1, self.mestre, 2, 'PV', 'ajustar', -1)
        self.assertEqual(self.ficha(2)['pvATUAL'], 39)

    def test_vinculo_duplicado_e_permissoes(self):
        """Verifica o comportamento de test vinculo duplicado e permissoes no contexto do projeto."""
        with self.assertRaises(ValueError):
            vincular_agente_campanha(1, self.mestre, 1)
        with self.assertRaises(PermissionError):
            vincular_agente_campanha(1, self.jogador, 2)
        with self.assertRaises(PermissionError):
            vincular_agente_campanha(1, {'id': 4}, 2)
        with self.assertRaises(ValueError):
            vincular_agente_campanha(1, self.mestre, 999)
        self.assertEqual(len(carregar_tabela('campanha_agentes.csv')), 1)

    def test_mestre_nao_vincula_agente_de_nao_membro(self):
        """Verifica o comportamento de test mestre nao vincula agente de nao membro no contexto do projeto."""
        fichas = carregar_tabela('personagens.csv')
        outra = fichas.iloc[0].copy(); outra['id'] = 3; outra['id_usuario'] = 4
        salvar_tabela(pd.concat([fichas, outra.to_frame().T], ignore_index=True), 'personagens.csv')
        self.assertNotIn(3, agentes_disponiveis_campanha(1, self.mestre)['id'].tolist())
        with self.assertRaises(PermissionError):
            vincular_agente_campanha(1, self.mestre, 3)

    def test_menu_campanha_adiciona_e_combate(self):
        """Verifica o comportamento de test menu campanha adiciona e combate no contexto do projeto."""
        out = self.interagir(lambda: menu_campanha(1, self.mestre, lambda a: None), ['8','1','0'])
        self.assertIn('Ykaro Rickdate', out)
        self.assertEqual(set(agentes_da_campanha(1)['id']), {1, 2})
        with patch('combate.random.randint', return_value=10):
            out = self.interagir(lambda: menu_mestre(self.mestre, 1), ['2','0','0','S','0'])
        self.assertIn('Ykaro Rickdate', out)
        self.assertIn('Gelly Gelado', out)

    def test_pv_persistido(self):
        """Verifica o comportamento de test pv persistido no contexto do projeto."""
        antes = self.ficha()
        self.assertEqual(alterar_recurso(1, self.mestre, 1, 'PV', 'ajustar', -10), (63, 53, 63))
        depois = self.ficha()
        self.assertEqual(depois['pvATUAL'], 53)
        self.assertEqual(depois['pvMAX'], antes['pvMAX'])
        self.assertEqual(depois['sanATUAL'], antes['sanATUAL'])

    def test_san_pe(self):
        """Verifica o comportamento de test san pe no contexto do projeto."""
        alterar_recurso(1, self.mestre, 1, 'SAN', 'definir', 0)
        alterar_recurso(1, self.mestre, 1, 'PE', 'ajustar', -7)
        self.assertEqual(self.ficha()['sanATUAL'], 0)
        self.assertEqual(self.ficha()['peATUAL'], 43)

    def test_limites(self):
        """Verifica o comportamento de test limites no contexto do projeto."""
        for valor in (-1, 64, 2.5):
            with self.assertRaises(ValueError):
                alterar_recurso(1, self.mestre, 1, 'PV', 'definir', valor)
        self.assertEqual(self.ficha()['pvATUAL'], 63)
        self.assertEqual(calcular_novo_recurso(5, 10, 'ajustar', 5), 10)

    def test_permissao(self):
        """Verifica o comportamento de test permissao no contexto do projeto."""
        with self.assertRaises(PermissionError):
            alterar_recurso(1, self.jogador, 1, 'PV', 'definir', 1)
        self.assertIn('Apenas o mestre', self.interagir(lambda: menu_mestre(self.jogador, 1), []))

    def test_agente_fora_da_campanha(self):
        """Verifica o comportamento de test agente fora da campanha no contexto do projeto."""
        with self.assertRaises(ValueError):
            alterar_recurso(1, self.mestre, 2, 'PV', 'definir', 1)
        self.assertEqual(self.ficha(2)['pvATUAL'], 40)

    def test_iniciativa_dados(self):
        """Verifica o comportamento de test iniciativa dados no contexto do projeto."""
        valores = iter([5, 17, 9])
        self.assertEqual(rolar_iniciativa(3, 5, lambda a,b: next(valores)), ([5, 17, 9], 22))
        self.assertEqual(rolar_iniciativa(0, 0, lambda a,b: 8), ([8], 8))

    def test_bonus_criatura(self):
        """Verifica o comportamento de test bonus criatura no contexto do projeto."""
        self.assertEqual(bonus_criatura({'pericias': 'Luta +10, Iniciativa +5'}), 5)
        self.assertEqual(bonus_criatura({'pericias': 'Luta +10'}), 0)
        self.assertEqual(bonus_criatura({'iniciativa': 10}), 10)

    def test_ordem_empate_rodadas(self):
        """Verifica o comportamento de test ordem empate rodadas no contexto do projeto."""
        ficha = carregar_tabela('ameacas.csv').iloc[0].to_dict()
        a, b, c = [criar_participante(ficha, 'Criatura', nome) for nome in ('A','B','C')]
        a.iniciativa, b.iniciativa, c.iniciativa = 15, 20, 20
        b.agi, c.agi = 1, 3
        self.assertEqual([p.nome for p in ordenar_iniciativa([a,b,c])], ['C','B','A'])
        combate = Combate([a,b,c]); combate.avancar(); combate.avancar(); combate.avancar()
        self.assertEqual((combate.rodada, combate.turno), (2,0))
        a.pv -= 10
        self.assertEqual(b.pv, b.pv_max)

    def test_entradas_invalidas(self):
        """Verifica o comportamento de test entradas invalidas no contexto do projeto."""
        with patch('builtins.input', side_effect=['abc', '²', '9', '-1', '2']), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(escolher_indice(3), 1)
        with patch('builtins.input', side_effect=['nan', 'v']), contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(ler_inteiro('valor', 0, 10, cancelar='v'))

    def test_painel_fluxo(self):
        """Verifica o comportamento de test painel fluxo no contexto do projeto."""
        out = self.interagir(lambda: menu_mestre(self.mestre, 1), ['1','1','1','2','xyz','-5','0','0','0'])
        self.assertIn('Alteração salva', out)
        self.assertEqual(self.ficha()['pvATUAL'], 58)

    def test_combate_fluxo(self):
        # Um agente + duas criaturas iguais, avança turno e edita o PV de uma criatura.
        """Verifica o comportamento de test combate fluxo no contexto do projeto."""
        with patch('combate.random.randint', return_value=10):
            out = self.interagir(lambda: menu_mestre(self.mestre, 1), ['2','1','2','0','0','1','2','2','1','12','0','S','0'])
        self.assertIn('3]', out)
        self.assertIn('Cultista Fanático #1', out)
        self.assertIn('Cultista Fanático #2', out)
        self.assertIn('TURNO 2', out)
        self.assertIn('PV 12/30', out)
        self.assertIn('Combate encerrado', out)
        self.assertEqual(carregar_tabela('ameacas.csv').iloc[0]['PV'], 30)

    def test_menu_integrado(self):
        """Verifica o comportamento de test menu integrado no contexto do projeto."""
        salvar_sessao(2)
        out = self.interagir(main.menu, ['x','4','1','2','0','0','0','5','1','0','0'])
        self.assertIn('Opção inválida', out)
        self.assertIn('CATÁLOGO DE RITUAIS', out)
        self.assertIn('PAINEL DO MESTRE', out)


    def test_integracao_fluxo_agente_campanha_status_rolagem_estatisticas(self):
        """Valida o fluxo integrado de cadastro, vínculo, alteração, rolagem e análise."""
        # Cria um novo agente na persistência, com os campos necessários à campanha.
        agentes = carregar_tabela('personagens.csv')
        novo = agentes.iloc[0].copy()
        novo['id'] = 99
        novo['id_usuario'] = 2  # usuário mestre da campanha de teste
        novo['nome'] = 'Agente Integração'
        novo['NEX'] = 25
        novo['sanMAX'] = 30
        novo['sanATUAL'] = 30
        novo['defesa'] = 18
        salvar_tabela(pd.concat([agentes, novo.to_frame().T], ignore_index=True), 'personagens.csv')

        # Vincula o agente à campanha existente e altera SAN pelo painel do mestre.
        vincular_agente_campanha(1, self.mestre, 99)
        self.assertEqual(alterar_recurso(1, self.mestre, 99, 'SAN', 'ajustar', -5), (30, 25, 30))

        # Executa uma rolagem real da mecânica de dados com aleatoriedade controlada.
        with patch('main.random.randint', side_effect=[7, 19]):
            self.assertEqual(main.rolar_dado(20, 2), [7, 19])

        relatorio = gerar_estatisticas(1)
        self.assertGreaterEqual(relatorio['quantidade_agentes'], 1)
        self.assertIsNotNone(relatorio['media_nex'])
        self.assertGreaterEqual(relatorio['san_diferenca'], 5)
        self.assertEqual(relatorio['maior_defesa']['agente'], 'Agente Integração')

    def test_campanha_vazia(self):
        """Verifica o comportamento de test campanha vazia no contexto do projeto."""
        salvar_tabela(pd.DataFrame(columns=['id','id_campanha','id_personagem']), 'campanha_agentes.csv')
        out = self.interagir(lambda: menu_mestre(self.mestre, 1), ['1','2','0','0'])
        self.assertIn('Nenhum agente vinculado', out)
        self.assertIn('Nenhum participante selecionado', out)


if __name__ == '__main__':
    unittest.main()
