"""Confere se a Dona Maria disse mesmo o que o modelo cita.

O trecho precisa existir numa mensagem dela. Para valer como um sim, a frase inteira em volta do trecho
também conta: citar "quero esse" de "não quero esse" não passa.
"""

import re

from .texto import normalizar

_FRASE = re.compile(r"(?:[^.,;!?\n]|(?<=\d)[.,](?=\d))+([.,;!?\n]*)")
_NEGACAO = {"nao", "nunca", "nem", "sem", "nenhum", "nenhuma", "n"}
_DUVIDA = re.compile(r"\b(talvez|acho|sera|mais ou menos|depois eu|vou pensar|quem sabe)\b")


def frase_em_volta(fala: str, trecho: str) -> str | None:
    """Devolve as frases da fala que contêm o trecho, ou None se ela não disse isso."""
    alvo = normalizar(trecho).split()
    frases = [(normalizar(m.group()).split(), m.group().strip()) for m in _FRASE.finditer(fala)]
    lugares = [(p, i) for i, (ps, _) in enumerate(frases) for p in ps]
    for inicio in range(len(lugares) - len(alvo) + 1) if alvo else ():
        janela = lugares[inicio:inicio + len(alvo)]
        if [p for p, _ in janela] == alvo:
            return " ".join(texto for _, texto in frases[janela[0][1]:janela[-1][1] + 1])
    return None


def motivo_para_nao_valer_como_sim(frase: str) -> str | None:
    texto = normalizar(frase)
    if set(texto.split()) & _NEGACAO:
        return "tem uma negação"
    if _DUVIDA.search(texto):
        return "mostra dúvida"
    if "?" in frase:
        return "é uma pergunta"
    return None
