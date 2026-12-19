import importlib.util
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).parents[1] / "plugins/sabor"


class Contexto:
    def __init__(self):
        self.ferramentas, self.ganchos = {}, {}

    def register_tool(self, name, toolset, schema, handler):
        self.ferramentas[name] = handler

    def register_hook(self, nome, funcao):
        self.ganchos[nome] = funcao


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    monkeypatch.setenv("SABOR_ESTADO", str(tmp_path / "estado.json"))
    spec = importlib.util.spec_from_file_location("sabor_plugin", RAIZ / "__init__.py",
                                                  submodule_search_locations=[str(RAIZ)])
    modulo = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "sabor_plugin", modulo)
    spec.loader.exec_module(modulo)
    c = Contexto()
    modulo.register(c)
    return c


def chamar(ctx, ferramenta, /, **argumentos):
    return json.loads(ctx.ferramentas[ferramenta](argumentos, task_id="t"))


def test_manifesto_lista_as_ferramentas_registradas(ctx):
    texto = (RAIZ / "plugin.yaml").read_text()
    assert all(f"  - {n}\n" in texto for n in [*ctx.ferramentas, *ctx.ganchos])


def test_fala_ouvida_pelo_gancho_libera_a_anotacao(ctx):
    pedido = dict(tipo="equipamento", item="forno", disponivel=True, fala="tenho forno a gás")
    assert not chamar(ctx, "anotar_cozinha", **pedido)["ok"]
    ctx.ganchos["pre_llm_call"](user_message="Oi! Tenho forno a gás sim", session_id="s")
    assert chamar(ctx, "anotar_cozinha", **pedido)["ok"]
    contexto = ctx.ganchos["pre_llm_call"](user_message=[{"type": "text", "text": "e agora?"}])["context"]
    assert "forno=sim" in contexto and "R$ 80,00" in contexto


def test_so_pagina_aberta_vira_receita(ctx):
    receita = dict(nome="Polenta", link="https://site.com/polenta", porcoes=4, tempo_minutos=40,
                   ingredientes=[{"nome": "fubá", "quantidade": 300, "unidade": "g"}],
                   equipamentos=["fogão"], tecnicas=["mexer"], modo_preparo="Cozinhe em fogo baixo.")
    assert not chamar(ctx, "cadastrar_prato", **receita)["ok"]
    ctx.ganchos["post_tool_call"](tool_name="terminal", result='{"url": "https://site.com/polenta"}')
    assert not chamar(ctx, "cadastrar_prato", **receita)["ok"]
    ctx.ganchos["post_tool_call"](tool_name="web_search", result='{"url": "https://site.com/polenta"}', status="ok")
    assert "não foi aberta" in chamar(ctx, "cadastrar_prato", **receita)["erro"]
    pagina = {"results": [{"url": "https://site.com/polenta", "content": "Polenta: 300 g de fubá"}]}
    ctx.ganchos["post_tool_call"](tool_name="web_extract", result=json.dumps(pagina), status="ok")
    assert chamar(ctx, "cadastrar_prato", **receita)["prato"] == "p1"


def test_chamada_errada_vira_mensagem_e_nao_excecao(ctx):
    assert "campo desconhecido" in chamar(ctx, "avaliar_prato", pratos="p1")["erro"]
