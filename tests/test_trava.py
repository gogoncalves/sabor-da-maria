import pytest
from conftest import LINK, confirmar, escondidinho, liberar_escondidinho, responder_limites

from nucleo.erros import ErroDeUso
from nucleo.estado import Estado
from nucleo.servico import Sabor


def faltas(resposta):
    return {(p["falta"], p.get("item")) for p in resposta["pendencias"]}


def test_prato_novo_lista_o_que_perguntar(sabor):
    r = escondidinho(sabor)
    assert not r["pode_aceitar"]
    assert {("perguntar", i) for i in ("fogao", "forno", "pure", "gas", "energia", "geladeira", "tempo")} == faltas(r)


def test_forno_e_detectado_mesmo_sem_o_modelo_declarar(sabor):
    assert ("perguntar", "forno") in faltas(escondidinho(sabor, equipamentos=["fogão"]))


def test_aceite_e_barrado_enquanto_falta_confirmar(sabor):
    escondidinho(sabor)
    sabor.ouvir("adorei, pode colocar")
    with pytest.raises(ErroDeUso) as e:
        sabor.aceitar_prato("p1", "pode colocar")
    assert e.value.detalhes["pendencias"]
    assert sabor.d["pratos"]["p1"]["situacao"] == "candidato"


def test_aceite_passa_com_tudo_confirmado(sabor):
    escondidinho(sabor)
    liberar_escondidinho(sabor)
    sabor.ouvir("Adorei! Pode colocar no cardápio.")
    assert sabor.aceitar_prato("p1", "pode colocar no cardápio")["aceito"] == "Escondidinho de carne"


def test_aceite_precisa_estar_na_ultima_mensagem(sabor):
    escondidinho(sabor)
    sabor.ouvir("quero esse")
    liberar_escondidinho(sabor)
    with pytest.raises(ErroDeUso, match="última mensagem"):
        sabor.aceitar_prato("p1", "quero esse")


def test_modelo_nao_confirma_no_lugar_dela(sabor):
    sabor.ouvir("oi, tudo bem?")
    with pytest.raises(ErroDeUso, match="Não achei"):
        sabor.anotar_cozinha("equipamento", "forno", True, "tenho forno sim")


def test_sem_forno_vira_impedimento(sabor):
    escondidinho(sabor)
    liberar_escondidinho(sabor)
    confirmar(sabor, "equipamento", "forno", disponivel=False)
    assert faltas(sabor.avaliar_prato("p1")) == {("impedimento", "forno")}


def test_geladeira_cheia_so_impede_prato_que_gela(sabor):
    escondidinho(sabor)
    liberar_escondidinho(sabor)
    responder_limites(sabor, geladeira=False)
    assert sabor.avaliar_prato("p1")["pode_aceitar"]
    r = escondidinho(sabor, modo_preparo="Refogue, leve ao forno e deixe na geladeira por 2 horas.")
    assert ("impedimento", "geladeira") in faltas(r)


def test_receita_mais_longa_que_o_tempo_dela(sabor):
    liberar_escondidinho(sabor)
    assert faltas(escondidinho(sabor, tempo_minutos=120)) == {("impedimento", "tempo")}


def test_link_inventado_e_recusado(sabor):
    with pytest.raises(ErroDeUso, match="não foi aberta"):
        escondidinho(sabor, link="https://receitas.exemplo.com/inventada")


def test_ingrediente_fora_da_pagina_so_entra_como_troca(sabor):
    lista = [{"nome": "bacon", "quantidade": 100, "unidade": "g"}]
    with pytest.raises(ErroDeUso) as e:
        escondidinho(sabor, ingredientes=lista)
    assert e.value.detalhes["ingredientes"] == ["bacon"]
    lista[0]["no_lugar_de"] = "carne moída"
    assert escondidinho(sabor, ingredientes=lista)["trocas"] == ["bacon no lugar de carne moída"]


@pytest.mark.parametrize("mensagem,trecho", [
    ("não quero esse", "quero esse"), ("Acho que quero esse", "quero esse"), ("quero esse?", "quero esse"),
    ("Hum, sem forno eu nem quero esse.", "quero esse"), ("quero esse, não", "quero esse"),
    ("Quero esse. Não, espera", "quero esse"), ("não, quero esse só se for barato", "quero esse"),
])
def test_recorte_que_muda_o_sentido_nao_vale_como_sim(sabor, mensagem, trecho):
    escondidinho(sabor)
    liberar_escondidinho(sabor)
    sabor.ouvir(mensagem)
    with pytest.raises(ErroDeUso, match="Confirme com ela"):
        sabor.aceitar_prato("p1", trecho)


def test_negacao_depois_da_virgula_na_cozinha(sabor):
    sabor.ouvir("Fogão tenho, forno, não tenho")
    assert sabor.anotar_cozinha("equipamento", "fogão", True, "Fogão tenho")["disponivel"]
    with pytest.raises(ErroDeUso, match="negação"):
        sabor.anotar_cozinha("equipamento", "forno", True, "forno")


def test_uma_palavra_em_comum_nao_basta_para_estar_na_pagina(sabor):
    with pytest.raises(ErroDeUso, match="não aparecem"):
        escondidinho(sabor, ingredientes=[{"nome": "carne de panela", "quantidade": 1, "unidade": "kg"}])
    assert escondidinho(sabor, ingredientes=[{"nome": "cebola picada", "quantidade": 1, "unidade": "un"}])["prato"]


def test_nao_em_outra_frase_nao_atrapalha(sabor):
    sabor.ouvir("Não tem problema, tenho forno. Batedeira não tenho")
    assert sabor.anotar_cozinha("equipamento", "forno", True, "tenho forno")["disponivel"]
    with pytest.raises(ErroDeUso):
        sabor.anotar_cozinha("equipamento", "batedeira", True, "batedeira")
    assert not sabor.anotar_cozinha("equipamento", "batedeira", False, "Batedeira não tenho")["disponivel"]


@pytest.mark.parametrize("campo,valor", [
    ("porcoes", 10**9), ("porcoes", "1e999999"), ("porcoes", 2.5), ("tempo_minutos", 0), ("escala", 1000)])
def test_numero_absurdo_e_recusado(sabor, campo, valor):
    with pytest.raises(ErroDeUso):
        escondidinho(sabor, **{campo: valor})


def test_estado_sobrevive_a_reinicio(sabor, despensa):
    escondidinho(sabor)
    liberar_escondidinho(sabor)
    outro = Sabor(despensa, Estado(sabor.estado.caminho))
    assert outro.avaliar_prato("p1")["pode_aceitar"]
    assert LINK in outro.d["links"]
