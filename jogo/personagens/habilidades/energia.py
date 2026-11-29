"""Barra de energia dos poderes (aprovada em 26/11, docs/03).

Cada ataque gasta energia. Ela volta sozinha depois de um tempo sem atacar
(assim não dá para ficar atirando sem parar) e cada orbe pega dá um pouco.
"""


class Energia:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.maximo = cfg["maximo"]
        self.encher()

    def encher(self) -> None:
        self.valor = float(self.maximo)
        self.tempo_parado = 999.0  # tempo desde o último gasto
        self.tempo_aviso = 0.0  # tentou atacar sem energia: a barra pisca

    @property
    def fracao(self) -> float:
        return self.valor / self.maximo

    @property
    def avisando(self) -> bool:
        return self.tempo_aviso > 0

    def gastar(self, custo: float) -> bool:
        """Tira `custo` se tiver o bastante. Se não tiver, não gasta nada e avisa."""
        if self.valor < custo:
            self.tempo_aviso = self.cfg["tempo_aviso"]
            return False
        self.valor -= custo
        self.tempo_parado = 0.0
        return True

    def ganhar(self, quanto: float) -> None:
        self.valor = min(self.maximo, self.valor + quanto)

    def atualizar(self, dt: float) -> None:
        self.tempo_parado += dt
        self.tempo_aviso = max(0.0, self.tempo_aviso - dt)
        if self.tempo_parado >= self.cfg["espera"]:
            self.ganhar(self.cfg["recarga"] * dt)
