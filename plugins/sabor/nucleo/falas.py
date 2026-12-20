"""Confere se a Dona Maria disse mesmo o que o modelo cita.

O trecho precisa existir numa mensagem dela. Para valer como um sim, o que está em volta também conta:
citar "quero esse" de "não quero esse" ou de "quero esse, não" não passa. Na dúvida, recusa: o pior
resultado é o agente perguntar de novo.
"""

import re

from .texto import normalizar

_PEDACO = re.compile(r"(?:[^.,;!?\n]|(?<=\d)[.,](?=\d))+([.,;!?\n]*)")
_FRASE = re.compile(r"(?:[^.!?\n]|(?<=\d)\.(?=\d))+([.!?\n]*)")
_NEGACAO = {"nao", "nunca", "nem", "sem", "nenhum", "nenhuma", "n"}
_COMPLETA_NEGACAO = _NEGACAO | {"eu", "tenho", "tem", "sei", "da", "cabe", "faco", "funciona", "isso", "esse",
                                "ainda", "mais", "espera", "pera", "quero", "melhor", "viu", "ta", "certeza"}
_DUVIDA = re.compile(r"\b(talvez|acho|sera|mais ou menos|depois eu|vou pensar|quem sabe)\b")


def frase_em_volta(fala: str, trecho: str, frase_inteira: bool = False) -> str | None:
    """Devolve o que ela disse em volta do trecho, ou None se ela não disse isso."""
    alvo = normalizar(trecho).split()
    partes = [(normalizar(m.group()).split(), m.group().strip())
              for m in (_FRASE if frase_inteira else _PEDACO).finditer(fala)]
    partes = [p for p in partes if p[0]]
    lugares = [(p, i) for i, (ps, _) in enumerate(partes) for p in ps]
    for inicio in range(len(lugares) - len(alvo) + 1) if alvo else ():
        janela = lugares[inicio:inicio + len(alvo)]
        if [p for p, _ in janela] == alvo:
            primeiro, ultimo = janela[0][1], janela[-1][1]
            if ultimo + 1 < len(partes) and _so_nega(partes[ultimo + 1][0]):
                ultimo += 1
            return " ".join(texto for _, texto in partes[primeiro:ultimo + 1])
    return None


def _so_nega(palavras: list[str]) -> bool:
    return bool(set(palavras) & _NEGACAO) and set(palavras) <= _COMPLETA_NEGACAO


def motivo_para_nao_valer_como_sim(frase: str) -> str | None:
    texto = normalizar(frase)
    if set(texto.split()) & _NEGACAO:
        return "tem uma negação"
    if _DUVIDA.search(texto):
        return "mostra dúvida"
    if "?" in frase:
        return "é uma pergunta"
    return None
