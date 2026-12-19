class ErroDeUso(Exception):
    """Algo que o agente pode resolver perguntando ou corrigindo a chamada."""

    def __init__(self, mensagem: str, **detalhes):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes
