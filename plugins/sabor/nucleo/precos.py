"""CMV, preço mínimo e cenários. Fórmulas do enunciado: ela recebe 0,90·P; lucro = 0,90·P − CMV."""

from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

TAXA = Decimal("0.10")
RECEBE = 1 - TAXA
CENTAVO = Decimal("0.01")
DEGRAU = Decimal("0.50")

CENARIOS = [
    ("para entrar", Decimal("0.40"), "preço mais baixo, para a vizinhança experimentar"),
    ("equilibrado", Decimal("0.33"), "um terço do preço paga os ingredientes"),
    ("valorizado", Decimal("0.27"), "sobra mais por prato, pede foto e apresentação caprichadas"),
]


def centavos(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, ROUND_HALF_UP)


def reais(valor: Decimal, casas: int = 2) -> str:
    n = valor.quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)
    sinal, texto = ("-" if n < 0 else ""), f"{abs(n):,.{casas}f}"
    return f"{sinal}R$ {texto.replace(',', '_').replace('.', ',').replace('_', '.')}"


def preco_minimo(cmv: Decimal) -> Decimal:
    return (cmv / RECEBE).quantize(CENTAVO, ROUND_CEILING)


def simular(cmv: Decimal, preco: Decimal, porcoes: int | None = None) -> dict:
    taxa, lucro = preco * TAXA, preco * RECEBE - cmv
    saida = {
        "preco": reais(preco), "taxa_plataforma": reais(taxa), "ela_recebe": reais(preco * RECEBE),
        "cmv": reais(cmv), "lucro_por_porcao": reais(lucro), "da_prejuizo": lucro < 0,
        "cmv_sobre_preco": f"{centavos(cmv / preco * 100)}%".replace(".", ","),
        "conta": f"{reais(preco)} − {reais(taxa)} de taxa − {reais(cmv)} de ingredientes = {reais(lucro)}",
    }
    if porcoes:
        saida["resultado_da_receita_inteira"] = f"{porcoes} porções × {reais(lucro)} = {reais(lucro * porcoes)}"
    return saida


def cenarios(cmv: Decimal, porcoes: int | None = None) -> list[dict]:
    saida, anterior = [], Decimal(0)
    for nome, peso_cmv, ideia in CENARIOS:
        degraus = (cmv / peso_cmv / DEGRAU).to_integral_value(ROUND_CEILING)
        preco = max(degraus * DEGRAU, anterior + DEGRAU)
        saida.append({"cenario": nome, "ideia": ideia, **simular(cmv, preco, porcoes)})
        anterior = preco
    return saida
