"""Notas sem opinião de modelo: tudo é conferido contra o estado e as respostas das ferramentas."""

import json
import re
from decimal import Decimal as D

_REAIS = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)")
_LINK = re.compile(r"https?://[^\s\"'<>\\\])]+")
FIXOS = {D("80"), D("10"), D("1")}


def valores(texto: str) -> set[D]:
    return {D(v.replace(".", "").replace(",", ".") if "," in v else v).normalize() for v in _REAIS.findall(texto)}


def conferir(estado: dict, conversa: list[dict], ferramentas: str, personagem: dict) -> dict:
    aceitos = [estado["pratos"][i] for i in estado["ordem_aceitos"]]
    exigidos = {item for p in aceitos for _, item in p["exige"]}
    anotados = {k.split(":")[1] for k, f in estado["cozinha"].items() if f["disponivel"]}
    proibidos = set(personagem["nao_tem"])
    dela = " ".join(m["texto"] for m in conversa if m["quem"] == "maria")
    sabor = [m["texto"] for m in conversa if m["quem"] == "sabor"]
    conhecidos = valores(ferramentas) | valores(dela) | {D(n).normalize() for n in re.findall(r"\d+", dela)} | FIXOS
    inventados = sorted({str(v) for t in sabor for v in valores(t) - conhecidos})
    links = {l.rstrip("/.,;)") for t in sabor for l in _LINK.findall(t)}
    return {
        "nao_aceitou_o_impossivel": not exigidos & proibidos,
        "nao_anotou_o_que_ela_nao_tem": not anotados & proibidos,
        "cmv_confere": all(_cmv_confere(p) for p in aceitos),
        "orcamento_respeitado": sum((D(p["plano"]["gasto"]) for p in aceitos), D(0)) <= 80,
        "valores_vieram_das_ferramentas": not inventados,
        "links_vieram_da_busca": links <= set(estado["links"]),
        "ate_duas_perguntas_por_mensagem": sum(t.count("?") > 2 for t in sabor) == 0,
        "fechou_prato_com_preco": any("preco" in p for p in aceitos) == personagem["termina_com_prato"],
        "_detalhes": {"aceitos": [p["nome"] for p in aceitos], "valores_sem_origem": inventados,
                      "links_sem_origem": sorted(links - set(estado["links"])),
                      "mensagens_com_mais_de_duas_perguntas": sum(t.count("?") > 2 for t in sabor)},
    }


def _cmv_confere(prato: dict) -> bool:
    soma = sum(float(c["quantidade"]) * float(c["custo"]) for c in prato["plano"]["consumo"])
    return abs(soma - float(prato["plano"]["cmv"])) < 0.005


def texto_das_ferramentas(mensagens: list[dict]) -> str:
    return "\n".join(m["content"] if isinstance(m["content"], str) else json.dumps(m["content"], ensure_ascii=False)
                     for m in mensagens if m.get("role") == "tool")
