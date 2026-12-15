"""Lava que sobe e desce e gêiseres de fogo: as mecânicas novas da Fase 3, Vulcão (Parte 27).

Tudo é desenhado no Tiled (retângulos "lava" e "geiser") e os tempos ficam em
config/cenario.toml, blocos [lava] e [geiser]. Como o vento, o perigo SEMPRE avisa antes.

**Lava** (o retângulo é até onde ela pode chegar, no ponto mais alto):
  baixa → AVISO (borbulha e solta fagulhas) → SUBINDO → ALTA → DESCENDO → baixa...
- Baixa, só uma camada fina cobre o chão do fundo do retângulo; as plataformas ficam secas.
- Encostar na lava tira 1 coração e leva o personagem de volta ao último chão seguro
  (quem decide isso é a cena; aqui a lava só diz se está queimando).
- `fixa = true` no Tiled: uma poça sempre cheia (a da salamandra, por exemplo).
- `rapida = true`: o mesmo ritmo, mais veloz (a "fuga" da subida vertical).
- `atraso` (segundos): para duas faixas vizinhas não subirem juntas.

**Gêiser** (o retângulo é a coluna de fogo, do bico até o topo):
  quieto → AVISO (o bico brilha) → JORRANDO → quieto...
- `quieto` (segundos) no Tiled troca o tempo parado deste gêiser, e `atraso` o põe
  fora de fase com o vizinho. A coluna machuca como um espinho.
"""

import math
import random
from enum import Enum

import pygame


class EstadoLava(Enum):
    BAIXA = "baixa"
    AVISO = "aviso"  # borbulhando: vai subir
    SUBINDO = "subindo"
    ALTA = "alta"
    DESCENDO = "descendo"


class EstadoGeiser(Enum):
    QUIETO = "quieto"
    AVISO = "aviso"  # o bico brilha: vai jorrar
    JORRANDO = "jorrando"


def _faixa(tempo: float) -> float:
    """Um valor de 0 a 1 que sobe e desce, para as ondas e o brilho."""
    return (math.sin(tempo) + 1) / 2


class Lava:
    def __init__(
        self,
        area: pygame.Rect,
        cfg: dict,
        atraso: float = 0.0,
        rapida: bool = False,
        fixa: bool = False,
    ):
        self.area = pygame.Rect(area)
        self.fixa = fixa
        # `rapida` troca os tempos pelos do bloco [lava.rapida]; o resto vem do [lava].
        self.cfg = {**cfg, **cfg["rapida"]} if rapida else cfg
        self.atraso = atraso
        self.reiniciar()

    def reiniciar(self) -> None:
        self.tempo = -self.atraso  # negativo: ainda esperando o atraso

    # ---------- o ritmo ----------

    @property
    def _ciclo(self) -> float:
        c = self.cfg
        return c["baixa"] + c["aviso"] + c["subindo"] + c["alta"] + c["descendo"]

    def _momento(self) -> tuple[EstadoLava, float]:
        """(estado, quanto do estado já passou, de 0 a 1)."""
        if self.fixa:
            return EstadoLava.ALTA, 0.0
        if self.tempo < 0:
            return EstadoLava.BAIXA, 0.0
        t = self.tempo % self._ciclo
        c = self.cfg
        for estado, duracao in (
            (EstadoLava.BAIXA, c["baixa"]),
            (EstadoLava.AVISO, c["aviso"]),
            (EstadoLava.SUBINDO, c["subindo"]),
            (EstadoLava.ALTA, c["alta"]),
            (EstadoLava.DESCENDO, c["descendo"]),
        ):
            if t < duracao:
                return estado, t / duracao
            t -= duracao
        return EstadoLava.BAIXA, 0.0

    @property
    def estado(self) -> EstadoLava:
        return self._momento()[0]

    @property
    def nivel(self) -> float:
        """Quanto da altura máxima a lava ocupa agora: 0 (só a camada fina) a 1 (cheia)."""
        estado, p = self._momento()
        if estado == EstadoLava.SUBINDO:
            return p
        if estado == EstadoLava.DESCENDO:
            return 1 - p
        return 1.0 if estado == EstadoLava.ALTA else 0.0

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    # ---------- o dano ----------

    @property
    def altura(self) -> int:
        """Altura da lava agora, em px (a partir do fundo do retângulo)."""
        minima = min(self.cfg["altura_baixa"], self.area.height)
        return round(minima + (self.area.height - minima) * self.nivel)

    @property
    def superficie(self) -> int:
        return self.area.bottom - self.altura

    def perigo(self) -> pygame.Rect:
        """Onde a lava machuca: a superfície fica um pouco acima (raspar não dói)."""
        topo = self.superficie + self.cfg["margem_topo"]
        lado = self.cfg["margem_lado"]
        r = pygame.Rect(self.area.left + lado, topo, self.area.width - 2 * lado, 0)
        r.height = max(0, self.area.bottom - topo)
        return r

    def queima(self, rect: pygame.Rect) -> bool:
        p = self.perigo()
        return p.height > 0 and p.colliderect(rect)

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        r = camera.na_tela(self.area)
        if r.right < 0 or r.left > tela.get_width() or r.bottom < 0 or r.top > tela.get_height():
            return
        cfg = self.cfg
        estado = self.estado
        topo = r.bottom - self.altura
        passo = 8
        ondas = []
        for x in range(r.left, r.right + passo, passo):
            x = min(x, r.right)
            ondas.append((x, topo + round(math.sin(tempo * 2.4 + x * 0.05) * 3)))
        corpo = [(r.left, r.bottom), *ondas, (r.right, r.bottom)]
        pygame.draw.polygon(tela, tuple(cfg["cor"]), corpo)
        pygame.draw.lines(tela, tuple(cfg["cor_brilho"]), False, ondas, 3)
        # Faixas mais escuras no fundo: dão fundura.
        for i in range(1, 4):
            y = topo + 14 * i + round(math.sin(tempo * 1.7 + i) * 2)
            if y < r.bottom - 2:
                pygame.draw.line(tela, tuple(cfg["cor_funda"]), (r.left, y), (r.right, y), 2)
        sorteio = random.Random(id(self) % 997)
        quantas = 10 if estado == EstadoLava.AVISO else 3
        for _ in range(quantas):  # bolhas e fagulhas subindo da superfície
            x = r.left + sorteio.randint(4, max(5, r.width - 4))
            fase = sorteio.uniform(0, 1)
            subida = (fase + tempo * (0.9 if estado == EstadoLava.AVISO else 0.4)) % 1.0
            y = topo - round(subida * (60 if estado == EstadoLava.AVISO else 24))
            cor = cfg["cor_aviso"] if estado == EstadoLava.AVISO else cfg["cor_brilho"]
            pygame.draw.rect(tela, tuple(cor), (x, y, 4, 4))
        if estado == EstadoLava.AVISO:  # a borda pisca: a lava vai subir
            if int(tempo * 8) % 2 == 0:
                pygame.draw.line(tela, tuple(cfg["cor_aviso"]), (r.left, topo), (r.right, topo), 4)


class Geiser:
    def __init__(
        self, area: pygame.Rect, cfg: dict, atraso: float = 0.0, quieto: float | None = None
    ):
        self.area = pygame.Rect(area)
        self.cfg = cfg
        self.quieto = cfg["quieto"] if quieto is None else quieto
        self.atraso = atraso
        self.reiniciar()

    def reiniciar(self) -> None:
        self.tempo = -self.atraso

    @property
    def _ciclo(self) -> float:
        return self.quieto + self.cfg["aviso"] + self.cfg["jorrando"]

    @property
    def estado(self) -> EstadoGeiser:
        if self.tempo < 0:
            return EstadoGeiser.QUIETO
        t = self.tempo % self._ciclo
        if t < self.quieto:
            return EstadoGeiser.QUIETO
        if t < self.quieto + self.cfg["aviso"]:
            return EstadoGeiser.AVISO
        return EstadoGeiser.JORRANDO

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    def perigo(self) -> pygame.Rect | None:
        """A coluna de fogo, só enquanto jorra (um pouco mais fina que o desenho)."""
        if self.estado != EstadoGeiser.JORRANDO:
            return None
        return self.area.inflate(-round(self.area.width * 0.3), -self.cfg["margem_topo"])

    def queima(self, rect: pygame.Rect) -> bool:
        coluna = self.perigo()
        return coluna is not None and coluna.colliderect(rect)

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        r = camera.na_tela(self.area)
        if r.right < 0 or r.left > tela.get_width() or r.bottom < 0 or r.top > tela.get_height():
            return
        cfg = self.cfg
        estado = self.estado
        bico = pygame.Rect(0, 0, r.width, 10)
        bico.midbottom = r.midbottom
        if estado == EstadoGeiser.JORRANDO:
            pulso = round(_faixa(tempo * 30) * 4)
            coluna = pygame.Rect(0, 0, r.width - 8 + pulso, r.height - 6)
            coluna.midbottom = (r.centerx, r.bottom - 6)
            pygame.draw.rect(tela, tuple(cfg["cor_fogo"]), coluna)
            miolo = coluna.inflate(-round(coluna.width * 0.5), -10)
            pygame.draw.rect(tela, tuple(cfg["cor_brilho"]), miolo)
            ponta = [
                (coluna.left, coluna.top),
                (coluna.centerx, coluna.top - 14 - pulso),
                (coluna.right, coluna.top),
            ]
            pygame.draw.polygon(tela, tuple(cfg["cor_fogo"]), ponta)
        elif estado == EstadoGeiser.AVISO:  # o bico brilha e solta fagulhas
            if int(tempo * 14) % 2 == 0:
                pygame.draw.rect(tela, tuple(cfg["cor_aviso"]), bico.inflate(8, 6))
            for i in range(4):
                subida = (tempo * 1.5 + i * 0.25) % 1.0
                x = r.left + 6 + (i * 13) % max(1, r.width - 12)
                pygame.draw.rect(
                    tela, tuple(cfg["cor_aviso"]), (x, r.bottom - 14 - round(subida * 34), 4, 4)
                )
        pygame.draw.rect(tela, tuple(cfg["cor_pedra"]), bico)  # o bico de pedra
        pygame.draw.rect(tela, (30, 16, 12), bico, 2)
        brilho = bico.inflate(-10, -6)
        pygame.draw.rect(
            tela, tuple(cfg["cor_aviso"] if estado != EstadoGeiser.QUIETO else (90, 40, 24)), brilho
        )
