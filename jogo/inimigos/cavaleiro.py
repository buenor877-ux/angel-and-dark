"""Cavaleiro com escudo, da Fase 2 Medieval (Parte 22, docs/09).

Patrulha devagar com o escudo na frente. Ataque DE FRENTE não pega: o escudo
brilha e faz "clang". Para derrotar:
- pelas **costas** (teletransporte para trás dele, ou pular por cima e atacar);
- logo **depois do golpe**, quando ele abaixa o escudo e fica um instante aberto;
- ou com um **pisão** (de cima, o escudo não protege), ou com o buraco negro.

O golpe sempre avisa: ele para e levanta a espada (vermelho = "vou atacar").
"""

from enum import Enum

import pygame

from jogo.inimigos.inimigo import Inimigo


class EstadoCavaleiro(Enum):
    PATRULHA = "patrulha"
    PREPARA = "prepara"  # viu o jogador: para e levanta a espada (o aviso)
    GOLPE = "golpe"  # a espada desce na frente dele (machuca)
    ABERTO = "aberto"  # depois do golpe: escudo abaixado, dá para acertar de frente


class Cavaleiro(Inimigo):
    chave = "cavaleiro"

    def reiniciar(self) -> None:
        super().reiniciar()
        self.estado = EstadoCavaleiro.PATRULHA
        self.cronometro = 0.0
        self.tempo_bloqueio = 0.0  # > 0: o escudo está brilhando (acabou de bloquear)

    @property
    def escudo_erguido(self) -> bool:
        return self.estado != EstadoCavaleiro.ABERTO

    def ve(self, alvo: pygame.Rect) -> bool:
        frente = (alvo.centerx - self.rect.centerx) * self.olhando
        mesma_altura = alvo.bottom > self.rect.top - 10 and alvo.top < self.rect.bottom
        return 0 < frente <= self.cfg["distancia_ataque"] and mesma_altura

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.tempo_bloqueio = max(0.0, self.tempo_bloqueio - dt)
        e = self.estado
        if e == EstadoCavaleiro.PATRULHA:
            if self.ve(alvo):
                self._mudar(EstadoCavaleiro.PREPARA, self.cfg["tempo_aviso"])
                self.sons.append("inimigos/espada")
                return
            if self.chega_na_borda(solidos):
                self.olhando *= -1
            self.vel_x = self.olhando * self.cfg["velocidade"]
            return
        self.vel_x = 0.0
        self.cronometro -= dt
        if self.cronometro > 0:
            return
        proximo = {
            EstadoCavaleiro.PREPARA: (EstadoCavaleiro.GOLPE, self.cfg["tempo_golpe"]),
            EstadoCavaleiro.GOLPE: (EstadoCavaleiro.ABERTO, self.cfg["tempo_aberto"]),
            EstadoCavaleiro.ABERTO: (EstadoCavaleiro.PATRULHA, 0.0),
        }
        self._mudar(*proximo[e])

    def _mudar(self, estado: EstadoCavaleiro, tempo: float) -> None:
        self.estado = estado
        self.cronometro = tempo
        self.vel_x = 0.0

    @property
    def espada(self) -> pygame.Rect | None:
        """A área da espada durante o golpe (machuca)."""
        if self.estado != EstadoCavaleiro.GOLPE or self.derrotado:
            return None
        r = pygame.Rect(0, 0, self.cfg["alcance_espada"], self.rect.height // 2)
        r.centery = self.rect.centery
        if self.olhando > 0:
            r.left = self.rect.right
        else:
            r.right = self.rect.left
        return r

    def machuca(self, rect: pygame.Rect) -> bool:
        espada = self.espada
        return super().machuca(rect) or (espada is not None and espada.colliderect(rect))

    def levar_golpe(self, dano: int, direcao: int | None = None, **efeito) -> None:
        """De frente, com o escudo erguido, o golpe não pega (`direcao` = para onde ia o golpe)."""
        de_frente = direcao is not None and direcao == -self.olhando
        if self.escudo_erguido and de_frente and not efeito.get("sugar_para"):
            self.tempo_bloqueio = self.cfg["tempo_brilho_escudo"]
            self.sons.append("inimigos/escudo")
            return
        super().levar_golpe(dano, **efeito)

    @property
    def avisando(self) -> bool:
        return self.estado == EstadoCavaleiro.PREPARA

    # ---------- desenho ----------

    def animacao(self) -> tuple[str, int]:
        t, q = self.tempo_animacao, self.cfg["quadros_por_segundo"]
        e = self.estado
        if e == EstadoCavaleiro.PREPARA:  # levanta a espada: 1º quadro e depois o 2º
            return "aviso", 0 if self.cronometro > self.cfg["tempo_aviso"] / 2 else 1
        if e == EstadoCavaleiro.GOLPE:
            return "golpe", 0
        if e == EstadoCavaleiro.ABERTO:  # escudo abaixado: a chance de acertar
            return "golpe", 1
        if abs(self.vel_x) > 1:
            return "andando", int(t * q["andando"])
        return "andando", 0

    # (sem sprite, o cavaleiro é desenhado por código, abaixo)

    def cor_atual(self) -> tuple:
        if self.estado == EstadoCavaleiro.PREPARA:
            return tuple(self.cfg["cor_aviso"])
        return self.cor

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        cfg = self.cfg
        frente = 1 if self.olhando > 0 else -1
        # Elmo com a viseira (uma fresta escura) do lado em que ele olha.
        viseira = rect.right - 14 if frente > 0 else rect.left + 4
        pygame.draw.rect(tela, (30, 30, 36), (viseira, rect.top + 8, 10, 3))
        # Espada: levantada no aviso, para a frente no golpe, baixa nos outros.
        cabo = (rect.centerx + frente * 6, rect.centery)
        if self.estado == EstadoCavaleiro.PREPARA:
            ponta = (cabo[0] - frente * 4, rect.top - 18)
        elif self.estado == EstadoCavaleiro.GOLPE:
            ponta = (cabo[0] + frente * (cfg["alcance_espada"] + 8), cabo[1])
        else:
            ponta = (cabo[0] + frente * 4, rect.bottom - 4)
        pygame.draw.line(tela, tuple(cfg["cor_espada"]), cabo, ponta, 4)
        # Escudo: redondo na frente (erguido) ou baixo e encostado (aberto).
        if self.escudo_erguido:
            centro = (rect.right if frente > 0 else rect.left, rect.centery - 2)
            cor = (255, 255, 255) if self.tempo_bloqueio > 0 else tuple(cfg["cor_escudo"])
            pygame.draw.circle(tela, cor, centro, 12)
            pygame.draw.circle(tela, (60, 50, 40), centro, 12, 2)
        else:
            baixo = pygame.Rect(0, 0, 10, 16)
            baixo.midbottom = (rect.centerx - frente * 8, rect.bottom)
            pygame.draw.rect(tela, tuple(cfg["cor_escudo"]), baixo)

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        super().desenhar(tela, camera)
        if self.tempo_bloqueio > 0 and not self.derrotado:  # faíscas do "clang"
            r = camera.na_tela(self.rect)
            x = r.right + 4 if self.olhando > 0 else r.left - 4
            for dx, dy in ((6, -8), (10, 0), (6, 8), (-2, -12), (-2, 12)):
                lado = 1 if self.olhando > 0 else -1
                pygame.draw.line(
                    tela, (255, 240, 160), (x, r.centery), (x + lado * dx, r.centery + dy), 2
                )
