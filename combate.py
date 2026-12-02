"""Combate local no terminal. Agentes vêm da campanha; criaturas são instâncias temporárias."""
import random
import re
from dataclasses import dataclass
from ameacas import carregar_ameacas, listar_ameacas, exibir_ameaca
from campanhas import agentes_da_campanha
from entradas import escolher_indice, ler_inteiro
from mestre import exigir_mestre, texto_recursos, editar_recursos_agente


def rolar_iniciativa(agi, bonus, randint=None):
    """Convenção original do projeto: max(1, AGI)d20, maior dado + bônus."""
    randint = randint or random.randint
    dados = [randint(1, 20) for _ in range(max(1, agi))]
    return dados, max(dados) + bonus


def bonus_criatura(criatura):
    # O CSV atual armazena perícias em texto. Também aceita coluna dedicada no futuro.
    """Explica e executa a rotina de bonus criatura, respeitando as regras e validações do sistema."""
    try:
        return int(criatura.get('iniciativa'))
    except (ValueError, TypeError, OverflowError):
        match = re.search(r'\biniciativa\s*([+-]\s*\d+)', str(criatura.get('pericias', '')), re.I)
        return int(match.group(1).replace(' ', '')) if match else 0


@dataclass
class Participante:
    nome: str
    tipo: str
    id_origem: int
    agi: int
    bonus: int
    dados: list
    iniciativa: int
    pv: int = 0
    pv_max: int = 0
    ficha: dict = None


def criar_participante(ficha, tipo, nome=None, bonus=None):
    """Explica e executa a rotina de criar participante, respeitando as regras e validações do sistema."""
    agi = int(ficha['AGI'])
    if bonus is None:
        bonus = int(ficha.get('iniciativa', 0)) if tipo == 'Agente' else bonus_criatura(ficha)
    dados, total = rolar_iniciativa(agi, bonus)
    pv_max = int(ficha['PV']) if tipo == 'Criatura' else int(ficha['pvMAX'])
    pv = pv_max if tipo == 'Criatura' else int(ficha['pvATUAL'])
    return Participante(nome or str(ficha['nome']), tipo, int(ficha['id']), agi, bonus, dados, total, pv, pv_max, dict(ficha))


def ordenar_iniciativa(participantes):
    # Empate: maior AGI, depois maior bônus; empate total preserva ordem de inclusão.
    """Explica e executa a rotina de ordenar iniciativa, respeitando as regras e validações do sistema."""
    return sorted(participantes, key=lambda p: (p.iniciativa, p.agi, p.bonus), reverse=True)


@dataclass
class Combate:
    participantes: list
    rodada: int = 1
    turno: int = 0

    def __post_init__(self):
        """Explica e executa a rotina de   post init  , respeitando as regras e validações do sistema."""
        if not self.participantes:
            raise ValueError('O combate precisa de pelo menos um participante.')
        self.participantes = ordenar_iniciativa(self.participantes)

    def avancar(self):
        """Explica e executa a rotina de avancar, respeitando as regras e validações do sistema."""
        self.turno += 1
        if self.turno == len(self.participantes):
            self.turno = 0
            self.rodada += 1


def mostrar_ordem(combate, id_campanha):
    """Explica e executa a rotina de mostrar ordem, respeitando as regras e validações do sistema."""
    agentes = {int(a['id']): a for _, a in agentes_da_campanha(id_campanha).iterrows()}
    print(f'\n=== COMBATE | RODADA {combate.rodada} | TURNO {combate.turno + 1} ===')
    for i, p in enumerate(combate.participantes):
        seta = '>>' if i == combate.turno else '  '
        if p.tipo == 'Agente':
            a = agentes.get(p.id_origem)
            status = texto_recursos(a) if a is not None else 'Agente não vinculado'
        else:
            status = f'PV {p.pv}/{p.pv_max}'
        print(f'{seta} [{i + 1}] {p.nome} ({p.tipo}) | Ini {p.iniciativa} = {p.dados} ({p.bonus:+d}) | {status}')


def selecionar_criaturas(participantes):
    """Explica e executa a rotina de selecionar criaturas, respeitando as regras e validações do sistema."""
    catalogo = carregar_ameacas()
    if catalogo.empty:
        print('[AVISO] Bestiário vazio. É possível iniciar apenas com agentes.')
        return
    contagem = {}
    while True:
        print('\n--- ADICIONAR CRIATURAS AO COMBATE ---')
        listar_ameacas(catalogo)
        print('[0] Concluir seleção')
        idx = escolher_indice(len(catalogo), 'Criatura: ')
        if idx is None:
            return
        ficha = catalogo.iloc[idx].to_dict()
        qtd = ler_inteiro('Quantidade (1 a 50; 0 cancela): ', 0, 50)
        if not qtd:
            continue
        bonus = ler_inteiro(f'Bônus de Iniciativa (ENTER = {bonus_criatura(ficha)}; V cancela): ', -100, 100, cancelar='v', padrao=bonus_criatura(ficha))
        if bonus is None:
            continue
        for _ in range(qtd):
            cid = int(ficha['id'])
            contagem[cid] = contagem.get(cid, 0) + 1
            participantes.append(criar_participante(ficha, 'Criatura', f"{ficha['nome']} #{contagem[cid]}", bonus))
        print(f"[OK] {qtd} criatura(s) adicionada(s).")


def editar_participante(combate, id_campanha, usuario):
    """Explica e executa a rotina de editar participante, respeitando as regras e validações do sistema."""
    idx = escolher_indice(len(combate.participantes), 'Participante (0 cancela): ')
    if idx is None:
        return
    p = combate.participantes[idx]
    if p.tipo == 'Agente':
        editar_recursos_agente(id_campanha, usuario, p.id_origem)
    else:
        print(f'{p.nome}: PV {p.pv}/{p.pv_max}')
        print('[1] Definir PV  [2] Somar/subtrair PV  [0] Cancelar')
        modo = escolher_indice(2)
        if modo is None:
            return
        if modo == 0:
            valor = ler_inteiro('Novo PV (V cancela): ', 0, p.pv_max, cancelar='v')
            if valor is not None:
                p.pv = valor
        else:
            valor = ler_inteiro('Alteração de PV (V cancela): ', -p.pv, p.pv_max - p.pv, cancelar='v')
            if valor is not None:
                p.pv += valor
        print(f'{p.nome}: PV {p.pv}/{p.pv_max}')


def menu_combate(id_campanha, usuario):
    """Explica e executa a rotina de menu combate, respeitando as regras e validações do sistema."""
    exigir_mestre(id_campanha, usuario)
    agentes = agentes_da_campanha(id_campanha)
    participantes = [criar_participante(a.to_dict(), 'Agente') for _, a in agentes.iterrows()]
    print(f'\n{len(participantes)} agente(s) da campanha incluído(s) automaticamente.')
    selecionar_criaturas(participantes)
    if not participantes:
        print('[AVISO] Nenhum participante selecionado.')
        return
    combate = Combate(participantes)
    print('Iniciativa: maior de max(1, AGI)d20 + bônus. Empates: AGI, bônus, ordem de inclusão.')
    while True:
        exigir_mestre(id_campanha, usuario)
        mostrar_ordem(combate, id_campanha)
        print('[1] Próximo turno  [2] Alterar recursos  [3] Ver ficha da criatura')
        print('[0] Encerrar combate')
        op = escolher_indice(3)
        if op is None:
            if input('Encerrar combate? PV de criaturas e ordem serão descartados (S/N): ').strip().upper() == 'S':
                print('[OK] Combate encerrado. Recursos dos agentes permanecem salvos.')
                return
        elif op == 0:
            combate.avancar()
        elif op == 1:
            editar_participante(combate, id_campanha, usuario)
        elif op == 2:
            idx = escolher_indice(len(combate.participantes), 'Participante (0 cancela): ')
            if idx is not None:
                p = combate.participantes[idx]
                if p.tipo == 'Criatura':
                    exibir_ameaca(p.ficha)
                else:
                    print('[AVISO] Use a ficha de agente no menu Campanhas.')
