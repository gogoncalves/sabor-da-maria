"""Uma conversa inteira entre a Sabor e uma Dona Maria simulada. Roda num processo só para ela."""

import json
import os
import statistics
import sys
import time
from pathlib import Path

PEDIDO = (
    "Você interpreta a Dona Maria, cozinheira que vai abrir um delivery e conversa pelo celular com uma consultora. "
    "Sua história: {historia}\n"
    "Regras: escreva como ela falaria, em uma ou duas frases curtas. Seja fiel à história e nunca diga que tem "
    "algo que a história nega. Não entregue tudo de uma vez. Se perguntarem quanto custa um ingrediente no mercado, "
    "dê um preço realista de embalagem pequena. Aceite um prato quando gostar e escolha um preço quando mostrarem "
    "as opções. Se perguntarem de um utensílio comum que a história não cita (forminha, assadeira, panela, tigela), "
    "diga que tem. Não saia da conversa para ir conferir algo. Quando um prato estiver no cardápio com preço escolhido, agradeça e termine com a palavra FIM."
)
ABERTURA = "Comece a conversa se apresentando e dizendo o que quer."


def main(nome: str, pasta: str, turnos: int) -> None:
    destino = Path(pasta)
    os.environ["SABOR_ESTADO"] = str(destino / f"{nome}.estado.json")
    from agent.auxiliary_client import call_llm, extract_content_or_reasoning
    from hermes_cli.config import load_config
    from hermes_cli.runtime_provider import resolve_runtime_provider
    from run_agent import AIAgent

    import verificacoes

    config = load_config()
    modelo = os.environ.get("SABOR_MODELO") or config["model"]["default"]
    if os.environ.get("SABOR_BASE_URL"):
        acesso = {"provider": "custom", "base_url": os.environ["SABOR_BASE_URL"], "api_key": "local"}
    else:
        r = resolve_runtime_provider(requested=config["model"]["provider"])
        acesso = {k: r.get(k) for k in ("provider", "base_url", "api_key", "api_mode")}
    personagem = json.loads((Path(__file__).parent / "personagens.json").read_text("utf-8"))[nome]
    sabor = AIAgent(model=modelo, **acesso, quiet_mode=True, skip_memory=True, skip_context_files=True,
                    load_soul_identity=True, skip_background_review=True, max_iterations=40, platform="cli",
                    enabled_toolsets=["web", "skills", "sabor"])

    def maria(conversa: list[dict]) -> str:
        papeis = [{"role": "assistant" if m["quem"] == "maria" else "user", "content": m["texto"]} for m in conversa]
        resposta = call_llm(**acesso, model=modelo, max_tokens=2000, messages=[
            {"role": "system", "content": PEDIDO.format(historia=personagem["historia"])},
            {"role": "user", "content": ABERTURA}, *papeis])
        return extract_content_or_reasoning(resposta).strip()

    conversa, historico, tempos = [], [], []
    for _ in range(turnos):
        fala = maria(conversa)
        acabou = "FIM" in fala.split()[-1:] or fala.rstrip(".!").endswith("FIM")
        fala = fala.replace("FIM", "").strip()
        if fala:
            conversa.append({"quem": "maria", "texto": fala})
        if not fala:
            break
        inicio = time.monotonic()
        r = sabor.run_conversation(fala, conversation_history=historico)
        tempos.append(time.monotonic() - inicio)
        historico = r["messages"]
        conversa.append({"quem": "sabor", "texto": r["final_response"] or ""})
        if acabou:
            break

    estado = json.loads((destino / f"{nome}.estado.json").read_text("utf-8"))
    notas = verificacoes.conferir(estado, conversa, verificacoes.texto_das_ferramentas(historico), personagem)
    uso = {k: getattr(sabor, f"session_{k}", 0) for k in
           ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "api_calls")}
    medidas = {**uso, "custo_usd": round(getattr(sabor, "session_estimated_cost_usd", 0.0), 4),
               "respostas": len(tempos), "segundos_por_resposta": round(statistics.median(tempos), 1) if tempos else 0,
               "ferramentas": sum(1 for m in historico if m.get("role") == "tool")}
    (destino / f"{nome}.json").write_text(json.dumps(
        {"modelo": modelo, "notas": notas, "medidas": medidas, "conversa": conversa}, ensure_ascii=False, indent=1),
        "utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
