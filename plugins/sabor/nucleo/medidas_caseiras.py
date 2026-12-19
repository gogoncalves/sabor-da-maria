"""Conversões aproximadas entre unidade, volume e peso.

São médias de cozinha. Sempre que uma delas entra na conta, o resultado avisa.
Valor: gramas por 1 unidade (un) ou por 1 ml.
"""

from decimal import Decimal

from .texto import palavras

_TABELA = [
    ("ovo", "un", "50"), ("cebola", "un", "150"), ("tomate", "un", "120"), ("batata", "un", "150"),
    ("alho", "un", "5"),
    ("farinha trigo", "ml", "0.5"), ("farinha mandioca", "ml", "0.6"), ("polenta fuba", "ml", "0.6"),
    ("acucar", "ml", "0.75"), ("sal", "ml", "1.2"), ("arroz branco", "ml", "0.8"),
    ("feijao carioquinha", "ml", "0.8"), ("feijao preto", "ml", "0.8"),
    ("manteiga", "ml", "0.95"), ("queijo parmesao", "ml", "0.4"), ("queijo mussarela", "ml", "0.45"),
    ("leite ninho", "ml", "0.45"), ("canela", "ml", "0.5"), ("acafrao", "ml", "0.5"),
    ("salsinha", "ml", "0.25"), ("caldo carne", "ml", "0.8"), ("amendoa", "ml", "0.4"),
    ("chantilly", "ml", "1"), ("oleo soja", "ml", "0.92"), ("azeite", "ml", "0.92"),
    ("leite integral", "ml", "1.03"), ("aceto", "ml", "1.05"), ("alcaparra", "ml", "0.6"),
]


def gramas_por(ingrediente: str, base: str) -> Decimal | None:
    nome = palavras(ingrediente)
    for chave, de, gramas in _TABELA:
        if de == base and palavras(chave) <= nome:
            return Decimal(gramas)
    return None
