"""Validação reutilizável para os menus de terminal."""


def inteiro_valido(texto):
    """Explica e executa a rotina de inteiro valido, respeitando as regras e validações do sistema."""
    try:
        int(texto)
        return True
    except (ValueError, TypeError):
        return False


def ler_inteiro(mensagem, minimo=None, maximo=None, cancelar=None, padrao=None):
    """Repete entradas inválidas; cancelar retorna None (inclusive em submenus)."""
    while True:
        texto = input(mensagem).strip()
        if cancelar is not None and texto.casefold() == cancelar.casefold():
            return None
        if not texto and padrao is not None:
            return padrao
        try:
            valor = int(texto)
        except ValueError:
            print('[ERRO] Digite um número inteiro válido.')
            continue
        if (minimo is not None and valor < minimo) or (maximo is not None and valor > maximo):
            print(f'[ERRO] Valor fora do intervalo permitido ({minimo if minimo is not None else "sem mínimo"} a {maximo if maximo is not None else "sem máximo"}).')
            continue
        return valor


def escolher_indice(total, mensagem='Opção (0 para voltar): '):
    """Explica e executa a rotina de escolher indice, respeitando as regras e validações do sistema."""
    if total <= 0:
        return None
    valor = ler_inteiro(mensagem, 0, total)
    return valor - 1 if valor else None
