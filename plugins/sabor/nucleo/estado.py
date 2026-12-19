"""Guarda em disco o que já foi combinado com a Dona Maria."""

import json
import os
import tempfile
from pathlib import Path

VAZIO = {
    "versao": 1, "falas": [], "links": [], "paginas": {}, "cozinha": {}, "pesos": {}, "precos_compra": {},
    "pratos": {}, "ordem_aceitos": [], "proximo_id": 1,
}
MAX_FALAS = 400
MAX_LINKS = 400
MAX_PAGINAS = 20


class Estado:
    def __init__(self, caminho: str | Path):
        self.caminho = Path(caminho).expanduser()
        self.dados = json.loads(json.dumps(VAZIO))
        if self.caminho.is_file():
            self.dados.update(json.loads(self.caminho.read_text("utf-8")))

    def salvar(self) -> None:
        self.dados["falas"] = self.dados["falas"][-MAX_FALAS:]
        self.dados["links"] = self.dados["links"][-MAX_LINKS:]
        self.dados["paginas"] = dict(list(self.dados["paginas"].items())[-MAX_PAGINAS:])
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        fd, temporario = tempfile.mkstemp(dir=self.caminho.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.dados, f, ensure_ascii=False, indent=1)
        os.replace(temporario, self.caminho)
