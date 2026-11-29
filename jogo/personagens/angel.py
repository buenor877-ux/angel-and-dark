"""Angel, a personagem da luz.

Movimento herdado de Personagem. Ataques (Parte 11, config/poderes.toml):
poder de luz (disparo rápido) e super força (soco que rebate sementes).
Poderes de cenário (teletransporte e super inteligência) vêm na Parte 12.
"""

import pygame

from jogo.personagens.personagem import Personagem

COR_ASA = (255, 246, 196)
COR_ASA_BORDA = (140, 210, 255)


class Angel(Personagem):
    nome = "Angel"
    chave = "angel"
    cor_energia = (255, 214, 92)  # dourado

    def desenhar_poder(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """Asas de luz atrás dela enquanto usa um poder (docs/05)."""
        abertura = min(1.0, self.tempo_poder / self.cfg_visual["tempo_poder"] * 2)
        largura = round(26 * abertura)
        ombro = rect.top + 10
        for lado in (-1, 1):
            base = rect.centerx + lado * 6
            ponta = (base + lado * (rect.width // 2 + largura), ombro - 14)
            asa = [
                (base, ombro),
                ponta,
                (base + lado * (rect.width // 2 + largura // 2), ombro + 22),
            ]
            pygame.draw.polygon(tela, COR_ASA, asa)
            pygame.draw.lines(tela, COR_ASA_BORDA, True, asa, 2)
