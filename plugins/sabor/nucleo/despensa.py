"""Lê a planilha da Dona Maria e cruza as duas abas."""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from .erros import ErroDeUso
from .precos import centavos
from .texto import normalizar, palavras
from .unidades import medir, numero
from .xlsx import ler_abas

_QUALIFICADORES = {
    "fresco", "fresca", "picado", "picada", "ralado", "ralada", "fatiado", "fatiada", "maduro", "madura",
    "grande", "medio", "media", "pequeno", "pequena", "inteiro", "inteira", "refinado", "refinada", "cozido",
    "cozida", "cru", "crua", "sem", "sal", "pele", "osso", "desossado", "sache", "cubo", "dente", "temperatura",
    "ambiente", "derretida", "gelado", "gelada", "branca", "roxa", "amarela", "extra", "comum",
}


@dataclass(frozen=True)
class ItemComprado:
    nome: str
    estoque: Decimal
    base: str
    custo_unitario: Decimal
    preco_pago: Decimal
    rotulo: str


def ler_planilha(caminho: str | Path) -> list[ItemComprado]:
    arquivo = Path(caminho).expanduser()
    if not arquivo.is_file():
        raise ErroDeUso(f"Não achei a planilha em {arquivo}.")
    if arquivo.suffix.lower() != ".xlsx":
        raise ErroDeUso("A despensa precisa ser um arquivo .xlsx.")
    try:
        abas = ler_abas(arquivo)
    except (BadZipFile, KeyError, ParseError):
        raise ErroDeUso("Não consegui abrir a planilha. Ela precisa ser um .xlsx salvo pelo Excel.") from None
    faltam = {"Despensa", "Precos"} - set(abas)
    if faltam:
        raise ErroDeUso(f"Falta na planilha a aba: {', '.join(sorted(faltam))}.")
    estoque = _linhas(abas["Despensa"], 3)
    precos = {normalizar(l[0]): l for l in _linhas(abas["Precos"], 4)}

    itens, problemas = [], []
    for nome, qtd, unidade in estoque:
        linha = precos.get(normalizar(nome))
        if linha is None:
            problemas.append(f"{nome}: sem preço na aba Precos")
            continue
        try:
            tem, comprou, pago = medir(qtd, unidade), medir(linha[1], linha[2]), centavos(numero(linha[3]))
        except ErroDeUso as e:
            problemas.append(f"{nome}: {e.mensagem}")
            continue
        if tem.base != comprou.base:
            problemas.append(f"{nome}: as abas usam unidades diferentes ({unidade} e {linha[2]})")
            continue
        itens.append(ItemComprado(str(nome).strip(), tem.quantidade, tem.base,
                                  pago / comprou.quantidade, pago, f"{qtd} {unidade}"))
    if problemas:
        raise ErroDeUso("A planilha tem linhas que preciso confirmar com a Dona Maria.", problemas=problemas)
    return itens


def _linhas(aba, colunas: int) -> list[tuple]:
    return [tuple((l + [None] * colunas)[:colunas]) for l in aba[1:] if l and l[0]]


def achar(nome: str, conhecidos: list[str]) -> str | None:
    """Casa o nome da receita com o da despensa. Devolve None se ela não tem; erro se for ambíguo."""
    alvo = normalizar(nome)
    for c in conhecidos:
        if normalizar(c) == alvo:
            return c
    pedido = palavras(nome)
    if not pedido:
        raise ErroDeUso("Ingrediente sem nome.")
    candidatos = [c for c in conhecidos if pedido <= palavras(c)]
    if len(candidatos) > 1:
        raise ErroDeUso(f"'{nome}' pode ser mais de um item da despensa. Diga qual.", opcoes=candidatos)
    if candidatos:
        return candidatos[0]
    sem_qualificador = pedido - _QUALIFICADORES
    if sem_qualificador and sem_qualificador != pedido:
        return achar(" ".join(sorted(sem_qualificador)), conhecidos)
    return None
