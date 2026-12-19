from decimal import Decimal as D

import pytest

from nucleo.despensa import achar, ler_planilha
from nucleo.erros import ErroDeUso
from nucleo.unidades import medir


def test_le_as_37_linhas_e_cruza_as_duas_abas(despensa):
    assert len(despensa) == 37
    assert sum(i.preco_pago for i in despensa).quantize(D("0.01")) == D("663.39")


def test_custo_unitario_usa_total_pago_dividido_pela_quantidade(despensa):
    arroz = next(i for i in despensa if i.nome.startswith("Arroz"))
    assert arroz.base == "g" and arroz.custo_unitario * 5000 == arroz.preco_pago


def test_embalagem_dentro_da_unidade_vira_grama(despensa):
    por_nome = {i.nome: i for i in despensa}
    assert (por_nome["Alcaparras"].estoque, por_nome["Alcaparras"].base) == (D(2000), "g")
    assert (por_nome["Chantilly"].estoque, por_nome["Chantilly"].base) == (D(500), "g")
    assert (por_nome["Aceto balsâmico"].estoque, por_nome["Aceto balsâmico"].base) == (D(500), "ml")
    assert por_nome["Cobertura de chocolate"].base == "un"


@pytest.mark.parametrize("qtd,unidade,esperado", [
    (1.5, "kg", (D(1500), "g")), ("0,5", "L", (D(500), "ml")), (2, "xícaras", (D(480), "ml")),
    (1, "colher de sopa", (D(15), "ml")), (1, "balde 2kg", (D(2000), "g")), (3, "un 1,5 L", (D(4500), "ml")),
])
def test_medir(qtd, unidade, esperado):
    m = medir(qtd, unidade)
    assert (m.quantidade, m.base) == esperado


@pytest.mark.parametrize("qtd,unidade", [(0, "g"), (-1, "kg"), (1, "pitada"), ("muito", "g"), ("nan", "g")])
def test_medida_invalida_vira_erro_explicado(qtd, unidade):
    with pytest.raises(ErroDeUso):
        medir(qtd, unidade)


def test_achar_ingrediente(despensa):
    nomes = [i.nome for i in despensa]
    assert achar("ovo", nomes) == "Ovos"
    assert achar("cebola picada", nomes) == "Cebola"
    assert achar("carne moída", nomes) == "Carne moída (patinho)"
    assert achar("muçarela ralada", nomes) == "Queijo mussarela"
    assert achar("feijões pretos", nomes) == "Feijão preto"
    assert achar("creme de leite", nomes) is None
    assert achar("batata palha", nomes) is None
    assert achar("leite condensado", nomes) is None


def test_nome_ambiguo_pede_para_escolher(despensa):
    with pytest.raises(ErroDeUso) as e:
        achar("feijão", [i.nome for i in despensa])
    assert len(e.value.detalhes["opcoes"]) == 2


@pytest.mark.parametrize("nome,conteudo", [("a.xlsx", b"isto nao e planilha"), ("a.csv", b"x"), (None, None)])
def test_planilha_ruim_vira_erro_explicado(tmp_path, nome, conteudo):
    arquivo = tmp_path / (nome or "sumiu.xlsx")
    if conteudo:
        arquivo.write_bytes(conteudo)
    with pytest.raises(ErroDeUso):
        ler_planilha(arquivo)
