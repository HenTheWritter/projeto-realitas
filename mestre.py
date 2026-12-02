"""Painel do mestre: recursos atuais persistidos na ficha original do agente."""
from campanhas import adicionar_agente_campanha, agentes_da_campanha, campanhas_do_usuario, obter_campanha
from entradas import escolher_indice, ler_inteiro
from persistencia import ARQUIVO_PERSONAGENS, carregar_tabela, salvar_tabela

RECURSOS = {'PV': ('pvATUAL', 'pvMAX'), 'SAN': ('sanATUAL', 'sanMAX'), 'PE': ('peATUAL', 'peMAX')}


def exigir_mestre(id_campanha, usuario):
    """Explica e executa a rotina de exigir mestre, respeitando as regras e validações do sistema."""
    camp = obter_campanha(id_campanha)
    if not usuario or not camp or int(camp['id_mestre']) != int(usuario['id']):
        raise PermissionError('Apenas o mestre desta campanha pode acessar esta função.')
    return camp


def texto_recursos(agente):
    """Explica e executa a rotina de texto recursos, respeitando as regras e validações do sistema."""
    return ' | '.join(f'{nome} {int(agente[atual])}/{int(agente[maximo])}'
                      for nome, (atual, maximo) in RECURSOS.items())


def calcular_novo_recurso(atual, maximo, modo, valor):
    """Explica e executa a rotina de calcular novo recurso, respeitando as regras e validações do sistema."""
    if type(valor) is not int or modo not in ('definir', 'ajustar'):
        raise ValueError('Alteração inválida.')
    novo = valor if modo == 'definir' else atual + valor
    if not 0 <= novo <= maximo:
        raise ValueError(f'O resultado deve ficar entre 0 e {maximo}.')
    return novo


def alterar_recurso(id_campanha, usuario, id_agente, recurso, modo, valor):
    """Autoriza e valida novamente antes de cada gravação; não altera máximos."""
    exigir_mestre(id_campanha, usuario)
    agentes = agentes_da_campanha(id_campanha)
    if agentes.empty or int(id_agente) not in agentes['id'].astype(int).values:
        raise ValueError('O agente não está vinculado a esta campanha.')
    if recurso not in RECURSOS:
        raise ValueError('Recurso inválido.')
    df = carregar_tabela(ARQUIVO_PERSONAGENS)
    if df.empty:
        raise ValueError('Não há agentes cadastrados.')
    mask = df['id'].astype(int) == int(id_agente)
    if not mask.any():
        raise ValueError('Agente não encontrado.')
    atual_col, max_col = RECURSOS[recurso]
    agente = df.loc[mask].iloc[0]
    atual, maximo = int(agente[atual_col]), int(agente[max_col])
    novo = calcular_novo_recurso(atual, maximo, modo, valor)
    df.loc[mask, atual_col] = novo
    if not salvar_tabela(df, ARQUIVO_PERSONAGENS):
        raise OSError('Não foi possível salvar a alteração.')
    return atual, novo, maximo


def editar_recursos_agente(id_campanha, usuario, id_agente):
    """Explica e executa a rotina de editar recursos agente, respeitando as regras e validações do sistema."""
    while True:
        exigir_mestre(id_campanha, usuario)
        agentes = agentes_da_campanha(id_campanha)
        linha = agentes[agentes['id'].astype(int) == int(id_agente)] if not agentes.empty else agentes
        if linha.empty:
            print('[AVISO] Agente não está mais na campanha.')
            return
        a = linha.iloc[0]
        print(f"\n--- {a['nome']} | {texto_recursos(a)} ---")
        print('[1] PV  [2] SAN  [3] PE  [0] Voltar')
        idx = escolher_indice(3)
        if idx is None:
            return
        recurso = list(RECURSOS)[idx]
        print('[1] Definir valor atual  [2] Somar/subtrair  [0] Cancelar')
        modo_idx = escolher_indice(2)
        if modo_idx is None:
            continue
        atual_col, max_col = RECURSOS[recurso]
        atual, maximo = int(a[atual_col]), int(a[max_col])
        if modo_idx == 0:
            valor = ler_inteiro('Novo valor (V para cancelar): ', 0, maximo, cancelar='v')
            modo = 'definir'
        else:
            valor = ler_inteiro('Alteração (+ cura/recupera, - reduz; V cancela): ', -atual, maximo - atual, cancelar='v')
            modo = 'ajustar'
        if valor is None:
            continue
        try:
            antes, depois, limite = alterar_recurso(id_campanha, usuario, id_agente, recurso, modo, valor)
            print(f'[OK] {recurso}: {antes} -> {depois}/{limite}. Alteração salva.')
        except (ValueError, PermissionError, OSError) as exc:
            print(f'[ERRO] {exc}')


def menu_status(id_campanha, usuario):
    """Explica e executa a rotina de menu status, respeitando as regras e validações do sistema."""
    while True:
        camp = exigir_mestre(id_campanha, usuario)
        agentes = agentes_da_campanha(id_campanha)
        print(f"\n--- STATUS DA MESA | {camp['nome']} ---")
        if agentes.empty:
            print('Nenhum agente vinculado. Use a opção 3 do Painel do Mestre para adicionar agentes.')
            return
        for i, a in agentes.iterrows():
            print(f"[{i + 1}] {a['nome']} ({a['jogador']}) | {texto_recursos(a)}")
        print('[0] Voltar')
        idx = escolher_indice(len(agentes), 'Agente para editar (0 para voltar): ')
        if idx is None:
            return
        editar_recursos_agente(id_campanha, usuario, int(agentes.iloc[idx]['id']))


def escolher_campanha_mestre(usuario):
    """Explica e executa a rotina de escolher campanha mestre, respeitando as regras e validações do sistema."""
    if not usuario:
        print('[ERRO] Faça login primeiro.')
        return None
    campanhas = campanhas_do_usuario(usuario['id'])
    if not campanhas.empty:
        campanhas = campanhas[campanhas['id_mestre'].astype(int) == int(usuario['id'])].reset_index(drop=True)
    if campanhas.empty:
        print('[AVISO] Você não mestra nenhuma campanha. Crie uma no menu Campanhas.')
        return None
    print('\n--- SUAS CAMPANHAS COMO MESTRE ---')
    for i, c in campanhas.iterrows():
        print(f"[{i + 1}] {c['nome']}")
    idx = escolher_indice(len(campanhas))
    return None if idx is None else int(campanhas.iloc[idx]['id'])


def menu_mestre(usuario, id_campanha=None):
    """Explica e executa a rotina de menu mestre, respeitando as regras e validações do sistema."""
    from combate import menu_combate
    if id_campanha is None:
        id_campanha = escolher_campanha_mestre(usuario)
    if id_campanha is None:
        return
    while True:
        try:
            camp = exigir_mestre(id_campanha, usuario)
            print(f"\n=== PAINEL DO MESTRE | {camp['nome']} ===")
            print('[1] Status em tempo real (PV / SAN / PE)')
            print('[2] Gerenciador de combate e iniciativa')
            print('[3] Adicionar agentes à campanha')
            print('[0] Voltar')
            op = escolher_indice(3)
            if op is None:
                return
            if op == 0:
                menu_status(id_campanha, usuario)
            elif op == 1:
                menu_combate(id_campanha, usuario)
            else:
                adicionar_agente_campanha(camp, usuario)
        except PermissionError as exc:
            print(f'[ERRO] {exc}')
            return
