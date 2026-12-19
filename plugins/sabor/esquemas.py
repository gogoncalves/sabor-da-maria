"""O que o modelo enxerga de cada ferramenta."""

_FALA = {"type": "string", "description": "Trecho copiado palavra por palavra de uma mensagem da Dona Maria."}
_PRATO = {"type": "string", "description": "Id do prato, como p1."}
_QTD = {"type": "number", "description": "Quantidade, maior que zero."}
_UN = {"type": "string", "description": "g, kg, ml, L, un, xícara, colher de sopa ou colher de chá."}


def _esquema(nome: str, descricao: str, propriedades: dict | None = None, obrigatorias: list[str] | None = None):
    return {"name": nome, "description": descricao, "parameters": {
        "type": "object", "properties": propriedades or {}, "required": obrigatorias or [],
        "additionalProperties": False}}


ESQUEMAS = [
    _esquema("ver_situacao", "Mostra o que já se sabe da cozinha, os pratos, a lista de compras e o orçamento."),
    _esquema("ver_despensa", "Lista os ingredientes que ela ainda tem, com custo por grama, ml ou unidade."),
    _esquema("anotar_cozinha",
             "Guarda uma resposta da Dona Maria sobre equipamento, técnica ou limite da cozinha. "
             "Só aceita o que ela escreveu. Nunca deduza.",
             {"tipo": {"type": "string", "enum": ["equipamento", "tecnica", "limite"]},
              "item": {"type": "string", "description":
                       "Use o nome que veio na pendência. Para limite: gas, energia, geladeira ou tempo."},
              "disponivel": {"type": "boolean", "description": "true se ela tem, sabe fazer ou dá conta."},
              "fala": _FALA,
              "detalhe": {"type": "string", "description": "Observação curta, como 'só duas bocas'."},
              "minutos": {"type": "integer", "description": "Só para o limite tempo."}},
             ["tipo", "item", "disponivel", "fala"]),
    _esquema("informar_peso", "Guarda quanto pesa ou mede 1 unidade de um ingrediente, dito por ela.",
             {"ingrediente": {"type": "string"}, "quantidade": _QTD, "unidade": _UN, "fala": _FALA},
             ["ingrediente", "quantidade", "unidade", "fala"]),
    _esquema("cadastrar_prato",
             "Registra uma receita encontrada na web como candidata e compara com a despensa. "
             "Copie a receita como está na página; a escala ajusta o tamanho.",
             {"nome": {"type": "string"}, "link": {"type": "string", "description": "Página que você abriu com web_extract."},
              "porcoes": {"type": "integer", "description": "Quantas porções a receita original rende."},
              "tempo_minutos": {"type": "integer", "description": "Tempo total de uma fornada ou panelada."},
              "ingredientes": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                               "properties": {"nome": {"type": "string"}, "quantidade": _QTD, "unidade": _UN,
                                              "no_lugar_de": {"type": "string", "description":
                                                              "Só em troca: o ingrediente original da página."}},
                               "required": ["nome", "quantidade", "unidade"]}},
              "equipamentos": {"type": "array", "items": {"type": "string"}},
              "tecnicas": {"type": "array", "items": {"type": "string"}},
              "modo_preparo": {"type": "string", "description": "Os passos da página, resumidos sem omitir "
                               "forno, fritura, geladeira ou aparelho."},
              "escala": {"type": "number", "description": "2 dobra a receita, 0.5 faz metade. Padrão 1."}},
             ["nome", "link", "porcoes", "tempo_minutos", "ingredientes", "equipamentos", "tecnicas",
              "modo_preparo"]),
    _esquema("avaliar_prato", "Refaz a comparação com a despensa e diz o que ainda falta para aceitar o prato.",
             {"prato": _PRATO}, ["prato"]),
    _esquema("anotar_preco_compra",
             "Guarda o preço de um pacote que ela precisaria comprar. Exige a fala dela ou um link da busca.",
             {"ingrediente": {"type": "string"}, "quantidade": {**_QTD, "description": "Conteúdo de 1 pacote."},
              "unidade": _UN, "preco": {"type": "number", "description": "Preço do pacote em reais."},
              "fala": _FALA, "link": {"type": "string"}},
             ["ingrediente", "quantidade", "unidade", "preco"]),
    _esquema("aceitar_prato",
             "Coloca o prato no cardápio e reserva ingredientes e orçamento. Recusa se houver pendência. "
             "Use só quando a última mensagem dela disser que quer o prato.",
             {"prato": _PRATO, "fala": _FALA}, ["prato", "fala"]),
    _esquema("retirar_prato", "Descarta um candidato ou tira do cardápio, devolvendo ingredientes e orçamento.",
             {"prato": _PRATO, "motivo": {"type": "string"}}, ["prato"]),
    _esquema("propor_precos",
             "Calcula CMV, preço mínimo e três cenários de um prato aceito. Pode simular um preço que ela sugeriu.",
             {"prato": _PRATO, "preco_dela": {"type": "number"}}, ["prato"]),
    _esquema("escolher_preco", "Guarda o preço que ela escolheu na última mensagem.",
             {"prato": _PRATO, "preco": {"type": "number"}, "fala": _FALA}, ["prato", "preco", "fala"]),
]
