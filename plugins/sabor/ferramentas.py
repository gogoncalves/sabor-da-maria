import json
import logging
import os
import re
import threading
from pathlib import Path

from .esquemas import ESQUEMAS
from .nucleo.despensa import ler_planilha
from .nucleo.erros import ErroDeUso
from .nucleo.estado import Estado
from .nucleo.servico import Sabor

log = logging.getLogger(__name__)
PLANILHA = Path(__file__).parent / "dados" / "despensa_dona_maria.xlsx"
BUSCAS = {"web_search", "web_extract"}
_LINK = re.compile(r"https?://[^\s\"'<>\\\])]+")
_trava = threading.RLock()


def abrir() -> Sabor:
    return Sabor(ler_planilha(os.environ.get("SABOR_PLANILHA") or PLANILHA), Estado(_caminho_do_estado()))


def _caminho_do_estado() -> Path:
    if os.environ.get("SABOR_ESTADO"):
        return Path(os.environ["SABOR_ESTADO"])
    from plugins.plugin_storage import plugin_data_dir

    return plugin_data_dir("sabor") / "estado.json"


ACOES = {
    "ver_situacao": Sabor.ver_situacao, "ver_despensa": Sabor.ver_despensa,
    "anotar_cozinha": Sabor.anotar_cozinha, "informar_peso": Sabor.informar_peso,
    "cadastrar_prato": Sabor.cadastrar_prato, "avaliar_prato": Sabor.avaliar_prato,
    "anotar_preco_compra": Sabor.anotar_preco_compra, "aceitar_prato": Sabor.aceitar_prato,
    "retirar_prato": Sabor.recusar_prato, "propor_precos": Sabor.propor_precos,
    "escolher_preco": Sabor.escolher_preco,
}


def executar(nome: str, argumentos: dict) -> str:
    try:
        with _trava:
            resposta = {"ok": True, **ACOES[nome](abrir(), **(argumentos or {}))}
    except ErroDeUso as e:
        resposta = {"ok": False, "erro": e.mensagem, **e.detalhes}
    except (TypeError, KeyError) as e:
        resposta = {"ok": False, "erro": f"Chamada incompleta ou com campo desconhecido: {e}"}
    return json.dumps(resposta, ensure_ascii=False)


def texto_da_mensagem(mensagem) -> str:
    if isinstance(mensagem, str):
        return mensagem
    return "\n".join(p.get("text", "") for p in mensagem or [] if isinstance(p, dict) and p.get("type") == "text")


def ao_receber_mensagem(user_message=None, **_):
    """Guarda o que ela escreveu e lembra o modelo do que já está combinado."""
    with _trava:
        s = abrir()
        s.ouvir(texto_da_mensagem(user_message))
        return {"context": resumo(s)}


def ao_usar_ferramenta(tool_name=None, args=None, result=None, status=None, **_):
    """Guarda o que a web devolveu. Receita só vale de página aberta; preço, de link visto."""
    if tool_name not in BUSCAS or status in ("error", "blocked"):
        return
    texto = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
    with _trava:
        s = abrir()
        s.ver_links(_LINK.findall(texto))
        for link, conteudo in paginas_abertas(tool_name, args or {}, texto):
            s.ler_pagina(link, conteudo)


def paginas_abertas(tool_name: str, args: dict, texto: str) -> list[tuple[str, str]]:
    if tool_name != "web_extract":
        return []
    try:
        resultados = json.loads(texto).get("results", [])
    except (ValueError, AttributeError):
        return []
    return [(r["url"], r["content"]) for r in resultados if r.get("url") and r.get("content") and not r.get("error")]


def resumo(s: Sabor) -> str:
    v = s.ver_situacao()
    cozinha = ", ".join(f"{k.split(':')[1]}={'sim' if f['disponivel'] else 'não'}" for k, f in v["cozinha"].items())
    pratos = "; ".join(f"{p['id']} {p['nome']} ({p['situacao']})" for p in v["pratos"] if p["situacao"] != "recusado")
    return (f"[Situação guardada] Orçamento restante: {v['orcamento_restante']}. "
            f"Cozinha: {cozinha or 'nada confirmado'}. "
            f"Limites sem resposta: {len(v['falta_saber_da_cozinha'])}. Pratos: {pratos or 'nenhum'}.")


def registrar(ctx) -> None:
    for esquema in ESQUEMAS:
        nome = esquema["name"]
        ctx.register_tool(name=nome, toolset="sabor", schema=esquema,
                          handler=lambda argumentos, _nome=nome, **_: executar(_nome, argumentos))
    ctx.register_hook("pre_llm_call", ao_receber_mensagem)
    ctx.register_hook("post_tool_call", ao_usar_ferramenta)
