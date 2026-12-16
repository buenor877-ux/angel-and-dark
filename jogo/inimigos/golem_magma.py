"""Golem de magma, da Fase 3 Vulcão (Parte 29, docs/10).

Pedra preta com rachaduras de lava. Anda devagar. Se o jogador chega perto, ele
**esquenta (fica vermelho) e ergue o punho** (aviso) e depois soca o chão.

Segredo da luta: **ao ser derrotado ele se divide em 2 golens pequenos** (mais rápidos,
que não socam). O pequeno é o mesmo golem com outros números (`golem_pequeno`).
"""

from enum import Enum

import pygame

from jogo.inimigos.inimigo import Inimigo


class EstadoGolem(Enum):
    PATRULHA = "patrulha"
    AVISO = "aviso"  # esquenta e ergue o punho
    SOCO = "soco"  # o punho bate no chão, à frente dele
    DESCANSO = "descanso"


def _misturar(cor, outra, quanto: float) -> tuple[int, int, int]:
    return tuple(round(a + (b - a) * quanto) for a, b in zip(cor, outra, strict=True))


class GolemMagma(Inimigo):
    chave = "golem_magma"

    def reiniciar(self) -> None:
        super().reiniciar()
        self.estado = EstadoGolem.PATRULHA
        self.cronometro = 0.0

    def ve(self, alvo: pygame.Rect) -> bool:
        frente = (alvo.centerx - self.rect.centerx) * self.olhando
        mesma_altura = alvo.bottom > self.rect.top and alvo.top < self.rect.bottom
        return 0 < frente <= self.cfg["distancia_visao"] and mesma_altura

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        e = self.estado
        if e == EstadoGolem.PATRULHA:
            if self.cfg["ataca"] and self.ve(alvo):
                self._mudar(EstadoGolem.AVISO, self.cfg["tempo_aviso"])
            else:
                if self.chega_na_borda(solidos):
                    self.olhando *= -1
                self.vel_x = self.olhando * self.cfg["velocidade"]
                return
        else:  # AVISO, SOCO ou DESCANSO: parado, esperando o cronômetro
            self.cronometro -= dt
            if self.cronometro <= 0:
                if e == EstadoGolem.AVISO:
                    self._mudar(EstadoGolem.SOCO, self.cfg["tempo_soco"])
                    self.sons.append("inimigos/mergulho")
                elif e == EstadoGolem.SOCO:
                    self._mudar(EstadoGolem.DESCANSO, self.cfg["tempo_descanso"])
                else:
                    self._mudar(EstadoGolem.PATRULHA, 0.0)
        self.vel_x = 0.0

    def _mudar(self, estado: EstadoGolem, tempo: float) -> None:
        self.estado = estado
        self.cronometro = tempo

    # ---------- o soco ----------

    def punho(self) -> pygame.Rect:
        """A área do soco no chão, à frente do corpo (só machuca no estado SOCO)."""
        cfg = self.cfg
        r = pygame.Rect(0, 0, cfg["alcance_soco"], cfg["altura_soco"])
        r.bottom = self.rect.bottom
        if self.olhando > 0:
            r.left = self.rect.right
        else:
            r.right = self.rect.left
        return r

    def machuca(self, rect: pygame.Rect) -> bool:
        if super().machuca(rect):
            return True
        return self.vivo and self.estado == EstadoGolem.SOCO and rect.colliderect(self.punho())

    @property
    def avisando(self) -> bool:
        return self.estado == EstadoGolem.AVISO

    # ---------- dividir ----------

    def derrotar(self) -> None:
        ja_caido = self.derrotado
        super().derrotar()
        if not ja_caido:
            for lado in range(self.cfg["filhos"]):
                self.nascidos.append(self._filho(-1 if lado == 0 else 1))

    def _filho(self, direcao: int) -> "GolemMagma":
        """Um golem pequeno que nasce onde o grande estava, indo para um lado."""
        filho = GolemPequeno.criar(self.area, self.propriedades)
        filho.rect.midbottom = (self.rect.centerx + direcao * 12, self.rect.bottom)
        filho.rect.clamp_ip(self.area)
        filho.x, filho.y = float(filho.rect.x), float(filho.rect.y)
        filho.olhando = direcao
        filho.vel_y = 0.0
        return filho

    # ---------- desenho ----------

    def cor_atual(self) -> tuple:
        """Esquenta (vermelho vivo) enquanto avisa e soca."""
        if self.estado in (EstadoGolem.AVISO, EstadoGolem.SOCO):
            quente = (
                1.0
                if self.estado == EstadoGolem.SOCO
                else min(1.0, 1 - self.cronometro / max(0.01, self.cfg["tempo_aviso"]))
            )
            return _misturar(self.cor, tuple(self.cfg["cor_quente"]), quente)
        return self.cor

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        cfg = self.cfg
        lava = tuple(cfg["cor_rachadura"])
        w, h = rect.size
        for i, (dx, dy, tam) in enumerate(((0.25, 0.35, 0.3), (0.6, 0.15, 0.25), (0.45, 0.6, 0.3))):
            x, y = rect.x + round(w * dx), rect.y + round(h * dy)
            pygame.draw.line(tela, lava, (x, y), (x + (4 if i % 2 else -4), y + round(h * tam)), 2)
        olho = rect.right - w // 3 if self.olhando > 0 else rect.left + w // 3 - 4
        pygame.draw.rect(tela, tuple(cfg["cor_olho"]), (olho, rect.top + h // 6, 5, 4))
        if self.estado == EstadoGolem.AVISO:  # o punho erguido
            ombro = rect.right - 4 if self.olhando > 0 else rect.left - 12
            pygame.draw.rect(tela, self.cor_atual(), (ombro, rect.top - 14, 16, 18))
        if self.estado == EstadoGolem.SOCO:  # o punho no chão
            pygame.draw.rect(tela, tuple(cfg["cor_quente"]), self._punho_na_tela(rect))

    def _punho_na_tela(self, rect: pygame.Rect) -> pygame.Rect:
        r = pygame.Rect(0, 0, self.cfg["alcance_soco"], self.cfg["altura_soco"])
        r.bottom = rect.bottom
        r.left = rect.right if self.olhando > 0 else rect.left - r.width
        return r


class GolemPequeno(GolemMagma):
    """Os dois pedaços do golem: menores, mais rápidos e sem soco (`ataca = false`)."""

    chave = "golem_pequeno"
