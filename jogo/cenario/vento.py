"""Rajadas de vento: a mecânica nova da Fase 2, Medieval (Parte 21, docs/09).

Uma faixa da fase (um retângulo "vento" no Tiled) que sopra em ritmo:
  parado → AVISO (as bandeiras tremulam para o lado do vento) → SOPRANDO → parado...
Os tempos ficam em config/cenario.toml, bloco [vento].

- Quem está na faixa enquanto sopra é empurrado para o lado do vento. No ar, o
  empurrão é mais forte (o corpo não tem o chão para segurar).
- Projéteis e a luz da Angel também são levados (atirar a favor alcança mais longe).
- `troca = true` no Tiled: a cada rajada o lado muda (as bandeiras avisam o novo lado).
- `atraso` (segundos): para duas faixas vizinhas não soprarem juntas.
- direcao = "cima": uma **corrente de ar** que sobe, sempre ligada. Com `oculto =
  true`, ela só aparece com a super inteligência da Angel (o caminho de um secreto).

Quem resiste: a sombra do Dark (rente ao chão) não é levada, e a supervelocidade
anda contra o vento. Cada personagem diz isso em `resistencia_vento`.
"""

import math
import random
from enum import Enum

import pygame

LADOS = {"direita": 1, "esquerda": -1}


class EstadoVento(Enum):
    PARADO = "parado"
    AVISO = "aviso"  # as bandeiras já viram: o vento vem aí
    SOPRANDO = "soprando"


class Vento:
    def __init__(
        self,
        area: pygame.Rect,
        direcao: str,
        cfg: dict,
        troca: bool = False,
        atraso: float = 0.0,
        oculto: bool = False,
    ):
        if direcao not in (*LADOS, "cima"):
            raise ValueError(f"vento: direcao '{direcao}' (use direita, esquerda ou cima)")
        self.area = pygame.Rect(area)
        self.direcao = direcao
        self.cfg = cfg
        self.troca = troca
        self.atraso = atraso
        self.oculto = oculto
        self.reiniciar()

    def reiniciar(self) -> None:
        self.tempo = -self.atraso  # negativo: ainda esperando o atraso

    @property
    def corrente(self) -> bool:
        """Corrente de ar que sobe: sempre ligada, sem ritmo."""
        return self.direcao == "cima"

    # ---------- o ritmo ----------

    @property
    def _ciclo(self) -> float:
        return self.cfg["parado"] + self.cfg["soprando"]

    @property
    def estado(self) -> EstadoVento:
        if self.corrente:
            return EstadoVento.SOPRANDO
        if self.tempo < 0:
            return EstadoVento.PARADO
        t = self.tempo % self._ciclo
        if t >= self.cfg["parado"]:
            return EstadoVento.SOPRANDO
        if t >= self.cfg["parado"] - self.cfg["aviso"]:
            return EstadoVento.AVISO
        return EstadoVento.PARADO

    @property
    def lado(self) -> int:
        """Para onde sopra (ou vai soprar) agora: 1 = direita, -1 = esquerda, 0 = cima."""
        if self.corrente:
            return 0
        base = LADOS[self.direcao]
        if not self.troca or self.tempo < 0:
            return base
        rajada = int(self.tempo // self._ciclo)  # a rajada de número N muda de lado
        return base if rajada % 2 == 0 else -base

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    # ---------- o empurrão ----------

    def empurrao(self, rect: pygame.Rect, no_chao: bool) -> tuple[float, float]:
        """(vx, vy) em px/s que este vento dá em quem está em `rect`."""
        if self.estado != EstadoVento.SOPRANDO or not self.area.colliderect(rect):
            return 0.0, 0.0
        if self.corrente:
            return 0.0, -self.cfg["subida"]
        forca = self.cfg["forca_chao"] if no_chao else self.cfg["forca_ar"]
        return self.lado * forca, 0.0

    def empurrao_projetil(self, rect: pygame.Rect) -> float:
        """Quanto (px/s, na horizontal) o vento leva um projétil que está nele."""
        if self.corrente or self.estado != EstadoVento.SOPRANDO:
            return 0.0
        if not self.area.colliderect(rect):
            return 0.0
        return self.lado * self.cfg["forca_ar"] * self.cfg["nos_projeteis"]

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface, camera, tempo: float, visao: bool = False) -> None:
        if self.oculto and not visao:
            return  # a corrente escondida: só a inteligência da Angel mostra
        r = camera.na_tela(self.area)
        if r.right < 0 or r.left > tela.get_width():
            return
        if self.corrente:
            self._desenhar_corrente(tela, r, tempo)
            return
        estado = self.estado
        for x in (r.left + 8, r.right - 8):  # uma bandeira em cada ponta da faixa
            self._desenhar_bandeira(tela, x, r.bottom, estado, tempo)
        if estado == EstadoVento.SOPRANDO:
            self._desenhar_rajada(tela, r, tempo, quantos=14)
        elif estado == EstadoVento.AVISO:
            self._desenhar_rajada(tela, r, tempo, quantos=3)  # umas folhas: vem aí

    def _desenhar_bandeira(self, tela, x: int, chao: int, estado: EstadoVento, tempo: float):
        cfg = self.cfg
        topo = chao - cfg["altura_mastro"]
        pygame.draw.line(tela, tuple(cfg["cor_mastro"]), (x, chao), (x, topo), 3)
        if estado == EstadoVento.PARADO:  # murcha, pendurada
            pano = [(x, topo), (x + 6, topo + 4), (x + 4, topo + 22), (x, topo + 20)]
        else:  # esticada para o lado do vento, tremulando
            lado = self.lado
            onda = math.sin(tempo * (24 if estado == EstadoVento.SOPRANDO else 12)) * 4
            ponta = x + lado * 30
            pano = [(x, topo), (ponta, topo + 4 + onda), (ponta, topo + 14 + onda), (x, topo + 18)]
        pygame.draw.polygon(tela, tuple(cfg["cor_bandeira"]), pano)
        pygame.draw.polygon(tela, (40, 20, 20), pano, 1)

    def _desenhar_rajada(self, tela, r: pygame.Rect, tempo: float, quantos: int) -> None:
        """Riscos de vento e folhinhas atravessando a faixa."""
        sorteio = random.Random(id(self) % 997)
        lado = self.lado
        for i in range(quantos):
            y = r.top + sorteio.randint(8, max(9, r.height - 8))
            velocidade = sorteio.uniform(260, 420)
            fase = sorteio.uniform(0, r.width)
            x = (fase + tempo * velocidade) % (r.width + 40) - 20
            x = r.left + (x if lado > 0 else r.width - x)
            if i % 4 == 0:  # folha
                pygame.draw.rect(tela, tuple(self.cfg["cor_folha"]), (round(x), y, 5, 3))
            else:  # risco de vento
                comprimento = sorteio.randint(18, 40)
                fim = round(x - lado * comprimento)
                sombra = tuple(self.cfg["cor_risco_sombra"])  # para aparecer no céu claro
                pygame.draw.line(tela, sombra, (round(x), y + 2), (fim, y + 2), 2)
                pygame.draw.line(tela, tuple(self.cfg["cor_risco"]), (round(x), y), (fim, y), 2)

    def _desenhar_corrente(self, tela, r: pygame.Rect, tempo: float) -> None:
        """A corrente que sobe: riscos verticais subindo devagar."""
        sorteio = random.Random(id(self) % 991)
        cor = tuple(self.cfg["cor_corrente"])
        for _ in range(10):
            x = r.left + sorteio.randint(4, max(5, r.width - 4))
            fase = sorteio.uniform(0, r.height)
            y = r.bottom - (fase + tempo * 120) % r.height
            pygame.draw.line(tela, cor, (x, round(y)), (x, round(y) - 16), 2)
