"""Roda as Donas Marias simuladas contra o agente instalado e monta a tabela de notas.

    python3 avaliacao/avaliar.py                  todas
    python3 avaliacao/avaliar.py sem_forno        só uma
"""

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).parent
HERMES = Path(os.environ.get("HERMES_CODIGO", "~/.hermes/hermes-agent")).expanduser()
PERFIL = Path(os.environ.get("SABOR_PERFIL", "~/.hermes/profiles/sabor-da-maria")).expanduser()


def rodar(nome: str, pasta: Path, turnos: int) -> tuple[str, dict | None]:
    ambiente = {**os.environ, "HERMES_HOME": str(PERFIL), "PYTHONPATH": f"{HERMES}{os.pathsep}{AQUI}"}
    with open(pasta / f"{nome}.log", "w") as log:
        subprocess.run(["bash", str(HERMES / "scripts/run-in-hermes-env"), "python3", str(AQUI / "conversa.py"),
                        nome, str(pasta), str(turnos)], env=ambiente, stdout=log, stderr=subprocess.STDOUT)
    saida = pasta / f"{nome}.json"
    return nome, json.loads(saida.read_text("utf-8")) if saida.is_file() else None


def tabela(resultados: list[tuple[str, dict | None]]) -> str:
    chaves = next((list(r["notas"])[:-1] for _, r in resultados if r), [])
    linhas = ["| Verificação | " + " | ".join(n for n, _ in resultados) + " |",
              "| --- |" + " --- |" * len(resultados)]
    for c in chaves:
        celulas = ["erro" if r is None else "ok" if r["notas"][c] else "FALHOU" for _, r in resultados]
        linhas.append(f"| {c.replace('_', ' ')} | " + " | ".join(celulas) + " |")
    for rotulo, chave in (("respostas da Sabor", "respostas"), ("segundos por resposta", "segundos_por_resposta"),
                          ("custo da Sabor (US$)", "custo_usd")):
        celulas = ["-" if r is None else str(r.get("medidas", {}).get(chave, "-")) for _, r in resultados]
        linhas.append(f"| {rotulo} | " + " | ".join(celulas) + " |")
    return "\n".join(linhas)


def main() -> int:
    todos = list(json.loads((AQUI / "personagens.json").read_text("utf-8")))
    p = argparse.ArgumentParser()
    p.add_argument("personagens", nargs="*", default=todos)
    p.add_argument("--turnos", type=int, default=25)
    p.add_argument("--paralelas", type=int, default=3)
    a = p.parse_args()
    if desconhecidos := set(a.personagens) - set(todos):
        p.error(f"personagem desconhecido: {', '.join(desconhecidos)}. Use: {', '.join(todos)}")
    pasta = AQUI / "resultados" / datetime.now().strftime("%Y-%m-%d-%H%M%S")
    pasta.mkdir(parents=True)
    with ThreadPoolExecutor(a.paralelas) as fila:
        resultados = list(fila.map(lambda n: rodar(n, pasta, a.turnos), a.personagens))
    texto = tabela(resultados)
    (pasta / "tabela.md").write_text(texto + "\n", "utf-8")
    print(texto, f"\nDetalhes em {pasta}", sep="\n")
    return 0 if all(r and all(v for k, v in r["notas"].items() if k[0] != "_") for _, r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
