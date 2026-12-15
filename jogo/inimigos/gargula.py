"""Gárgula, da Fase 2 Medieval (Parte 22, docs/09).

Dorme grudada na parede de pedra (o canto de cima do território). Quando o jogador
passa embaixo, ela acorda (olhos acesos e asas abertas: o aviso), **mergulha em
linha** até onde ele estava e volta voando devagar para a parede.

- Dormindo, ela é de pedra: o golpe não pega (faz "clang", como o escudo).
- Mergulhando ou voltando, dá para acertar. Voltando é a hora mais fácil.
"""

import math
from enum import Enum

import pygame

from jogo.inimigos.inimigo import Inimigo


class EstadoGargula(Enum):
    DORME = "dorme"
    ACORDA = "acorda"  # o aviso: olhos acesos, asas abrindo
    MERGULHA = "mergulha"
    VOLTA = "volta"


class Gargula(Inimigo):
    chave = "gargula"

    def reiniciar(self) -> None:
        super().reiniciar()
        self.casa = (self.area.left + 4, self.area.top + 4)  # canto de cima: a parede
        self.rect.topleft = self.casa
        self.x, self.y = float(self.rect.x), float(self.rect.y)
        self.estado = EstadoGargula.DORME
        self.cronometro = 0.0
        self.alvo = (0.0, 0.0)
        self.tempo_pedra = 0.0  # > 0: acabou de bloquear um golpe (brilha)
        self.olhando = 1

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.tempo_pedra = max(0.0, self.tempo_pedra - dt)
        e = self.estado
        if e == EstadoGargula.DORME:
            embaixo = alvo.top > self.rect.bottom and self.area.colliderect(alvo)
            if embaixo:
                self.estado = EstadoGargula.ACORDA
                self.cronometro = self.cfg["tempo_aviso"]
                self.sons.append("inimigos/gargula")
        elif e == EstadoGargula.ACORDA:
            self.cronometro -= dt
            if self.cronometro <= 0:
                self.estado = EstadoGargula.MERGULHA
                self.alvo = (float(alvo.centerx), float(alvo.centery))  # onde ele estava
                self.olhando = 1 if alvo.centerx > self.rect.centerx else -1
                self.sons.append("inimigos/mergulho")

    def _mover(self, dt: float, solidos: list[pygame.Rect]) -> None:
        """Voa em linha reta (sem gravidade): mergulha até o alvo e volta para a casa."""
        if self.estado == EstadoGargula.MERGULHA:
            chegou = self._voar_ate(self.alvo, self.cfg["velocidade_mergulho"], dt)
            bateu = self.rect.collidelist(solidos) != -1
            if chegou or bateu or not self.area.contains(self.rect):
                self.rect.clamp_ip(self.area)
                self.x, self.y = float(self.rect.x), float(self.rect.y)
                self.estado = EstadoGargula.VOLTA
        elif self.estado == EstadoGargula.VOLTA:
            casa = (self.casa[0] + self.rect.width / 2, self.casa[1] + self.rect.height / 2)
            if self._voar_ate(casa, self.cfg["velocidade_volta"], dt):
                self.rect.topleft = self.casa
                self.x, self.y = float(self.rect.x), float(self.rect.y)
                self.estado = EstadoGargula.DORME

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

    def machuca(self, rect: pygame.Rect) -> bool:
        voando = self.estado in (EstadoGargula.MERGULHA, EstadoGargula.VOLTA)
        return voando and super().machuca(rect)

    def foi_pisado(self, pes_antes: float, vel_y: float, rect: pygame.Rect) -> bool:
        return self.estado != EstadoGargula.DORME and super().foi_pisado(pes_antes, vel_y, rect)

    def levar_golpe(self, dano: int, direcao: int | None = None, **efeito) -> None:
        if self.estado == EstadoGargula.DORME:  # de pedra: o golpe não pega
            self.tempo_pedra = 0.2
            self.sons.append("inimigos/escudo")
            return
        super().levar_golpe(dano, **efeito)

    @property
    def avisando(self) -> bool:
        return self.estado == EstadoGargula.ACORDA

    # ---------- desenho ----------

    def animacao(self) -> tuple[str, int]:
        e = self.estado
        if e == EstadoGargula.DORME:
            return "dormindo", 0
        if e == EstadoGargula.ACORDA:
            return "acordando", 0
        return "mergulhando", int(self.tempo_animacao * self.cfg["quadros_por_segundo"])

    def onde_desenhar(self, quadro: pygame.Surface, rect: pygame.Rect) -> pygame.Rect:
        if self.estado == EstadoGargula.DORME:  # grudada na parede: os pés no chão do corpo
            return super().onde_desenhar(quadro, rect)
        return quadro.get_rect(center=rect.center)  # voando: centrada no corpo

    # (sem sprite, a gárgula é desenhada por código, abaixo)

    def cor_atual(self) -> tuple:
        if self.tempo_pedra > 0:
            return (255, 255, 255)
        return self.cor

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        cfg = self.cfg
        acordada = self.estado != EstadoGargula.DORME
        # Asas: fechadas e coladas no corpo dormindo; abertas acordada.
        abertura = 16 if acordada else 4
        for lado in (-1, 1):
            base = rect.centerx + lado * rect.width // 3
            ponta = (base + lado * abertura, rect.top - (10 if acordada else 0))
            pygame.draw.polygon(
                tela, tuple(cfg["cor_asa"]), [(base, rect.top + 6), ponta, (base, rect.bottom - 8)]
            )
        # Chifres e olhos (acesos quando acordada).
        for lado in (-1, 1):
            x = rect.centerx + lado * 8
            pygame.draw.line(tela, (70, 70, 78), (x, rect.top), (x + lado * 4, rect.top - 6), 3)
        cor_olho = tuple(cfg["cor_olho"]) if acordada else (60, 60, 66)
        for lado in (-1, 1):
            pygame.draw.rect(tela, cor_olho, (rect.centerx + lado * 7 - 2, rect.top + 10, 5, 4))
