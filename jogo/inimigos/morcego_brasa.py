"""Morcego de brasa, da Fase 3 Vulcão (Parte 29, docs/10).

Zigue-zague no teto da caverna. Quando o jogador passa embaixo dele, **para no ar e brilha
laranja** (aviso) e depois **mergulha em linha reta** até onde o jogador estava. Depois
sobe devagar de volta ao teto: a hora fácil de acertar.
"""

import math
from enum import Enum

import pygame

from jogo.inimigos.inimigo import Inimigo


class EstadoMorcego(Enum):
    ZIGUEZAGUE = "ziguezague"
    AVISO = "aviso"  # parado no ar, brilhando
    MERGULHA = "mergulha"
    VOLTA = "volta"


class MorcegoBrasa(Inimigo):
    chave = "morcego_brasa"

    def reiniciar(self) -> None:
        super().reiniciar()
        self.rect.midtop = (self.area.centerx, self.area.top)
        self.x, self.y = float(self.rect.x), float(self.rect.y)
        self.estado = EstadoMorcego.ZIGUEZAGUE
        self.cronometro = 0.0
        self.descanso = self.cfg["descanso"]  # logo ao nascer, ainda não mergulha
        self.alvo = (0.0, 0.0)
        self.vel_x = self.olhando * self.cfg["velocidade_x"]
        self.sentido_y = 1

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.descanso = max(0.0, self.descanso - dt)
        if self.estado == EstadoMorcego.ZIGUEZAGUE:
            embaixo = alvo.top > self.rect.bottom
            perto = abs(alvo.centerx - self.rect.centerx) <= self.cfg["distancia_visao"]
            if self.descanso <= 0 and embaixo and perto and self.area.colliderect(alvo):
                self.estado = EstadoMorcego.AVISO
                self.cronometro = self.cfg["tempo_aviso"]
        elif self.estado == EstadoMorcego.AVISO:
            self.cronometro -= dt
            if self.cronometro <= 0:
                self.estado = EstadoMorcego.MERGULHA
                self.alvo = (float(alvo.centerx), float(alvo.centery))
                self.olhando = 1 if alvo.centerx > self.rect.centerx else -1
                self.sons.append("inimigos/mergulho")

    def _mover(self, dt: float, solidos: list[pygame.Rect]) -> None:
        """Voa sem gravidade: zigue-zague, mergulho em linha e subida de volta."""
        self.bateu = False
        e, cfg = self.estado, self.cfg
        if e == EstadoMorcego.ZIGUEZAGUE:
            self._zigue_zague(dt)
        elif e == EstadoMorcego.MERGULHA:
            chegou = self._voar_ate(self.alvo, cfg["velocidade_mergulho"], dt)
            bateu = self.rect.collidelist(solidos) != -1
            if chegou or bateu or not self.area.contains(self.rect):
                self.rect.clamp_ip(self.area)
                self.x, self.y = float(self.rect.x), float(self.rect.y)
                self.estado = EstadoMorcego.VOLTA
        elif e == EstadoMorcego.VOLTA:
            teto = (self.rect.centerx, self.area.top + self.rect.height / 2)
            if self._voar_ate(teto, cfg["velocidade_volta"], dt):
                self.estado = EstadoMorcego.ZIGUEZAGUE
                self.descanso = cfg["descanso"]

    def _zigue_zague(self, dt: float) -> None:
        cfg, a = self.cfg, self.area
        self.x += self.vel_x * dt
        self.y += self.sentido_y * cfg["velocidade_y"] * dt
        self.rect.topleft = (round(self.x), round(self.y))
        if self.rect.left <= a.left or self.rect.right >= a.right:
            self.olhando = 1 if self.rect.left <= a.left else -1
            self.vel_x = self.olhando * cfg["velocidade_x"]
        fundo = a.top + cfg["amplitude"]
        if self.rect.top <= a.top:
            self.sentido_y = 1
        elif self.rect.top >= fundo:
            self.sentido_y = -1
        self.rect.clamp_ip(a)
        self.x, self.y = float(self.rect.x), float(self.rect.y)

    def _voar_ate(self, ponto: tuple[float, float], velocidade: float, dt: float) -> bool:
        cx, cy = self.x + self.rect.width / 2, self.y + self.rect.height / 2
        dx, dy = ponto[0] - cx, ponto[1] - cy
        distancia = math.hypot(dx, dy)
        passo = velocidade * dt
        if distancia <= passo:
            self.x, self.y = ponto[0] - self.rect.width / 2, ponto[1] - self.rect.height / 2
            self.rect.topleft = (round(self.x), round(self.y))
            return True
        self.x += dx / distancia * passo
        self.y += dy / distancia * passo
        self.rect.topleft = (round(self.x), round(self.y))
        return False

    @property
    def avisando(self) -> bool:
        return self.estado == EstadoMorcego.AVISO

    # ---------- desenho ----------

    def cor_atual(self) -> tuple:
        if self.estado == EstadoMorcego.AVISO and int(self.tempo_animacao * 14) % 2 == 0:
            return tuple(self.cfg["cor_brilho"])  # brilha laranja: vai mergulhar
        return self.cor

    def onde_desenhar(self, quadro: pygame.Surface, rect: pygame.Rect) -> pygame.Rect:
        return quadro.get_rect(center=rect.center)

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        cfg = self.cfg
        mergulhando = self.estado == EstadoMorcego.MERGULHA
        bate = round(math.sin(self.tempo_animacao * 22) * 6)
        for lado in (-1, 1):  # asas: fechadas no mergulho, batendo no resto
            base = rect.centerx + lado * 4
            ponta_y = rect.centery + (8 if mergulhando else -6 + bate)
            ponta_x = base + lado * (4 if mergulhando else 16)
            pygame.draw.polygon(
                tela,
                tuple(cfg["cor_asa"]),
                [(base, rect.centery - 2), (ponta_x, ponta_y), (base, rect.bottom - 2)],
            )
        for lado in (-1, 1):
            pygame.draw.rect(
                tela, tuple(cfg["cor_olho"]), (rect.centerx + lado * 4 - 1, rect.top + 4, 3, 3)
            )
