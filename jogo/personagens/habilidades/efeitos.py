"""Peças de desenho dos poderes (Parte 15): brilho, faíscas e estrelinhas.

O brilho usa **soma de cores** (`BLEND_RGB_ADD`): a luz clareia o que está atrás,
como luz de verdade. Não é transparência por pixel (que é lenta na web): a imagem
do brilho tem fundo preto, e somar preto não muda nada.

As imagens de brilho são feitas uma vez para cada (raio, cor) e guardadas.
As faíscas não guardam estado: a posição sai do tempo e de um sorteio com semente
fixa, então o mesmo instante desenha sempre a mesma coisa (fácil de testar).
"""

import math
import random
from functools import cache

import pygame


@cache
def _imagem_brilho(raio: int, cor: tuple[int, int, int]) -> pygame.Surface:
    """Um círculo que vai do `cor` no centro até preto na borda."""
    imagem = pygame.Surface((raio * 2 + 1, raio * 2 + 1))
    imagem.fill((0, 0, 0))
    for r in range(raio, 0, -1):
        forca = (1 - r / raio) ** 1.6  # cai rápido: o miolo forte, a borda suave
        tom = tuple(round(c * forca) for c in cor)
        pygame.draw.circle(imagem, tom, (raio, raio), r)
    return imagem


def brilho(tela: pygame.Surface, centro, raio: float, cor, forca: float = 1.0) -> None:
    """Clareia a tela em volta de `centro`, como uma luz. `forca` de 0 a 1."""
    raio = max(2, round(raio))
    if forca <= 0:
        return
    passos = 8  # a força é arredondada para reaproveitar as imagens guardadas
    f = max(1, min(passos, round(forca * passos))) / passos
    tom = tuple(round(c * f) for c in cor)
    imagem = _imagem_brilho(raio, tom)
    tela.blit(
        imagem,
        (round(centro[0]) - raio, round(centro[1]) - raio),
        special_flags=pygame.BLEND_RGB_ADD,
    )


def estrela(tela: pygame.Surface, centro, tamanho: float, cor) -> None:
    """Estrelinha de 4 pontas (o brilho da luz da Angel)."""
    x, y = round(centro[0]), round(centro[1])
    t = max(1, round(tamanho))
    fina = max(1, t // 3)
    pygame.draw.polygon(tela, cor, [(x - t, y), (x, y - fina), (x + t, y), (x, y + fina)])
    pygame.draw.polygon(tela, cor, [(x, y - t), (x + fina, y), (x, y + t), (x - fina, y)])


def faiscas(
    tela: pygame.Surface,
    centro,
    p: float,
    quantidade: int,
    alcance: float,
    cor,
    semente: int,
    tamanho: int = 3,
) -> None:
    """Faíscas saindo do `centro` para todos os lados. `p` de 0 (saindo) a 1 (sumindo)."""
    sorteio = random.Random(semente)
    for _ in range(quantidade):
        angulo = sorteio.uniform(0, 2 * math.pi)
        velocidade = sorteio.uniform(0.4, 1.0)
        d = alcance * velocidade * (1 - (1 - p) ** 2)  # sai rápido e freia
        x = centro[0] + math.cos(angulo) * d
        y = centro[1] + math.sin(angulo) * d + 18 * p * p  # cai um pouco (gravidade)
        lado = max(1, round(tamanho * (1 - p)))
        pygame.draw.rect(tela, cor, (round(x) - lado // 2, round(y) - lado // 2, lado, lado))
