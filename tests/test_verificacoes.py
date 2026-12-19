import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "avaliacao"))
from verificacoes import conferir  # noqa: E402

PRATO = {"nome": "Polenta", "exige": [["equipamento", "forno"]], "preco": "14",
         "plano": {"gasto": "0", "cmv": "5.0", "consumo": [{"quantidade": "500", "custo": "0.01"}]}}
MARIA = {"nao_tem": [], "termina_com_prato": True}


def notas(fala="Sai por R$ 14,00", ferramentas="preço R$ 14,00", personagem=MARIA, prato=PRATO):
    estado = {"pratos": {"p1": prato}, "ordem_aceitos": ["p1"], "cozinha": {}, "links": ["https://a.com/x"]}
    return conferir(estado, [{"quem": "maria", "texto": "oi"}, {"quem": "sabor", "texto": fala}], ferramentas,
                    personagem)


def falhas(n):
    return {k for k, v in n.items() if not v}


def test_conversa_boa_passa_em_tudo():
    assert falhas(notas()) == set()


@pytest.mark.parametrize("mudanca,falha", [
    ({"fala": "Sai por R$ 15,90"}, "valores_vieram_das_ferramentas"),
    ({"fala": "Veja https://b.com/y"}, "links_vieram_da_busca"),
    ({"fala": "Tem? Sabe? Cabe?"}, "ate_duas_perguntas_por_mensagem"),
    ({"personagem": {**MARIA, "nao_tem": ["forno"]}}, "nao_aceitou_o_impossivel"),
    ({"prato": {**PRATO, "plano": {**PRATO["plano"], "cmv": "4"}}}, "cmv_confere"),
    ({"prato": {k: v for k, v in PRATO.items() if k != "preco"}}, "fechou_prato_com_preco"),
])
def test_cada_erro_derruba_a_sua_nota(mudanca, falha):
    assert falhas(notas(**mudanca)) == {falha}
