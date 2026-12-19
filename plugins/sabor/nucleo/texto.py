import re
import unicodedata

_VAZIAS = {"de", "da", "do", "das", "dos", "em", "e", "a", "o", "com", "para", "tipo"}


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", sem_acento.lower()))


def palavras(texto: str) -> frozenset[str]:
    return frozenset(_singular(p) for p in normalizar(texto).split() if p not in _VAZIAS)


def _singular(palavra: str) -> str:
    if palavra == "mucarela":
        return "mussarela"
    if palavra.endswith("oes"):
        return palavra[:-3] + "ao"
    return palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra
