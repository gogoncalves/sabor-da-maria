"""Liga o núcleo do Sabor da Maria ao Hermes: ferramentas, escuta e contexto por turno."""

from .ferramentas import registrar


def register(ctx):
    registrar(ctx)
