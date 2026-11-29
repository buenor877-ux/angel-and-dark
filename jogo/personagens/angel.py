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

from jogo.personagens.habilidades.efeitos import brilho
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
                self.sons.append(cfg["som"])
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
        self.sons.append(cfg["som"])

    # ---------- desenho ----------

    def desenhar_poder(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """Asas de luz atrás dela enquanto usa um poder (docs/05)."""
        abertura = min(1.0, self.tempo_poder / self.cfg_visual["tempo_poder"] * 2)
        largura = round(26 * abertura)
        ombro = (rect.centerx, rect.top + 14)
        brilho(tela, ombro, 30 + largura, COR_ASA_BORDA, 0.5 * abertura)
        for lado in (-1, 1):
            # 3 camadas de penas, das compridas (atrás) às curtas (na frente).
            for camada, (comprimento, queda, cor) in enumerate(
                ((1.0, 26, COR_ASA_BORDA), (0.8, 20, COR_ASA), (0.55, 14, (255, 255, 255)))
            ):
                alcance = (rect.width // 2 + largura) * comprimento
                base = (ombro[0] + lado * 4, ombro[1] + camada * 2)
                pena = []
                for i in range(5):  # a ponta de cada pena, em leque
                    t = i / 4
                    pena.append(
                        (
                            round(base[0] + lado * alcance * (1 - t * 0.35)),
                            round(base[1] - 14 * (1 - t) * comprimento + queda * t),
                        )
                    )
                asa = [base, *pena]
                pygame.draw.polygon(tela, cor, asa)
                pygame.draw.lines(tela, COR_ASA_BORDA, False, asa, 1)

    def desenhar_corpo(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        super().desenhar_corpo(tela, rect)
        if self.visao_ativa:  # auréola acesa (a da ficha) enquanto enxerga o escondido
            quadro = self.quadro_atual()
            topo = self.onde_desenhar(quadro, rect).top if quadro else rect.top
            aureola = pygame.Rect(0, 0, 22, 7)
            aureola.midbottom = (rect.centerx, topo - 1)
            pygame.draw.ellipse(tela, COR_ASA_BORDA, aureola.inflate(4, 4), 2)
            pygame.draw.ellipse(tela, COR_ASA, aureola, 2)
