"""Indicadores consolidados das campanhas do Projeto Realitas.

Os CSVs atuais guardam o estado dos agentes, não um histórico de eventos.
Por isso, SAN perdida é calculada como SAN máxima menos SAN atual e deve ser
interpretada como diferença acumulada desde a criação/última edição da ficha.
"""
import re
import pandas as pd
from persistencia import (
    ARQUIVO_PERSONAGENS, ARQUIVO_CAMPANHA_AGENTES,
    ARQUIVO_RITUAIS_AGENTE, ARQUIVO_RITUAIS, ARQUIVO_INVENTARIO,
    ARQUIVO_ITENS, carregar_tabela,
)


def _numero(valor, padrao=0):
    """Converte valores numéricos vindos dos CSVs sem interromper os relatórios."""
    convertido = pd.to_numeric(pd.Series([valor]), errors="coerce").iloc[0]
    return padrao if pd.isna(convertido) else float(convertido)


def _dano_medio(expressao):
    """Estima a média de expressões de dano como 2d6+3; ignora textos sem dados."""
    if not isinstance(expressao, str):
        return None
    encontrados = re.findall(r'(\d+)\s*d\s*(\d+)(?:\s*\+\s*(\d+))?', expressao.lower())
    medias = [int(q) * (int(lados) + 1) / 2 + int(bonus or 0)
              for q, lados, bonus in encontrados]
    return max(medias) if medias else None


def gerar_estatisticas(id_campanha):
    """Retorna indicadores da campanha sem alterar os arquivos persistidos."""
    vinculados = carregar_tabela(ARQUIVO_CAMPANHA_AGENTES)
    personagens = carregar_tabela(ARQUIVO_PERSONAGENS)
    if vinculados.empty or personagens.empty:
        agentes = personagens.iloc[0:0].copy()
    else:
        ids = vinculados.loc[
            pd.to_numeric(vinculados['id_campanha'], errors='coerce') == int(id_campanha),
            'id_personagem'
        ]
        agentes = personagens[pd.to_numeric(personagens['id'], errors='coerce').isin(
            pd.to_numeric(ids, errors='coerce'))].copy()

    nex = pd.to_numeric(agentes.get('NEX', pd.Series(dtype=float)), errors='coerce').dropna()
    san_max = pd.to_numeric(agentes.get('sanMAX', pd.Series(dtype=float)), errors='coerce').fillna(0)
    san_atual = pd.to_numeric(agentes.get('sanATUAL', pd.Series(dtype=float)), errors='coerce').fillna(0)
    rituais_agente = carregar_tabela(ARQUIVO_RITUAIS_AGENTE)
    rituais = carregar_tabela(ARQUIVO_RITUAIS)
    if not rituais_agente.empty and not agentes.empty:
        rel = rituais_agente[pd.to_numeric(rituais_agente['id_personagem'], errors='coerce').isin(
            pd.to_numeric(agentes['id'], errors='coerce'))]
        contagem = rel.groupby('id_ritual').size().sort_values(ascending=False)
        nomes = rituais.set_index('id')['nome'].to_dict() if not rituais.empty else {}
        ritual_mais = [(nomes.get(int(i), f'Ritual #{i}'), int(q)) for i, q in contagem.items()]
    else:
        ritual_mais = []

    defesa = None
    if not agentes.empty and 'defesa' in agentes:
        defesas = pd.to_numeric(agentes['defesa'], errors='coerce').dropna()
        if not defesas.empty:
            idx = defesas.idxmax()
            defesa = {'agente': str(agentes.loc[idx, 'nome']), 'valor': float(defesas.loc[idx])}

    dano_lider = None
    if not agentes.empty:
        inv, itens = carregar_tabela(ARQUIVO_INVENTARIO), carregar_tabela(ARQUIVO_ITENS)
        if not inv.empty and not itens.empty:
            ids_agentes = set(pd.to_numeric(agentes['id'], errors='coerce').dropna().astype(int))
            inv = inv[pd.to_numeric(inv['id_personagem'], errors='coerce').isin(ids_agentes)]
            equipamento = inv.merge(itens[['id', 'nome', 'dano']], left_on='id_item', right_on='id', how='inner')
            if not equipamento.empty:
                equipamento['dano_medio'] = equipamento['dano'].apply(_dano_medio)
                equipamento = equipamento.dropna(subset=['dano_medio'])
                if not equipamento.empty:
                    melhor = equipamento.loc[equipamento['dano_medio'].idxmax()]
                    agente = agentes[pd.to_numeric(agentes['id'], errors='coerce') == int(melhor['id_personagem'])]
                    dano_lider = {'agente': str(agente.iloc[0]['nome']) if not agente.empty else '?',
                                  'arma': str(melhor['nome']), 'media': float(melhor['dano_medio'])}

    return {
        'quantidade_agentes': int(len(agentes)),
        'media_nex': float(nex.mean()) if not nex.empty else None,
        'san_atual': float(san_atual.sum()),
        'san_max': float(san_max.sum()),
        'san_diferenca': float((san_max - san_atual).clip(lower=0).sum()),
        'rituais_mais_usados': ritual_mais,
        'maior_defesa': defesa,
        'maior_dano_potencial': dano_lider,
    }


def exibir_estatisticas(id_campanha):
    """Apresenta no terminal os indicadores consolidados da campanha."""
    dados = gerar_estatisticas(id_campanha)
    print('\n=== ESTATÍSTICAS DA CAMPANHA ===')
    print(f"Agentes vinculados: {dados['quantidade_agentes']}")
    media = dados['media_nex']
    print(f"Média de NEX do grupo: {media:.1f}%" if media is not None else 'Média de NEX: sem dados')
    print(f"Sanidade atual do grupo: {dados['san_atual']:.0f}/{dados['san_max']:.0f}")
    print(f"Diferença entre SAN máxima e atual: {dados['san_diferenca']:.0f} (não representa histórico de perdas) ")
    if dados['rituais_mais_usados']:
        nome, qtd = dados['rituais_mais_usados'][0]
        print(f"Ritual mais recorrente nas fichas: {nome} ({qtd} agente(s))")
    else:
        print('Ritual mais recorrente: sem rituais associados')
    defesa = dados['maior_defesa']
    print(f"Maior defesa: {defesa['agente']} ({defesa['valor']:g})" if defesa else 'Maior defesa: sem dados')
    dano = dados['maior_dano_potencial']
    print(f"Maior dano médio estimado por arma: {dano['agente']} — {dano['arma']} ({dano['media']:.1f})" if dano else 'Dano potencial: sem armas com expressão de dano cadastrada')
    print('\nObservação: rituais associados indicam repertório aprendido, não frequência real de conjuração.')
    return dados
