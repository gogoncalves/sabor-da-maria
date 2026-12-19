"""Leitura mínima de .xlsx com a biblioteca padrão, para o agente instalar sem dependências."""

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def ler_abas(caminho: Path) -> dict[str, list[list[str | None]]]:
    with zipfile.ZipFile(caminho) as z:
        textos = []
        if "xl/sharedStrings.xml" in z.namelist():
            textos = [_texto(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS)]
        destinos = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        abas = {}
        for aba in ET.fromstring(z.read("xl/workbook.xml")).findall("m:sheets/m:sheet", _NS):
            destino = destinos[aba.get(_REL)].lstrip("/")
            parte = destino if destino.startswith("xl/") else f"xl/{destino}"
            abas[aba.get("name")] = _linhas(ET.fromstring(z.read(parte)), textos)
        return abas


def _linhas(folha: ET.Element, textos: list[str]) -> list[list[str | None]]:
    linhas = []
    for linha in folha.findall("m:sheetData/m:row", _NS):
        celulas = {}
        for posicao, c in enumerate(linha.findall("m:c", _NS)):
            celulas[_coluna(c.get("r"), posicao)] = _valor(c, textos)
        linhas.append([celulas.get(i) for i in range(max(celulas, default=-1) + 1)])
    return linhas


def _coluna(referencia: str | None, posicao: int) -> int:
    letras = re.match(r"[A-Z]+", referencia or "")
    if not letras:
        return posicao
    n = 0
    for letra in letras.group():
        n = n * 26 + ord(letra) - 64
    return n - 1


def _valor(celula: ET.Element, textos: list[str]) -> str | None:
    if celula.get("t") == "inlineStr":
        return _texto(celula.find("m:is", _NS))
    bruto = celula.findtext("m:v", namespaces=_NS)
    if bruto is None:
        return None
    return textos[int(bruto)] if celula.get("t") == "s" else bruto


def _texto(no: ET.Element) -> str:
    return "".join(t.text or "" for t in no.iter(f"{{{_NS['m']}}}t"))
