"""O que uma receita exige da cozinha, mesmo quando o modelo esquece de declarar."""

import re

from .texto import normalizar

TIPOS = ("equipamento", "tecnica", "limite")

LIMITES = {
    "gas": "O gás do fogão dá conta da produção, ou o botijão costuma acabar e pesar no bolso?",
    "energia": "A energia da casa aguenta os aparelhos ligados juntos, sem cair o disjuntor?",
    "geladeira": "Tem espaço livre na geladeira ou no freezer para guardar o que for produzido?",
    "tempo": "Quantos minutos, no máximo, a senhora consegue dedicar a cada fornada ou panelada?",
}

_COM_ACENTO = {
    "fogao": "fogão", "panela de pressao": "panela de pressão", "micro ondas": "micro-ondas",
    "fritura por imersao": "fritura por imersão",
}

_SINONIMOS = {
    "microondas": "micro ondas", "forno de microondas": "micro ondas", "forno de micro ondas": "micro ondas",
    "forno a gas": "forno", "forno eletrico": "forno", "forno convencional": "forno",
    "fogao a gas": "fogao", "cooktop": "fogao", "boca de fogao": "fogao",
    "air fryer": "airfryer", "fritadeira eletrica": "airfryer",
    "mixer": "liquidificador ou mixer", "liquidificador": "liquidificador ou mixer",
    "freezer": "geladeira", "refrigerador": "geladeira", "espaco na geladeira": "geladeira",
    "fritar": "fritura por imersao", "fritura": "fritura por imersao",
    "botijao": "gas", "eletricidade": "energia", "tempo por fornada": "tempo",
}

_PISTAS = [
    (r"\b(pre ?aquec\w* o forno|ao forno|no forno|forno)\b", "equipamento", "forno"),
    (r"\bpanela de pressao\b", "equipamento", "panela de pressao"),
    (r"\b(liquidificador|mixer)\b", "equipamento", "liquidificador ou mixer"),
    (r"\bbatedeira\b", "equipamento", "batedeira"),
    (r"\bprocessador\b", "equipamento", "processador"),
    (r"\b(air ?fryer|fritadeira eletrica)\b", "equipamento", "airfryer"),
    (r"\bmicro ?ondas\b", "equipamento", "micro ondas"),
    (r"\b(frigideira|refog\w+|doure|fogo (baixo|medio|alto)|ferv\w+|cozinhe)\b", "equipamento", "fogao"),
    (r"\b(oleo quente|por imersao|frite em oleo)\b", "tecnica", "fritura por imersao"),
    (r"\bbanho maria\b", "tecnica", "banho maria"),
    (r"\b(sov\w+)\b", "tecnica", "sovar massa"),
    (r"\b(claras em neve)\b", "tecnica", "claras em neve"),
    (r"\b(empan\w+)\b", "tecnica", "empanar"),
    (r"\b(geladeira|gelar|gele|refriger\w+|freezer|congel\w+)\b", "limite", "geladeira"),
]


def canonico(item: str) -> str:
    chave = normalizar(item)
    return _SINONIMOS.get(chave, chave)


def detectar(modo_preparo: str) -> list[tuple[str, str]]:
    texto = re.sub(r"\bforno de micro ?ondas\b", "micro ondas", normalizar(modo_preparo))
    texto = re.sub(r"\btemperatura da geladeira\b", "", texto)
    return list(dict.fromkeys((t, i) for padrao, t, i in _PISTAS if re.search(padrao, texto)))


def pergunta(tipo: str, item: str, prato: str) -> str:
    item = _COM_ACENTO.get(item, item)
    if tipo == "limite":
        return LIMITES[item]
    if tipo == "tecnica":
        return f"Para fazer {prato} precisa de: {item}. A senhora já faz isso com segurança?"
    return f"Para fazer {prato} precisa de: {item}. A senhora tem e está funcionando?"
