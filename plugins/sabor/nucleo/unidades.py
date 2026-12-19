"""Toda quantidade vira grama, mililitro ou unidade antes de qualquer conta."""

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .erros import ErroDeUso
from .texto import normalizar

_SIMPLES = {
    "g": ("1", "g"), "grama": ("1", "g"), "gramas": ("1", "g"),
    "kg": ("1000", "g"), "quilo": ("1000", "g"), "quilos": ("1000", "g"),
    "ml": ("1", "ml"), "l": ("1000", "ml"), "litro": ("1000", "ml"), "litros": ("1000", "ml"),
    "un": ("1", "un"), "unidade": ("1", "un"), "unidades": ("1", "un"),
    "xicara": ("240", "ml"), "xicaras": ("240", "ml"), "copo": ("200", "ml"), "copos": ("200", "ml"),
    "colher de sopa": ("15", "ml"), "colheres de sopa": ("15", "ml"),
    "colher de cha": ("5", "ml"), "colheres de cha": ("5", "ml"),
}
_EMBALAGEM = re.compile(r"^(?:[a-z]+ )?(\d+(?:[.,]\d+)?) ?(kg|g|l|ml)$")


MAXIMO = Decimal(1_000_000)


@dataclass(frozen=True)
class Medida:
    quantidade: Decimal
    base: str


def numero(valor) -> Decimal:
    try:
        n = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        raise ErroDeUso(f"'{valor}' não é um número.") from None
    if not n.is_finite() or abs(n) > MAXIMO:
        raise ErroDeUso(f"'{valor}' não é um valor possível aqui.")
    return round(n, 6)


def medir(quantidade, unidade: str) -> Medida:
    n = numero(quantidade)
    if n <= 0:
        raise ErroDeUso("A quantidade precisa ser maior que zero. Para 'a gosto', estime em gramas.")
    chave = normalizar(str(unidade).replace(",", "."))
    if chave in _SIMPLES:
        fator, base = _SIMPLES[chave]
        return Medida(n * Decimal(fator), base)
    bruto = re.sub(r"\s+", " ", str(unidade).strip().lower())
    achado = _EMBALAGEM.match(bruto)
    if achado:
        conteudo = medir(achado.group(1), achado.group(2))
        return Medida(n * conteudo.quantidade, conteudo.base)
    raise ErroDeUso(
        f"Não conheço a unidade '{unidade}'. Use g, kg, ml, L, un, xícara, colher de sopa ou colher de chá."
    )
