"""Salamandra de fogo, da Fase 3 Vulcão (Parte 29, docs/10).

Vive na lava. O território dela é a faixa de salto: **o fundo dele é a superfície da lava**.
Padrão "ensinar, testar, surpreender", sempre com aviso:

- ESCONDIDA: só se vêem bolhas. Não machuca e o golpe não pega (está na lava).
- AVISO: as bolhas aumentam e a cabeça aparece com os olhos acesos (0,6 s).
- SALTO: pula em arco até onde o jogador estava e machuca no ar.
- EXPOSTA: pousou na borda da lava e fica cansada 0,5 s: não machuca e dá para pisar nela.
"""

import math
from enum import Enum

import pygame

from jogo.inimigos.inimigo import Inimigo


class EstadoSalamandra(Enum):
    ESCONDIDA = "escondida"
    AVISO = "aviso"  # bolhas e olhos acesos: vai saltar
    SALTO = "salto"
    EXPOSTA = "exposta"  # cansada fora da lava: a hora de acertar


class Salamandra(Inimigo):
    chave = "salamandra"

    def reiniciar(self) -> None:
        super().reiniciar()
        self.estado = EstadoSalamandra.ESCONDIDA
        self.cronometro = self.cfg["tempo_escondida"]

    @property
    def fora_da_lava(self) -> bool:
        return self.estado in (EstadoSalamandra.SALTO, EstadoSalamandra.EXPOSTA)

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        e = self.estado
        if e == EstadoSalamandra.ESCONDIDA:
            self.cronometro = max(0.0, self.cronometro - dt)
            perto = abs(alvo.centerx - self.rect.centerx) <= self.cfg["distancia_visao"]
            if self.cronometro <= 0 and perto:
                self.estado = EstadoSalamandra.AVISO
                self.cronometro = self.cfg["tempo_aviso"]
        elif e == EstadoSalamandra.AVISO:
            self.cronometro -= dt
            if self.cronometro <= 0:
                self._saltar(alvo)
        elif e == EstadoSalamandra.EXPOSTA:
            self.cronometro -= dt
            if self.cronometro <= 0:
                self.estado = EstadoSalamandra.ESCONDIDA
                self.cronometro = self.cfg["tempo_escondida"]

    def _saltar(self, alvo: pygame.Rect) -> None:
        """Arco até onde o jogador estava (limitado ao território)."""
        g = self.cfg["gravidade"]
        altura = max(8.0, min(self.cfg["altura_salto"], self.area.height - self.rect.height - 2))
        self.vel_y = -math.sqrt(2 * g * altura)
        duracao = 2 * -self.vel_y / g
        metade = self.rect.width / 2
        destino = min(max(alvo.centerx, self.area.left + metade), self.area.right - metade)
        limite = self.cfg["velocidade_x_max"]
        self.vel_x = max(-limite, min(limite, (destino - self.rect.centerx) / duracao))
        if self.vel_x:
            self.olhando = 1 if self.vel_x > 0 else -1
        self.estado = EstadoSalamandra.SALTO
        self.sons.append("inimigos/mergulho")

    def _mover(self, dt: float, solidos: list[pygame.Rect]) -> None:
        """Só o salto se mexe: arco com gravidade, sem bater em blocos (vem da lava)."""
        self.bateu = False
        if self.estado != EstadoSalamandra.SALTO:
            self.vel_x = self.vel_y = 0.0
            return
        self.vel_y += self.cfg["gravidade"] * dt
        self.x += self.vel_x * dt
        self.y += self.vel_y * dt
        self.rect.topleft = (round(self.x), round(self.y))
        self.rect.clamp_ip(self.area.inflate(0, 400).move(0, 200))  # só a lateral importa
        if self.rect.left < self.area.left or self.rect.right > self.area.right:
            self.rect.left = max(self.rect.left, self.area.left)
            self.rect.right = min(self.rect.right, self.area.right)
        if self.vel_y > 0 and self.rect.bottom >= self.area.bottom:
            self.rect.bottom = self.area.bottom
            self.vel_x = self.vel_y = 0.0
            self.estado = EstadoSalamandra.EXPOSTA
            self.cronometro = self.cfg["tempo_exposta"]
        self.x, self.y = float(self.rect.x), float(self.rect.y)

    # ---------- contato ----------

    def machuca(self, rect: pygame.Rect) -> bool:
        return self.estado == EstadoSalamandra.SALTO and super().machuca(rect)

    def foi_pisado(self, pes_antes: float, vel_y: float, rect: pygame.Rect) -> bool:
        return self.fora_da_lava and super().foi_pisado(pes_antes, vel_y, rect)

    def levar_golpe(self, dano: int, direcao: int | None = None, **efeito) -> None:
        if self.estado == EstadoSalamandra.ESCONDIDA:  # debaixo da lava: o golpe não pega
            self.sons.append("inimigos/escudo")
            return
        super().levar_golpe(dano, **efeito)

    @property
    def avisando(self) -> bool:
        return self.estado == EstadoSalamandra.AVISO

    # ---------- desenho ----------

    def forma_desenho(self, rect: pygame.Rect) -> pygame.Rect:
        if self.estado == EstadoSalamandra.AVISO:  # só a cabeça para fora da lava
            alto = round(rect.height * 0.45)
            return pygame.Rect(rect.x, rect.bottom - alto, rect.width, alto)
        return rect

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        if self.estado == EstadoSalamandra.ESCONDIDA and not self.derrotado:
            self._desenhar_bolhas(tela, camera.na_tela(self.rect), 3)
            return
        if self.estado == EstadoSalamandra.AVISO and not self.derrotado:
            self._desenhar_bolhas(tela, camera.na_tela(self.rect), 8)
        super().desenhar(tela, camera)

    def _desenhar_bolhas(self, tela: pygame.Surface, rect: pygame.Rect, quantas: int) -> None:
        cor = tuple(self.cfg["cor_bolha"])
        for i in range(quantas):
            fase = (self.tempo_animacao * (1.6 if quantas > 3 else 0.7) + i / quantas) % 1.0
            x = rect.left + 4 + (i * 17) % max(1, rect.width - 8)
            y = rect.bottom - round(fase * 22)
            pygame.draw.circle(tela, cor, (x, y), 2 + (i % 2))

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        cfg = self.cfg
        acesos = self.estado != EstadoSalamandra.EXPOSTA
        cor_olho = tuple(cfg["cor_olho"]) if acesos else (90, 50, 30)
        frente = rect.right - 12 if self.olhando > 0 else rect.left + 6
        pygame.draw.rect(tela, cor_olho, (frente, rect.top + 4, 6, 5))
        if self.estado != EstadoSalamandra.AVISO:  # manchas claras nas costas
            for i in range(3):
                x = rect.left + 6 + i * (rect.width // 3)
                pygame.draw.rect(tela, tuple(cfg["cor_mancha"]), (x, rect.top + 12, 5, 4))
