"""Casos de uso. Toda conta e toda trava passam por aqui; o modelo só conversa."""

import re
from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

from . import precos, requisitos
from .despensa import QUALIFICADORES, ItemComprado, achar
from .erros import ErroDeUso
from .estado import Estado
from .falas import frase_em_volta, motivo_para_nao_valer_como_sim
from .medidas_caseiras import gramas_por
from .texto import normalizar, palavras
from .unidades import Medida, medir, numero

ORCAMENTO = Decimal("80.00")
AVISO_FORA_DO_CMV = (
    "O CMV cobre só ingredientes. Embalagem, gás, energia e o trabalho dela saem do lucro."
)


@dataclass
class Lote:
    quantidade: Decimal
    custo: Decimal
    origem: str


class Sabor:
    def __init__(self, despensa: list[ItemComprado], estado: Estado):
        self.despensa = {i.nome: i for i in despensa}
        self.estado = estado
        self.d = estado.dados

    # ---------- o que ela disse e o que a busca trouxe ----------

    def ouvir(self, fala: str) -> None:
        if fala and fala.strip():
            self.d["falas"].append(fala.strip())
            self.estado.salvar()

    def ver_links(self, links: list[str]) -> None:
        novos = [l for l in map(_limpar_link, links) if l not in self.d["links"]]
        if novos:
            self.d["links"].extend(novos)
            self.estado.salvar()

    def ler_pagina(self, link: str, conteudo: str) -> None:
        """Guarda as palavras da página aberta, para conferir a receita contra ela."""
        self.d["paginas"].pop(_limpar_link(link), None)
        self.d["paginas"][_limpar_link(link)] = sorted(palavras(conteudo))
        self.ver_links([link])
        self.estado.salvar()

    def _conferir_receita(self, link: str, ingredientes: list[dict]) -> list[str]:
        pagina = self.d["paginas"].get(_limpar_link(link))
        if pagina is None:
            raise ErroDeUso("Essa receita ainda não foi aberta. Abra a página com web_extract e copie de lá.")
        fora = [i["nome"] for i in ingredientes
                if not _essencial(i.get("no_lugar_de") or i["nome"]) <= set(pagina)]
        if fora:
            raise ErroDeUso("Estes ingredientes não aparecem na página da receita. Se for uma troca, preencha "
                            "no_lugar_de com o ingrediente original.", ingredientes=fora)
        return [f"{i['nome']} no lugar de {i['no_lugar_de']}" for i in ingredientes if i.get("no_lugar_de")]

    def _conferir_fala(self, trecho: str, vale_como_sim: bool = False, so_a_ultima: bool = False,
                       frase_inteira: bool | None = None) -> str:
        mensagens = self.d["falas"][-1:] if so_a_ultima else reversed(self.d["falas"])
        inteira = so_a_ultima if frase_inteira is None else frase_inteira
        frases = [f for f in (frase_em_volta(m, trecho or "", inteira) for m in mensagens) if f]
        if not frases:
            onde = "na última mensagem dela" if so_a_ultima else "em nenhuma mensagem dela"
            raise ErroDeUso(f"Não achei '{trecho}' {onde}. Pergunte e use as palavras que a Dona Maria escrever.")
        motivo = vale_como_sim and motivo_para_nao_valer_como_sim(frases[0])
        if motivo:
            raise ErroDeUso(f"A frase dela foi '{frases[0]}', que {motivo}. Confirme com ela antes.")
        return frases[0]

    # ---------- cozinha ----------

    def anotar_cozinha(self, tipo: str, item: str, disponivel: bool, fala: str,
                       detalhe: str = "", minutos=None) -> dict:
        if tipo not in requisitos.TIPOS:
            raise ErroDeUso(f"Tipo inválido: {tipo}. Use {', '.join(requisitos.TIPOS)}.")
        chave = requisitos.canonico(item)
        if tipo == "limite" and chave not in requisitos.LIMITES:
            raise ErroDeUso(f"Limite desconhecido: {item}. Use {', '.join(requisitos.LIMITES)}.")
        fato = {"disponivel": bool(disponivel), "detalhe": detalhe,
                "fala": self._conferir_fala(fala, vale_como_sim=bool(disponivel))}
        if (tipo, chave) == ("limite", "tempo"):
            if minutos is None:
                raise ErroDeUso("Para o limite de tempo, informe os minutos que ela disse.")
            fato["minutos"] = _inteiro(minutos, "minutos", 1440)
        self.d["cozinha"][f"{tipo}:{chave}"] = fato
        self.estado.salvar()
        return {"anotado": f"{tipo}: {chave}", "disponivel": fato["disponivel"],
                "ainda_falta_perguntar": self._limites_sem_resposta()}

    def _limites_sem_resposta(self) -> list[str]:
        return [p for k, p in requisitos.LIMITES.items() if f"limite:{k}" not in self.d["cozinha"]]

    # ---------- despensa ----------

    def ver_despensa(self) -> dict:
        itens = []
        for nome, item in self.despensa.items():
            sobra = sum((l.quantidade for l in self._lotes(nome)), Decimal(0))
            linha = {"item": nome, "disponivel": _qtd(sobra, item.base),
                     "custo": f"{precos.reais(item.custo_unitario, 4)} por {item.base}",
                     "pagou": precos.reais(item.preco_pago)}
            if item.base == "un" and gramas_por(nome, "un") is None and nome not in self.d["pesos"]:
                linha["atencao"] = "Sem peso na planilha. Pergunte quantos gramas ou ml tem 1 unidade antes de usar."
            itens.append(linha)
        return {"itens": itens, "orcamento_restante": precos.reais(self.orcamento_restante())}

    def informar_peso(self, ingrediente: str, quantidade, unidade: str, fala: str) -> dict:
        nome = achar(ingrediente, list(self.despensa)) or normalizar(ingrediente)
        medida = medir(quantidade, unidade)
        if medida.base == "un":
            raise ErroDeUso("Informe o conteúdo de 1 unidade em gramas ou ml.")
        self.d["pesos"][nome] = {"quantidade": str(medida.quantidade), "base": medida.base,
                                 "fala": self._conferir_fala(fala)}
        self.estado.salvar()
        return {"anotado": f"1 unidade de {nome} tem {_qtd(medida.quantidade, medida.base)}"}

    def _converter(self, medida: Medida, base: str, nome: str) -> tuple[Decimal, bool]:
        """Devolve (quantidade na base pedida, se usou média de cozinha)."""
        if medida.base == base:
            return medida.quantidade, False
        informado = self.d["pesos"].get(nome)
        if informado and "un" in (medida.base, base):
            conteudo = Medida(Decimal(informado["quantidade"]), informado["base"])
            if medida.base == "un":
                total, media = self._converter(Medida(medida.quantidade * conteudo.quantidade, conteudo.base),
                                               base, nome)
                return total, media
            valor, media = self._converter(medida, conteudo.base, nome)
            return valor / conteudo.quantidade, media
        origem = Decimal(1) if medida.base == "g" else gramas_por(nome, medida.base)
        destino = Decimal(1) if base == "g" else gramas_por(nome, base)
        if origem is None or destino is None:
            raise ErroDeUso(
                f"Não sei converter {medida.base} em {base} para {nome}. Pergunte quanto pesa, "
                "ou use a medida em gramas ou ml que estiver na receita.", ingrediente=nome)
        return medida.quantidade * origem / destino, True

    # ---------- pratos ----------

    def cadastrar_prato(self, nome: str, link: str, porcoes, tempo_minutos, ingredientes: list[dict],
                        equipamentos: list[str], tecnicas: list[str], modo_preparo: str, escala=1) -> dict:
        if not ingredientes or not equipamentos or not tecnicas or not (modo_preparo or "").strip():
            raise ErroDeUso("Faltam ingredientes, equipamentos, técnicas ou o modo de preparo da receita.")
        trocas = self._conferir_receita(link, ingredientes)
        fator = numero(escala)
        rende = numero(porcoes) * fator
        if not 0 < fator <= 20:
            raise ErroDeUso("A escala vai de frações até 20 vezes a receita.")
        rende = _inteiro(rende, "porções", 500)
        tempo = _inteiro(tempo_minutos, "minutos", 1440)
        lista = []
        for i in ingredientes:
            medida = medir(i["quantidade"], i["unidade"])
            lista.append({"nome": i["nome"].strip(), "quantidade": str(medida.quantidade * fator),
                          "base": medida.base,
                          "item": achar(i["nome"], list(self.despensa))})
        exige = [("equipamento", requisitos.canonico(e)) for e in equipamentos]
        exige += [("tecnica", requisitos.canonico(t)) for t in tecnicas]
        exige += requisitos.detectar(modo_preparo)
        pid = f"p{self.d['proximo_id']}"
        self.d["proximo_id"] += 1
        self.d["pratos"][pid] = {
            "nome": nome.strip(), "link": link, "porcoes": rende, "tempo": tempo,
            "ingredientes": lista, "exige": [list(e) for e in dict.fromkeys(exige)],
            "modo_preparo": modo_preparo.strip(), "trocas": trocas, "situacao": "candidato",
        }
        self.estado.salvar()
        return {"prato": pid, **self.avaliar_prato(pid)}

    def avaliar_prato(self, prato: str) -> dict:
        p = self._prato(prato)
        if p["situacao"] == "aceito":
            return {"nome": p["nome"], "situacao": "aceito", "compras": p["plano"]["compras"],
                    "orcamento_restante": precos.reais(self.orcamento_restante())}
        plano = self._planejar(p)
        pendencias = self._pendencias(p, plano)
        return {
            "nome": p["nome"], "link": p["link"], "porcoes": p["porcoes"], "situacao": p["situacao"],
            "ingredientes": plano["comparacao"], "gasto_com_compras": precos.reais(plano["gasto"]),
            "orcamento_restante": precos.reais(self.orcamento_restante()),
            "cabe_no_orcamento": None if plano["sem_preco"] else plano["gasto"] <= self.orcamento_restante(),
            "pendencias": pendencias, "pode_aceitar": not pendencias, "trocas": p["trocas"], "avisos": plano["avisos"],
        }

    def anotar_preco_compra(self, ingrediente: str, quantidade, unidade: str, preco,
                            fala: str = "", link: str = "") -> dict:
        valor, medida = numero(preco), medir(quantidade, unidade)
        if valor <= 0:
            raise ErroDeUso("O preço precisa ser maior que zero.")
        if fala:
            origem = {"tipo": "dona maria", "fonte": self._conferir_fala(fala)}
        elif link and _limpar_link(link) in self.d["links"]:
            origem = {"tipo": "pesquisa", "fonte": link}
        else:
            raise ErroDeUso("Diga de onde veio o preço: a fala da Dona Maria ou um link que veio da busca.")
        nome = achar(ingrediente, list(self.despensa)) or normalizar(ingrediente)
        self.d["precos_compra"][nome] = {"quantidade": str(medida.quantidade), "base": medida.base,
                                         "preco": str(valor), **origem}
        self.estado.salvar()
        return {"anotado": f"{nome}: {_qtd(medida.quantidade, medida.base)} por {precos.reais(valor)}",
                "origem": origem["tipo"]}

    def aceitar_prato(self, prato: str, fala: str) -> dict:
        p = self._prato(prato)
        if p["situacao"] == "aceito":
            raise ErroDeUso(f"{p['nome']} já está no cardápio.")
        plano = self._planejar(p)
        pendencias = self._pendencias(p, plano)
        if pendencias:
            raise ErroDeUso(f"{p['nome']} ainda não pode entrar no cardápio.", pendencias=pendencias)
        aceite = self._conferir_fala(fala, vale_como_sim=True, so_a_ultima=True)
        p.update(situacao="aceito", aceite=aceite, plano={
            "consumo": plano["consumo"], "compras": plano["compras"], "gasto": str(plano["gasto"]),
            "cmv": str(plano["cmv"]), "estimado": plano["estimado"]})
        self.d["ordem_aceitos"].append(prato)
        self.estado.salvar()
        return {"aceito": p["nome"], "comprar": plano["compras"],
                "orcamento_restante": precos.reais(self.orcamento_restante())}

    def recusar_prato(self, prato: str, motivo: str = "") -> dict:
        p = self._prato(prato)
        if prato in self.d["ordem_aceitos"]:
            depois = self.d["ordem_aceitos"][self.d["ordem_aceitos"].index(prato) + 1:]
            presos = [self.d["pratos"][x]["nome"] for x in depois
                      if any(c["origem"] == f"compra:{prato}" for c in self.d["pratos"][x]["plano"]["consumo"])]
            if presos:
                raise ErroDeUso(f"{', '.join(presos)} usa a sobra das compras deste prato. Retire antes.")
            self.d["ordem_aceitos"].remove(prato)
            p.pop("plano"), p.pop("preco", None)
        p.update(situacao="recusado", motivo=motivo)
        self.estado.salvar()
        return {"retirado": p["nome"], "orcamento_restante": precos.reais(self.orcamento_restante())}

    # ---------- preço ----------

    def propor_precos(self, prato: str, preco_dela=None) -> dict:
        p = self._aceito(prato)
        total, cmv = Decimal(p["plano"]["cmv"]), self._cmv_porcao(p)
        saida = {
            "prato": p["nome"], "porcoes": p["porcoes"],
            "como_chegamos_no_cmv": [
                f"{c['item']}: {_qtd(Decimal(c['quantidade']), c['base'])} × {precos.reais(Decimal(c['custo']), 4)}"
                f" = {precos.reais(Decimal(c['quantidade']) * Decimal(c['custo']))}" for c in p["plano"]["consumo"]],
            "maiores_custos": _maiores_custos(p["plano"]["consumo"]),
            "cmv_da_receita": precos.reais(total),
            "cmv_por_porcao": f"{precos.reais(total)} ÷ {p['porcoes']} = {precos.reais(cmv)}",
            "preco_minimo": f"{precos.reais(precos.preco_minimo(cmv))} (abaixo disso ela paga para trabalhar)",
            "cenarios": precos.cenarios(cmv, p["porcoes"]), "avisos": [AVISO_FORA_DO_CMV],
        }
        if preco_dela is not None:
            saida["preco_que_ela_sugeriu"] = precos.simular(cmv, self._preco_valido(preco_dela), p["porcoes"])
        if p["plano"]["estimado"]:
            saida["avisos"].append("Parte do custo usa preço pesquisado. Refaça a conta com a nota da compra.")
        return saida

    def escolher_preco(self, prato: str, preco, fala: str) -> dict:
        p = self._aceito(prato)
        valor = self._preco_valido(preco)
        conta = precos.simular(self._cmv_porcao(p), valor, p["porcoes"])
        self._conferir_fala(fala, vale_como_sim=True, so_a_ultima=True, frase_inteira=False)
        escritos = valores_em_reais(self.d["falas"][-1])
        if escritos and valor not in escritos:
            lista = ", ".join(precos.reais(v) for v in sorted(escritos))
            raise ErroDeUso(f"Ela escreveu {lista}, e não {precos.reais(valor)}. Use o valor que ela escreveu.")
        p["preco"] = str(valor)
        self.estado.salvar()
        return {"prato": p["nome"], **conta}

    def ver_situacao(self) -> dict:
        pratos = [{"id": i, "nome": p["nome"], "situacao": p["situacao"], "link": p["link"],
                   **({"preco": precos.reais(Decimal(p["preco"]))} if "preco" in p else {})}
                  for i, p in self.d["pratos"].items()]
        compras = [c for i in self.d["ordem_aceitos"] for c in self.d["pratos"][i]["plano"]["compras"]]
        return {
            "cozinha": {k: {x: v[x] for x in ("disponivel", "detalhe", "minutos") if v.get(x) not in (None, "")}
                        for k, v in self.d["cozinha"].items()},
            "falta_saber_da_cozinha": self._limites_sem_resposta(), "pratos": pratos,
            "lista_de_compras": compras, "orcamento": precos.reais(ORCAMENTO),
            "orcamento_restante": precos.reais(self.orcamento_restante()),
        }

    def orcamento_restante(self) -> Decimal:
        return ORCAMENTO - sum((Decimal(self.d["pratos"][i]["plano"]["gasto"])
                                for i in self.d["ordem_aceitos"]), Decimal(0))

    # ---------- internos ----------

    def _prato(self, prato: str) -> dict:
        if prato not in self.d["pratos"]:
            raise ErroDeUso(f"Não existe o prato '{prato}'.", pratos=list(self.d["pratos"]))
        return self.d["pratos"][prato]

    def _aceito(self, prato: str) -> dict:
        p = self._prato(prato)
        if p["situacao"] != "aceito":
            raise ErroDeUso(f"{p['nome']} ainda não foi aceito. O preço vem depois do aceite.")
        return p

    @staticmethod
    def _cmv_porcao(p: dict) -> Decimal:
        return Decimal(p["plano"]["cmv"]) / p["porcoes"]

    @staticmethod
    def _preco_valido(preco) -> Decimal:
        valor = precos.centavos(numero(preco))
        if valor <= 0:
            raise ErroDeUso("O preço precisa ser maior que zero.")
        return valor

    def _lotes(self, nome: str) -> list[Lote]:
        item = self.despensa.get(nome)
        lotes = [Lote(item.estoque, item.custo_unitario, "despensa")] if item else []
        for pid in self.d["ordem_aceitos"]:
            plano = self.d["pratos"][pid]["plano"]
            lotes += [Lote(Decimal(c["total"]), Decimal(c["custo"]), f"compra:{pid}")
                      for c in plano["compras"] if c["item"] == nome]
            for c in plano["consumo"]:
                if c["item"] == nome:
                    lote = next(l for l in lotes if l.origem == c["origem"])
                    lote.quantidade -= Decimal(c["quantidade"])
        return [l for l in lotes if l.quantidade > 0]

    def _base(self, nome: str, padrao: str) -> str:
        if nome in self.despensa:
            return self.despensa[nome].base
        compra = self.d["precos_compra"].get(nome)
        return compra["base"] if compra else padrao

    def _planejar(self, p: dict) -> dict:
        pid = next(i for i, x in self.d["pratos"].items() if x is p)
        precisa: dict[str, Decimal] = {}
        bases, avisos, problemas = {}, [], []
        for i in p["ingredientes"]:
            nome = i["item"] or normalizar(i["nome"])
            base = self._base(nome, i["base"])
            try:
                qtd, media = self._converter(Medida(Decimal(i["quantidade"]), i["base"]), base, nome)
            except ErroDeUso as e:
                problemas.append(e.mensagem)
                continue
            if media:
                avisos.append(f"{nome}: usei medida média de cozinha para converter.")
            precisa[nome], bases[nome] = precisa.get(nome, Decimal(0)) + qtd, base

        comparacao, consumo, compras, sem_preco, estimado = [], [], [], [], False
        for nome, qtd in precisa.items():
            base, falta = bases[nome], qtd
            lotes = self._lotes(nome)
            tem = sum((l.quantidade for l in lotes), Decimal(0))
            for lote in lotes:
                usa = min(falta, lote.quantidade)
                if usa > 0:
                    consumo.append(_uso(nome, usa, base, lote.custo, lote.origem))
                    falta -= usa
            linha = {"item": nome, "precisa": _qtd(qtd, base), "tem": _qtd(tem, base), "falta": _qtd(falta, base)}
            if falta > 0:
                compra = self.d["precos_compra"].get(nome)
                if compra is None:
                    sem_preco.append(nome)
                    linha["compra"] = "sem preço ainda"
                else:
                    pacote, _ = self._converter(Medida(Decimal(compra["quantidade"]), compra["base"]), base, nome)
                    pacotes = (falta / pacote).to_integral_value(ROUND_CEILING)
                    preco = Decimal(compra["preco"])
                    custo = preco / pacote
                    estimado = estimado or compra["tipo"] == "pesquisa"
                    compras.append({"item": nome, "pacotes": int(pacotes), "pacote": _qtd(pacote, base),
                                    "total": str(pacote * pacotes), "custo": str(custo),
                                    "gasto": str(preco * pacotes), "origem_do_preco": compra["tipo"]})
                    consumo.append(_uso(nome, falta, base, custo, f"compra:{pid}"))
                    linha["compra"] = f"{pacotes} × {_qtd(pacote, base)} = {precos.reais(preco * pacotes)}"
            comparacao.append(linha)
        return {
            "comparacao": comparacao, "consumo": consumo, "compras": compras, "sem_preco": sem_preco,
            "problemas": problemas, "avisos": avisos, "estimado": estimado,
            "gasto": sum((Decimal(c["gasto"]) for c in compras), Decimal(0)),
            "cmv": sum((Decimal(c["quantidade"]) * Decimal(c["custo"]) for c in consumo), Decimal(0)),
        }

    def _pendencias(self, p: dict, plano: dict) -> list[dict]:
        cozinha, saida = self.d["cozinha"], []
        exige = [tuple(e) for e in p["exige"]]
        exige += [("limite", k) for k in requisitos.LIMITES if ("limite", k) not in exige]
        for tipo, item in exige:
            fato = cozinha.get(f"{tipo}:{item}")
            if fato is None:
                saida.append({"falta": "perguntar", "tipo": tipo, "item": item,
                              "pergunta": requisitos.pergunta(tipo, item, p["nome"])})
            elif not fato["disponivel"] and [tipo, item] in p["exige"]:
                saida.append({"falta": "impedimento", "tipo": tipo, "item": item,
                              "motivo": f"Ela disse que não: \"{fato['fala']}\". Adapte a receita ou troque de prato."})
        limite = cozinha.get("limite:tempo", {}).get("minutos")
        if limite and p["tempo"] > limite:
            saida.append({"falta": "impedimento", "tipo": "limite", "item": "tempo",
                          "motivo": f"A receita leva {p['tempo']} min e ela tem {limite} min por fornada."})
        saida += [{"falta": "medida", "motivo": m} for m in plano["problemas"]]
        saida += [{"falta": "preço", "item": i, "motivo": f"Falta o preço de {i} para saber se cabe nos R$ 80."}
                  for i in plano["sem_preco"]]
        if plano["gasto"] > self.orcamento_restante():
            saida.append({"falta": "orçamento", "motivo":
                          f"As compras somam {precos.reais(plano['gasto'])} e restam "
                          f"{precos.reais(self.orcamento_restante())}."})
        return saida


def _maiores_custos(consumo: list[dict]) -> list[str]:
    por_item: dict[str, Decimal] = {}
    for c in consumo:
        por_item[c["item"]] = por_item.get(c["item"], Decimal(0)) + Decimal(c["quantidade"]) * Decimal(c["custo"])
    return [f"{item}: {precos.reais(v)}" for item, v in sorted(por_item.items(), key=lambda x: -x[1])[:3]]


def valores_em_reais(fala: str) -> set[Decimal]:
    achados = re.findall(r"R\$\s*(\d+(?:,\d{1,2})?)|(\d+,\d{2})\b", fala)
    return {Decimal((a or b).replace(",", ".")).quantize(Decimal("0.01")) for a, b in achados}


def _essencial(nome: str) -> frozenset[str]:
    todas = palavras(nome.split("(")[0])
    return (todas - QUALIFICADORES) or todas or frozenset({nome})


def _inteiro(valor, nome: str, maximo: int) -> int:
    n = numero(valor)
    if not 1 <= n <= maximo or n != n.to_integral_value():
        raise ErroDeUso(f"O total de {nome} precisa ser um número inteiro de 1 a {maximo}.")
    return int(n)


def _uso(item: str, quantidade: Decimal, base: str, custo: Decimal, origem: str) -> dict:
    return {"item": item, "quantidade": str(quantidade), "base": base, "custo": str(custo), "origem": origem}


def _qtd(valor: Decimal, base: str) -> str:
    n = valor.quantize(Decimal("0.1")).normalize()
    return f"{n:f} {base}".replace(".", ",")


def _limpar_link(link: str) -> str:
    return (link or "").strip().split("#")[0].rstrip("/.,;)")
