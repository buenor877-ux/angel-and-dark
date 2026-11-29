"""Cipó: um pêndulo preso numa âncora, para se pendurar e balançar.

Ângulo 0 = cipó reto para baixo; ângulo positivo = ponta para a direita.
Quem segura fica a uma distância `raio` da âncora (onde agarrou), e o balanço
segue a física do pêndulo: a gravidade puxa de volta para o meio.

Como embalar: segurar a direção EM QUE o cipó já está indo empurra o balanço
(como num balanço de parquinho). Segurar a direção contrária não freia:
assim, quem segura uma direção só vai ganhando embalo para aquele lado.
"""

import math

import pygame


class Cipo:
    def __init__(self, ancora: tuple[int, int], comprimento: float, cfg: dict):
        self.cfg = cfg
        self.ancora = ancora
        self.comprimento = comprimento
        self.angulo_max = math.radians(cfg["angulo_max"])
        self.reiniciar()

    def reiniciar(self) -> None:
        self.angulo = 0.0
        self.vel_angular = 0.0
        self.raio = None  # onde está a mão de quem segura; None = ninguém segurando
        self.tempo = 0.0

    @property
    def segurado(self) -> bool:
        return self.raio is not None

    # ---------- geometria ----------

    def ponto(self, raio: float) -> tuple[float, float]:
        """Ponto do cipó a `raio` px da âncora, no ângulo de agora."""
        ax, ay = self.ancora
        return ax + raio * math.sin(self.angulo), ay + raio * math.cos(self.angulo)

    @property
    def ponta(self) -> tuple[float, float]:
        return self.ponto(self.comprimento)

    def velocidade(self) -> tuple[float, float]:
        """Velocidade (px/s) da mão de quem segura: perpendicular ao cipó."""
        r = self.raio or self.comprimento
        v = r * self.vel_angular
        return v * math.cos(self.angulo), -v * math.sin(self.angulo)

    def onde_pegar(self, rect: pygame.Rect) -> float | None:
        """Se o corpo encosta no cipó, a distância da âncora em que a mão fica. Senão, None.

        Procura de cima para baixo o primeiro trecho do cipó dentro do corpo:
        quem pula no meio do cipó agarra ali, quem pula na ponta agarra na ponta.
        """
        r = self.cfg["comprimento_min"]
        while r <= self.comprimento:
            if rect.collidepoint(self.ponto(r)):
                return float(r)
            r += 6
        return None

    # ---------- movimento ----------

    def pegar(self, raio: float, vel_x: float, vel_y: float) -> None:
        """Alguém agarrou: a velocidade de quem pulou vira o embalo do cipó."""
        self.raio = max(self.cfg["comprimento_min"], min(raio, self.comprimento))
        # Só conta a parte da velocidade que é "de lado" ao cipó (a que balança).
        lado = vel_x * math.cos(self.angulo) - vel_y * math.sin(self.angulo)
        self.vel_angular = lado / self.raio

    def soltar(self) -> None:
        self.raio = None

    def atualizar(self, dt: float, direcao: int = 0) -> None:
        """Um passo do pêndulo. `direcao` = -1, 0 ou 1: para onde quem segura empurra."""
        self.tempo += dt
        r = self.raio or self.comprimento
        acel = -(self.cfg["gravidade"] / r) * math.sin(self.angulo)
        acel -= self.cfg["amortecimento"] * self.vel_angular
        if self.segurado:
            indo = (self.vel_angular > 0) - (self.vel_angular < 0)
            if direcao and indo in (0, direcao):  # só empurra a favor do movimento
                acel += direcao * self.cfg["forca_balanco"] / r
        else:
            # Ninguém segurando: uma brisa leve faz o cipó balançar devagar.
            acel += self.cfg["brisa"] * math.sin(self.tempo * 1.3) / r
        self.vel_angular += acel * dt
        self.angulo += self.vel_angular * dt
        if abs(self.angulo) > self.angulo_max:  # chegou no limite: para ali e volta
            self.angulo = math.copysign(self.angulo_max, self.angulo)
            self.vel_angular = 0.0

    def desfazer(self, angulo: float) -> None:
        """Bateu em parede: volta ao ângulo de antes e perde o embalo."""
        self.angulo = angulo
        self.vel_angular = 0.0

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        cfg = self.cfg
        cx, cy = round(camera.x), round(camera.y)
        ax, ay = self.ancora[0] - cx, self.ancora[1] - cy
        px, py = self.ponta
        px, py = round(px) - cx, round(py) - cy
        g = cfg["grossura"]
        pygame.draw.line(tela, cfg["cor_borda"], (ax, ay), (px, py), g + 2)
        pygame.draw.line(tela, cfg["cor"], (ax, ay), (px, py), g)
        # Folhinhas alternando de lado ao longo do cipó.
        passo = cfg["folha_a_cada"]
        for n, r in enumerate(range(passo, int(self.comprimento), passo)):
            fx, fy = self.ponto(r)
            lado = 1 if n % 2 else -1
            folha = pygame.Rect(0, 0, 6, 4)
            folha.center = (round(fx) - cx + lado * 4, round(fy) - cy)
            pygame.draw.rect(tela, cfg["cor_folha"], folha)
        pygame.draw.circle(tela, cfg["cor_folha"], (px, py), g)  # pontinha de folha
