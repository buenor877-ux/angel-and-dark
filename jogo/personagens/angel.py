"""Angel, a personagem da luz.

Movimento herdado de Personagem. Números em config/poderes.toml.
- Ataques (Parte 11): poder de luz (disparo rápido) e super força (soco que joga longe).
- Poderes de cenário (Parte 12):
  - Teletransporte (L/Shift): some e aparece até 4 blocos à frente, atravessando
    paredes finas. Precisa de um lugar livre do outro lado.
  - Inteligência (S/seta para baixo): por alguns segundos, enxerga o que está
    escondido: plataformas ocultas e os secretos atrás da folhagem.
"""

import pygame

from jogo.personagens.habilidades.golpes import Lampejo
from jogo.personagens.personagem import Personagem

COR_ASA = (255, 246, 196)
COR_ASA_BORDA = (140, 210, 255)


class Angel(Personagem):
    nome = "Angel"
    chave = "angel"
    cor_energia = (255, 214, 92)  # dourado

    def reiniciar_poderes(self) -> None:
        self.tempo_visao = 0.0

    @property
    def visao_ativa(self) -> bool:
        """A super inteligência está ligada (a cena mostra o que está escondido)."""
        return self.tempo_visao > 0

    def usar_poderes(self, dt, comandos, solidos) -> None:
        self.tempo_visao = max(0.0, self.tempo_visao - dt)
        if comandos.poder1_apertado and self._pode_usar(0):
            self._teletransportar(solidos)
        if comandos.poder2_apertado and self._pode_usar(1):
            cfg = self.poderes[1]
            if self.energia.gastar(cfg["custo"]):
                self.tempo_visao = cfg["duracao"]
                self.recargas_poder[1] = cfg["recarga"]
                self.tempo_poder = self.cfg_visual["tempo_poder"]

    def destino_teletransporte(self, solidos: list[pygame.Rect]) -> pygame.Rect | None:
        """O lugar livre mais distante à frente, até a distância máxima. None = não cabe."""
        distancia = self.poderes[0]["distancia"]
        for d in range(distancia, 7, -4):
            destino = self.rect.move(self.olhando * d, 0)
            if destino.collidelist(solidos) == -1:
                return destino
        return None

    def _teletransportar(self, solidos: list[pygame.Rect]) -> None:
        cfg = self.poderes[0]
        destino = self.destino_teletransporte(solidos)
        if destino is None or not self.energia.gastar(cfg["custo"]):
            return  # sem lugar do outro lado (ou sem energia): não gasta nada
        origem = self.rect.copy()
        self._largar_cipo()  # teletransporte no cipó solta o cipó
        self.x = float(destino.x)
        self._sincronizar_rect()
        self.recargas_poder[0] = cfg["recarga"]
        self.tempo_poder = self.cfg_visual["tempo_poder"]
        self.golpes_novos.append(Lampejo(cfg, origem, destino))

    # ---------- desenho ----------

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

    def desenhar_corpo(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        super().desenhar_corpo(tela, rect)
        if self.visao_ativa:  # olhos acesos em azul-claro enquanto enxerga o escondido
            olho = rect.right - 12 if self.olhando > 0 else rect.left + 6
            pygame.draw.rect(tela, COR_ASA_BORDA, (olho, rect.top + 10, 6, 4))
