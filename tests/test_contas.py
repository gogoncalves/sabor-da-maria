from decimal import Decimal as D

import pytest
from conftest import escondidinho, liberar_escondidinho

from nucleo import precos
from nucleo.erros import ErroDeUso


def aceitar(s, prato="p1"):
    s.ouvir("pode colocar")
    return s.aceitar_prato(prato, "pode colocar")


def test_cmv_bate_com_a_conta_na_mao(sabor):
    escondidinho(sabor)
    liberar_escondidinho(sabor)
    aceitar(sabor)
    d = sabor.despensa
    esperado = (500 * d["Carne moída (patinho)"].preco_pago / 1500 + 1000 * d["Batata"].preco_pago / 3000
                + 150 * d["Cebola"].preco_pago / 1000)
    assert abs(D(sabor.d["pratos"]["p1"]["plano"]["cmv"]) - esperado) < D("0.0001")


@pytest.mark.parametrize("cmv", ["0.31", "4.50", "9.00", "17.77"])
def test_preco_minimo_nunca_da_prejuizo(cmv):
    cmv = D(cmv)
    minimo = precos.preco_minimo(cmv)
    assert minimo * D("0.9") >= cmv > (minimo - D("0.01")) * D("0.9")


def test_cenarios_sao_tres_crescentes_e_com_lucro():
    c = precos.cenarios(D("4.50"))
    assert [x["preco"] for x in c] == ["R$ 11,50", "R$ 14,00", "R$ 17,00"]
    assert c[0]["lucro_por_porcao"] == "R$ 5,85" and not any(x["da_prejuizo"] for x in c)


def test_cenarios_de_prato_barato_nao_se_repetem():
    assert len({x["preco"] for x in precos.cenarios(D("0.20"))}) == 3


def test_preco_dela_abaixo_do_custo_e_avisado():
    assert precos.simular(D("10"), D("11"))["da_prejuizo"]


def test_preco_so_depois_do_aceite(sabor):
    escondidinho(sabor)
    with pytest.raises(ErroDeUso, match="depois do aceite"):
        sabor.propor_precos("p1")


def com_creme(s, gramas, **k):
    return escondidinho(s, ingredientes=[{"nome": "creme de leite", "quantidade": gramas, "unidade": "g"}], **k)


def test_compra_gasta_pacote_inteiro_e_cmv_so_o_que_usa(sabor):
    liberar_escondidinho(sabor)
    r = com_creme(sabor, 300)
    assert [(p["falta"], p["item"]) for p in r["pendencias"]] == [("preço", "creme de leite")]
    sabor.ouvir("o creme de leite de 200g custa 4 reais")
    sabor.anotar_preco_compra("creme de leite", 200, "g", 4, fala="creme de leite de 200g custa 4 reais")
    aceitar(sabor)
    assert sabor.orcamento_restante() == D("72.00")
    assert D(sabor.d["pratos"]["p1"]["plano"]["cmv"]) == D("6.00")


def test_segundo_prato_usa_a_sobra_da_compra(sabor):
    test_compra_gasta_pacote_inteiro_e_cmv_so_o_que_usa(sabor)
    com_creme(sabor, 100)
    aceitar(sabor, "p2")
    assert sabor.orcamento_restante() == D("72.00")
    with pytest.raises(ErroDeUso, match="sobra"):
        sabor.recusar_prato("p1")
    sabor.recusar_prato("p2")
    sabor.recusar_prato("p1")
    assert sabor.orcamento_restante() == D("80.00")


def test_estoque_e_dividido_entre_os_pratos(sabor):
    liberar_escondidinho(sabor)
    escondidinho(sabor)
    aceitar(sabor)
    linha = next(i for i in sabor.ver_despensa()["itens"] if i["item"].startswith("Carne moída"))
    assert linha["disponivel"] == "1000 g"


def test_compra_que_estoura_o_orcamento_barra_o_aceite(sabor):
    liberar_escondidinho(sabor)
    com_creme(sabor, 300)
    sabor.ouvir("o pote de 100g custa 30")
    sabor.anotar_preco_compra("creme de leite", 100, "g", 30, fala="pote de 100g custa 30")
    r = sabor.avaliar_prato("p1")
    assert r["cabe_no_orcamento"] is False
    assert [p["falta"] for p in r["pendencias"]] == ["orçamento"]


def test_cobertura_sem_peso_pede_para_perguntar(sabor):
    liberar_escondidinho(sabor)
    r = escondidinho(sabor, ingredientes=[{"nome": "cobertura de chocolate", "quantidade": 100, "unidade": "g"}])
    assert [p["falta"] for p in r["pendencias"]] == ["medida"]
    sabor.ouvir("o pote tem 1 kg")
    sabor.informar_peso("cobertura de chocolate", 1, "kg", "o pote tem 1 kg")
    assert sabor.avaliar_prato("p1")["pode_aceitar"]
    aceitar(sabor)
    assert precos.centavos(D(sabor.d["pratos"]["p1"]["plano"]["cmv"])) == D("7.99")


def test_escala_ajusta_ingredientes_e_porcoes(sabor):
    r = escondidinho(sabor, escala=2)
    assert r["porcoes"] == 10
    assert next(i for i in r["ingredientes"] if i["item"] == "Batata")["precisa"] == "2000 g"


def precificar(s):
    escondidinho(s)
    liberar_escondidinho(s)
    aceitar(s)


@pytest.mark.parametrize("mensagem, trecho", [
    ("Vou de R$ 17,50, acho justo pra vizinhança. Obrigada pela ajuda!", "Vou de R$ 17,50"),
    ("Vou ficar com o de R$ 17,50, moça, acho justo e não assusta o freguês.", "Vou ficar com o de R$ 17,50"),
    ("Fico com o equilibrado, filha. Obrigada!", "Fico com o equilibrado"),
])
def test_escolha_de_preco_clara_e_guardada(sabor, mensagem, trecho):
    precificar(sabor)
    sabor.ouvir(mensagem)
    sabor.escolher_preco("p1", "17.50", trecho)
    assert sabor.d["pratos"]["p1"]["preco"] == "17.50"


@pytest.mark.parametrize("mensagem, trecho", [
    ("Não quero o de R$ 17,50", "quero o de R$ 17,50"),
    ("Fico com o de R$ 17,50, não sei", "Fico com o de R$ 17,50"),
    ("Será que fico com o de R$ 17,50?", "fico com o de R$ 17,50"),
])
def test_escolha_de_preco_com_duvida_nao_vale(sabor, mensagem, trecho):
    precificar(sabor)
    sabor.ouvir(mensagem)
    with pytest.raises(ErroDeUso):
        sabor.escolher_preco("p1", "17.50", trecho)


def test_preco_tem_que_ser_o_que_ela_escreveu(sabor):
    precificar(sabor)
    sabor.ouvir("Vou de R$ 14,50")
    with pytest.raises(ErroDeUso, match="R\\$ 14,50"):
        sabor.escolher_preco("p1", "17.50", "Vou de R$ 14,50")


def test_maiores_custos_somam_cada_ingrediente(sabor):
    precificar(sabor)
    r = sabor.propor_precos("p1")
    assert len(r["maiores_custos"]) <= 3 and r["maiores_custos"][0].startswith("Carne moída")


def test_resultado_da_receita_inteira_vem_pronto():
    r = precos.simular(D("4.84"), D("3"), 6)
    assert r["resultado_da_receita_inteira"] == "6 porções × -R$ 2,14 = -R$ 12,84"
