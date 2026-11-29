"""Tradução do teclado em comandos do jogo.

O personagem não sabe quais teclas existem: ele só recebe "esquerda", "pular" etc.
Assim dá para trocar teclas, ligar um controle de videogame ou simular comandos
nos testes sem mexer no personagem.
"""

from dataclasses import dataclass

import pygame

TECLAS_ESQUERDA = (pygame.K_LEFT, pygame.K_a)
TECLAS_DIREITA = (pygame.K_RIGHT, pygame.K_d)
TECLAS_PULO = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)
# Ataques: J/K para quem joga com A/D, Z/X para quem joga com as setas.
TECLAS_ATAQUE1 = (pygame.K_j, pygame.K_z)
TECLAS_ATAQUE2 = (pygame.K_k, pygame.K_x)
# Poderes de cenário: L/Shift e S/seta para baixo.
TECLAS_PODER1 = (pygame.K_l, pygame.K_LSHIFT, pygame.K_RSHIFT)
TECLAS_PODER2 = (pygame.K_s, pygame.K_DOWN)


@dataclass
class Comandos:
    esquerda: bool = False
    direita: bool = False
    pulo_apertado: bool = False  # verdadeiro só no quadro em que a tecla desceu
    pulo_segurado: bool = False  # verdadeiro enquanto a tecla está pressionada
    ataque1: bool = False  # só no quadro em que a tecla desceu (um aperto = um ataque)
    ataque2: bool = False
    poder1_apertado: bool = False  # poderes de cenário: "apertado" para os de um toque
    poder1_segurado: bool = False  # e "segurado" para os que ficam ligados (velocidade, sombra)
    poder2_apertado: bool = False
    poder2_segurado: bool = False


def _apertou(eventos: list[pygame.event.Event], teclas: tuple) -> bool:
    return any(e.type == pygame.KEYDOWN and e.key in teclas for e in eventos)


def ler_comandos(eventos: list[pygame.event.Event]) -> Comandos:
    teclas = pygame.key.get_pressed()
    return Comandos(
        esquerda=any(teclas[t] for t in TECLAS_ESQUERDA),
        direita=any(teclas[t] for t in TECLAS_DIREITA),
        pulo_apertado=any(e.type == pygame.KEYDOWN and e.key in TECLAS_PULO for e in eventos),
        pulo_segurado=any(teclas[t] for t in TECLAS_PULO),
        ataque1=_apertou(eventos, TECLAS_ATAQUE1),
        ataque2=_apertou(eventos, TECLAS_ATAQUE2),
        poder1_apertado=_apertou(eventos, TECLAS_PODER1),
        poder1_segurado=any(teclas[t] for t in TECLAS_PODER1),
        poder2_apertado=_apertou(eventos, TECLAS_PODER2),
        poder2_segurado=any(teclas[t] for t in TECLAS_PODER2),
    )
