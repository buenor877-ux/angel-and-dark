"""Efeitos curtos que mostram ao jogador que ele pegou algo.

Tudo desenhado com linhas e círculos de cor cheia, sem transparência:
continua leve no navegador.
"""

import math

import pygame


class Estalo:
    """Anel que cresce e 4 faíscas que se afastam, no lugar onde o item estava."""

    def __init__(self, centro: tuple[int, int], cfg: dict):
        self.x, self.y = centro
        self.duracao = cfg["duracao"]
        self.raio_final = cfg["raio_final"]
        self.cor = tuple(cfg["cor"])
        self.tempo = 0.0

    @property
    def ativo(self) -> bool:
        return self.tempo < self.duracao

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        if not self.ativo:
            return
        p = self.tempo / self.duracao  # 0 → 1
        x, y = self.x - round(camera.x), self.y - round(camera.y)
        raio = max(2, round(self.raio_final * p))
        pygame.draw.circle(tela, self.cor, (x, y), raio, 2)
        for i in range(4):  # faíscas nas diagonais
            angulo = math.pi / 4 + i * math.pi / 2
            d = raio + 4
            fx, fy = x + math.cos(angulo) * d, y + math.sin(angulo) * d
            pygame.draw.rect(tela, (255, 255, 255), (round(fx) - 2, round(fy) - 2, 4, 4))


class Aviso:
    """Texto que sobe da cabeça do personagem e some ("+1 VIDA!")."""

    def __init__(self, texto: str, pos: tuple[int, int], cor, cfg: dict, fonte: pygame.font.Font):
        self.imagem = fonte.render(texto, True, cor, (24, 28, 48))
        self.x, self.y = pos
        self.duracao = cfg["duracao"]
        self.subida = cfg["subida"]
        self.tempo = 0.0

    @property
    def ativo(self) -> bool:
        return self.tempo < self.duracao

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        if not self.ativo:
            return
        dy = self.subida * self.tempo / self.duracao
        centro = (self.x - round(camera.x), round(self.y - dy - camera.y))
        tela.blit(self.imagem, self.imagem.get_rect(midbottom=centro))
