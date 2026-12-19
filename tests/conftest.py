from pathlib import Path

import pytest

from nucleo.despensa import ler_planilha
from nucleo.estado import Estado
from nucleo.servico import Sabor

PLANILHA = Path(__file__).parents[1] / "plugins/sabor/dados/despensa_dona_maria.xlsx"
LINK = "https://receitas.exemplo.com/escondidinho"
PAGINA = "Escondidinho: 500 g de carne moída, 1 kg de batatas, 1 cebola, creme de leite, cobertura de chocolate"

FALAS = {
    "gas": "o gás dá conta sim", "energia": "a energia aguenta", "geladeira": "tenho espaço na geladeira",
    "tempo": "no máximo 90 minutos por fornada",
}


@pytest.fixture
def despensa():
    return ler_planilha(PLANILHA)


@pytest.fixture
def sabor(despensa, tmp_path):
    s = Sabor(despensa, Estado(tmp_path / "estado.json"))
    s.ler_pagina(LINK, PAGINA)
    return s


def responder_limites(s, **nao):
    for item, fala in FALAS.items():
        s.ouvir(fala)
        s.anotar_cozinha("limite", item, nao.get(item, True), fala, minutos=90 if item == "tempo" else None)


def confirmar(s, tipo, item, disponivel=True):
    fala = f"{item} {'eu tenho' if disponivel else 'eu não tenho'}"
    s.ouvir(fala)
    s.anotar_cozinha(tipo, item, disponivel, fala)


def escondidinho(s, **mudancas):
    return s.cadastrar_prato(**{
        "nome": "Escondidinho de carne", "link": LINK, "porcoes": 5, "tempo_minutos": 60,
        "ingredientes": [
            {"nome": "carne moída", "quantidade": 500, "unidade": "g"},
            {"nome": "batata", "quantidade": 1, "unidade": "kg"},
            {"nome": "cebola", "quantidade": 1, "unidade": "un"},
        ],
        "equipamentos": ["fogão"], "tecnicas": ["purê"],
        "modo_preparo": "Refogue a carne com a cebola, cubra com o purê e leve ao forno.", **mudancas})


def liberar_escondidinho(s):
    responder_limites(s)
    confirmar(s, "equipamento", "fogão")
    confirmar(s, "equipamento", "forno")
    confirmar(s, "tecnica", "purê")
