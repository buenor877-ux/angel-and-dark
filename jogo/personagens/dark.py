"""Dark, o personagem da escuridão.

Movimento herdado de Personagem, igual ao da Angel (decisão de 28/11).
Ataques (Parte 11, config/poderes.toml): raio negro (atravessa a linha toda) e
poder da escuridão (esfera que vira buraco negro). Poderes de cenário
(supervelocidade e sombras) vêm na Parte 12.
"""

import pygame

from jogo.personagens.personagem import Personagem

COR_SOMBRA = (60, 24, 96)
COR_BRILHO = (170, 90, 255)


class Dark(Personagem):
    nome = "Dark"
    chave = "dark"
    cor_energia = COR_BRILHO  # violeta

    def desenhar_poder(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """Sombra violeta em volta dele e "fumaça" subindo, enquanto usa um poder (docs/05)."""
        p = self.tempo_poder / self.cfg_visual["tempo_poder"]
        pygame.draw.rect(tela, COR_BRILHO, rect.inflate(8, 8))
        pygame.draw.rect(tela, COR_SOMBRA, rect.inflate(4, 4))
        for i, dx in enumerate((-10, 2, 12)):  # fiapos de fumaça saindo da barra do sobretudo
            altura = round(10 + 8 * p) + i * 3
            pygame.draw.rect(
                tela, COR_SOMBRA, (rect.centerx + dx - 3, rect.bottom - 4, 6, altura // 2)
            )
            pygame.draw.rect(
                tela, COR_BRILHO, (rect.centerx + dx - 1, rect.top - altura // 2, 3, altura // 3)
            )
