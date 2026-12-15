"""Arqueiro, da Fase 2 Medieval (Parte 22, docs/09).

Fica parado no alto e atira **flechas em arco** no jogador. Antes de cada flecha,
ele puxa o arco brilhando (o aviso). A flecha é o mesmo projétil das sementes, com
gravidade: dá para rebater com o soco da Angel ou sugar com o buraco negro, e o
vento da fase leva a flecha junto.
"""

import math
from enum import Enum

import pygame

from jogo.inimigos.inimigo import Inimigo
from jogo.projeteis import Projetil


class EstadoArqueiro(Enum):
    ESPERA = "espera"
    MIRA = "mira"  # puxando o arco (o aviso)


def desenhar_flecha(direcao: int, cfg: dict) -> pygame.Surface:
    """A flecha (por código, até a arte vir): haste, ponta e penas."""
    w, h = cfg["largura"] + 6, 9
    img = pygame.Surface((w, h))
    img.fill((255, 0, 255))
    img.set_colorkey((255, 0, 255))
    meio = h // 2
    pygame.draw.line(img, (120, 84, 50), (2, meio), (w - 6, meio), 2)  # haste
    pygame.draw.polygon(img, (200, 200, 210), [(w - 7, 1), (w - 1, meio), (w - 7, h - 2)])
    pygame.draw.line(img, (230, 230, 230), (0, 1), (5, meio), 2)  # penas
    pygame.draw.line(img, (230, 230, 230), (0, h - 2), (5, meio), 2)
    return img if direcao > 0 else pygame.transform.flip(img, True, False)


class Arqueiro(Inimigo):
    chave = "arqueiro"

    def reiniciar(self) -> None:
        super().reiniciar()
        self.estado = EstadoArqueiro.ESPERA
        self.cronometro = self.cfg["tempo_espera"]

    def perto(self, alvo: pygame.Rect) -> bool:
        dx = abs(alvo.centerx - self.rect.centerx)
        dy = abs(alvo.centery - self.rect.centery)
        return dx <= self.cfg["distancia_ativacao"] and dy <= self.cfg["altura_ativacao"]

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.vel_x = 0.0  # arqueiro não anda
        if not self.perto(alvo):
            return  # longe: espera parado, sem gastar o relógio
        self.olhando = 1 if alvo.centerx > self.rect.centerx else -1  # vira para o jogador
        self.cronometro -= dt
        if self.cronometro > 0:
            return
        if self.estado == EstadoArqueiro.ESPERA:
            self.estado = EstadoArqueiro.MIRA
            self.cronometro = self.cfg["tempo_aviso"]
            self.sons.append("inimigos/arco")
        else:
            self.atirar(alvo)
            self.estado = EstadoArqueiro.ESPERA
            self.cronometro = self.cfg["tempo_espera"]

    def _mover(self, dt: float, solidos: list[pygame.Rect]) -> None:
        """Não anda nem cai: fica onde foi posto no Tiled (até em cima de uma tábua de
        mão única, que os inimigos não pisam)."""

    def atirar(self, alvo: pygame.Rect) -> None:
        """Flecha em arco que cai nos pés do jogador (como os frutos da Árvore)."""
        cfg = self.cfg["flecha"]
        x0, y0 = self.rect.centerx + self.olhando * 12, self.rect.top + 10
        vy, g = cfg["velocidade_y"], cfg["gravidade"]
        queda = alvo.centery - y0
        disc = vy * vy + 2 * g * queda
        tempo = (-vy + math.sqrt(disc)) / g if disc > 0 else 0.8
        vx = (alvo.centerx - x0) / max(tempo, 0.2)
        vx = max(-cfg["velocidade_max"], min(cfg["velocidade_max"], vx))
        flecha = Projetil(
            (x0, y0),
            (vx, vy),
            (cfg["largura"], cfg["altura"]),
            tuple(cfg["cor"]),
            gravidade=g,
            alcance=cfg["alcance"],
        )
        direcao = 1 if vx >= 0 else -1
        if self.folha is not None and self.folha.tem("flecha"):
            flecha.imagem = self.folha.quadro("flecha", 0, direcao)
        else:
            flecha.imagem = desenhar_flecha(direcao, cfg)
        self.disparos.append(flecha)
        self.sons.append("inimigos/flecha")

    @property
    def avisando(self) -> bool:
        return self.estado == EstadoArqueiro.MIRA

    # ---------- desenho ----------

    def animacao(self) -> tuple[str, int]:
        if self.estado == EstadoArqueiro.MIRA:  # puxa o arco: 1º quadro e depois o 2º
            return "mirando", 0 if self.cronometro > self.cfg["tempo_aviso"] / 2 else 1
        return "parado", int(self.tempo_animacao * self.cfg["quadros_por_segundo"])

    # (sem sprite, o arqueiro é desenhado por código, abaixo)

    def cor_atual(self) -> tuple:
        if self.estado == EstadoArqueiro.MIRA and int(self.cronometro * 16) % 2 == 0:
            return tuple(self.cfg["cor_aviso"])
        return self.cor

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        cfg = self.cfg
        frente = 1 if self.olhando > 0 else -1
        # Capuz: um triângulo em cima, mais escuro.
        topo = [
            (rect.left + 2, rect.top + 14),
            (rect.centerx, rect.top - 6),
            (rect.right - 2, rect.top + 14),
        ]
        pygame.draw.polygon(tela, tuple(cfg["cor_capuz"]), topo)
        olho = rect.right - 12 if frente > 0 else rect.left + 8
        pygame.draw.rect(tela, (20, 20, 20), (olho, rect.top + 12, 4, 4))
        # O arco na frente: mais curvo enquanto mira (a corda puxada).
        x = rect.right + 2 if frente > 0 else rect.left - 2
        curva = 14 if self.estado == EstadoArqueiro.MIRA else 8
        arco = pygame.Rect(0, 0, curva, 34)
        arco.center = (x, rect.centery)
        inicio, fim = (-math.pi / 2, math.pi / 2) if frente > 0 else (math.pi / 2, 3 * math.pi / 2)
        pygame.draw.arc(tela, tuple(cfg["cor_arco"]), arco, inicio, fim, 3)
        corda_x = x - frente * (curva // 2 if self.estado == EstadoArqueiro.MIRA else 0)
        pygame.draw.line(tela, (230, 230, 220), (x, arco.top + 2), (corda_x, rect.centery), 1)
        pygame.draw.line(tela, (230, 230, 220), (x, arco.bottom - 2), (corda_x, rect.centery), 1)
