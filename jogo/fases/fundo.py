"""Fundo em camadas com profundidade (parallax).

Cada camada anda num `fator_x` próprio: `0.3` quer dizer que, quando a câmera anda
100 px, a camada anda 30 px. Quanto menor o fator, mais longe a camada parece.

Perspectiva atmosférica: o ar entre nós e o que está longe "lava" as cores. Por isso
cada camada tem uma `nevoa` (0 = cor pura, 1 = some na névoa). As do fundo ficam mais
claras e azuladas; as da frente, mais firmes.

Desempenho (o que aprendemos na versão web):
- TODA camada é desenhada uma vez só, quando a fase carrega (pré-renderização).
  Durante o jogo, cada quadro só "carimba" imagens prontas.
- Nada de transparência por pixel. Cada camada é opaca com uma cor-chave (o rosa
  COR_CHAVE quer dizer "vazio") e compressão RLE, que pula os trechos vazios.
- Os raios de luz parecem meio transparentes, mas não são: é pontilhado (dithering),
  como nos jogos antigos. Metade dos pixels pinta, a outra metade fica vazia.
"""

import math
import random
from pathlib import Path

import pygame

RAIZ = Path(__file__).resolve().parents[2]
COR_CHAVE = (255, 0, 255)  # rosa que não aparece na arte: vira "vazio"

# Matriz de Bayer 4x4: limites de 0 a 15 espalhados de um jeito que o pontilhado
# fica uniforme. Um pixel pinta quando a intensidade passa do limite dele.
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def misturar(cor, outra, quanto: float) -> tuple[int, int, int]:
    """Vai de `cor` (quanto=0) até `outra` (quanto=1)."""
    return tuple(round(a + (b - a) * quanto) for a, b in zip(cor, outra, strict=False))[:3]


def _imagem_vazia(largura: int, altura: int) -> pygame.Surface:
    imagem = pygame.Surface((largura, altura))  # sem SRCALPHA: opaca de propósito
    imagem.fill(COR_CHAVE)
    return imagem


def _finalizar(pequena: pygame.Surface, escala: int) -> pygame.Surface:
    """Aumenta a arte desenhada em "pixels grandes" e liga a cor-chave com RLE."""
    imagem = pygame.transform.scale_by(pequena, escala)
    imagem.set_colorkey(COR_CHAVE, pygame.RLEACCEL)
    return imagem


def _repetir(imagem: pygame.Surface, largura_minima: int) -> pygame.Surface:
    """Emenda a imagem com ela mesma até cobrir a tela: menos blits por quadro."""
    vezes = max(1, math.ceil(largura_minima / imagem.get_width()))
    larga = _imagem_vazia(imagem.get_width() * vezes, imagem.get_height())
    for i in range(vezes):
        larga.blit(imagem, (i * imagem.get_width(), 0))
    larga.set_colorkey(COR_CHAVE, pygame.RLEACCEL)
    return larga


# ---------------------------------------------------------------------------------
# Camadas
# ---------------------------------------------------------------------------------


class Camada:
    """Uma faixa pronta que se repete na horizontal.

    `ancora = "base"`: o pé da faixa fica em `altura` (fração da tela) e o que está
    abaixo é pintado com a cor da camada (o "chão" dela continua para baixo).
    `ancora = "topo"`: o alto da faixa fica em `altura`, e o que está acima é pintado
    (a copa das árvores continua para cima).
    """

    ANCORA = "base"
    PREENCHER = True

    def __init__(self, cfg: dict, geral: dict, tamanho_tela: tuple[int, int]):
        self.cfg = cfg
        self.nome = cfg["nome"]
        self.fator_x = cfg["fator_x"]
        self.fator_y = cfg.get("fator_y", 0.0)
        self.altura = cfg.get("altura", 0.0)
        self.ancora = cfg.get("ancora", self.ANCORA)
        self.vento = cfg.get("vento", 0.0)  # px/s: a camada anda sozinha (nuvens)
        self.largura_tela, self.altura_tela = tamanho_tela
        self.nevoa = cfg.get("nevoa", 0.0)
        self.cor = misturar(cfg["cor"], geral["cor_nevoa"], self.nevoa)
        self.cor_preenchimento = self.cor  # a cor da parte de baixo da faixa
        self.imagem = _repetir(self.montar(geral), self.largura_tela)

    def cor_secundaria(self, chave: str, geral: dict) -> tuple[int, int, int]:
        return misturar(self.cfg[chave], geral["cor_nevoa"], self.nevoa)

    def montar(self, geral: dict) -> pygame.Surface:  # cada tipo desenha a sua
        raise NotImplementedError

    def desenhar(self, tela: pygame.Surface, camera, cam_y_max: float, tempo: float) -> None:
        img = self.imagem
        # Vertical: quando a câmera sobe, a camada desce, mais devagar que a fase.
        ref = self.altura_tela * self.altura - (camera.y - cam_y_max) * self.fator_y
        altura = img.get_height()
        topo = round(ref - altura) if self.ancora == "base" else round(ref)

        # O "chão" da camada continua para baixo (ou a copa, para cima).
        if self.PREENCHER:
            if self.ancora == "base" and topo + altura < self.altura_tela:
                y = max(0, topo + altura)
                tela.fill(self.cor_preenchimento, (0, y, self.largura_tela, self.altura_tela - y))
            elif self.ancora == "topo" and topo > 0:
                tela.fill(self.cor_preenchimento, (0, 0, self.largura_tela, topo))
        if topo >= self.altura_tela or topo + altura <= 0:
            return  # a faixa está fora da tela

        # Horizontal: repete a faixa, deslocada pela câmera vezes o fator.
        largura = img.get_width()
        x = -round(camera.x * self.fator_x + tempo * self.vento) % largura - largura
        while x < self.largura_tela:
            if x + largura > 0:
                tela.blit(img, (x, topo))
            x += largura


class CamadaBlocos(Camada):
    """Silhueta tirada dos blocos de fundo da Kenney.

    Cada bloco do meio da folha tem 3 cores: céu (em cima), a parte clara (moitas,
    nuvens) e a escura (árvores e chão). `parte = "frente"` usa só a escura;
    `parte = "tudo"` usa tudo o que não é céu. A silhueta sai numa cor só (a da camada).
    """

    def montar(self, geral: dict) -> pygame.Surface:
        folha = pygame.image.load(str(RAIZ / geral["imagem"])).convert()
        t = geral["tamanho_bloco"]
        colunas = folha.get_width() // t
        blocos = self.cfg["blocos"]
        pequena = _imagem_vazia(t * len(blocos), t)
        for i, indice in enumerate(blocos):
            espelhar = indice < 0  # número negativo = o mesmo bloco, virado
            indice = abs(indice)
            bloco = folha.subsurface(((indice % colunas) * t, (indice // colunas) * t, t, t))
            if espelhar:
                bloco = pygame.transform.flip(bloco, True, False)
            ceu = bloco.get_at((0, 0))  # canto de cima: céu
            if self.cfg.get("parte", "tudo") == "frente":
                escuro = bloco.get_at((0, t - 1))  # canto de baixo: chão
                mascara = pygame.mask.from_threshold(bloco, escuro, (1, 1, 1, 255))
            else:
                mascara = pygame.mask.from_threshold(bloco, ceu, (1, 1, 1, 255))
                mascara.invert()
            pequena.blit(mascara.to_surface(setcolor=self.cor, unsetcolor=COR_CHAVE), (i * t, 0))
        return _finalizar(pequena, self.cfg["escala"])


class CamadaNuvens(Camada):
    """Nuvens de "pixels grandes", desenhadas por código, com a base reta."""

    PREENCHER = False

    def montar(self, geral: dict) -> pygame.Surface:
        esc = self.cfg["escala"]
        largura = self.cfg["largura"] // esc
        altura = 14
        pequena = _imagem_vazia(largura, altura)
        sorte = random.Random(self.cfg.get("semente", 1))
        for _ in range(self.cfg["quantidade"]):
            cx = sorte.randrange(largura)
            tamanho = sorte.randint(10, 22)
            # cada nuvem: 4 bolas lado a lado, de tamanhos diferentes
            bolas = [(cx - tamanho // 2 + k * tamanho // 3, sorte.randint(3, 6)) for k in range(4)]
            for dx in (-largura, 0, largura):  # desenha 3 vezes: a emenda some
                for x, r in bolas:
                    pygame.draw.circle(pequena, self.cor, (x + dx, altura - r // 2 - 1), r)
        # Corta a última linha: a base fica reta.
        pequena.fill(COR_CHAVE, (0, altura - 1, largura, 1))
        return _finalizar(pequena, esc)


class CamadaRaios(Camada):
    """Raios de sol inclinados, em pontilhado: fortes em cima, sumindo embaixo."""

    ANCORA = "topo"
    PREENCHER = False

    def montar(self, geral: dict) -> pygame.Surface:
        esc = self.cfg["escala"]
        largura = self.cfg["largura"] // esc
        altura = round(self.altura_tela * self.cfg.get("comprimento", 0.8)) // esc
        pequena = _imagem_vazia(largura, altura)
        sorte = random.Random(self.cfg.get("semente", 1))
        inclinacao = self.cfg.get("inclinacao", 0.5)  # quanto anda de lado a cada pixel
        intensidade = self.cfg.get("intensidade", 0.5)  # 0.5 = metade dos pixels, no topo
        raios = [
            (sorte.randrange(largura), sorte.randint(*self.cfg.get("grossura", [6, 14])))
            for _ in range(self.cfg["quantidade"])
        ]
        for y in range(altura):
            forca = intensidade * (1 - y / altura)  # some aos poucos para baixo
            for x0, grossura in raios:
                inicio = round(x0 - y * inclinacao)
                for x in range(inicio, inicio + grossura):
                    xr = x % largura  # dá a volta: a faixa emenda sem costura
                    if forca * 16 > BAYER[y % 4][xr % 4]:
                        pequena.set_at((xr, y), self.cor)
        return _finalizar(pequena, esc)


class CamadaTroncos(Camada):
    """Mata perto: troncos altos, copas e moitas no pé, desenhados por código."""

    def montar(self, geral: dict) -> pygame.Surface:
        esc = self.cfg["escala"]
        largura = self.cfg["largura"] // esc
        altura = self.cfg["altura_faixa"] // esc
        cor_copa = self.cor_secundaria("cor_copa", geral)
        self.cor_preenchimento = cor_copa  # o pé da faixa são moitas
        pequena = _imagem_vazia(largura, altura)
        sorte = random.Random(self.cfg.get("semente", 1))

        passo = largura / self.cfg["quantidade"]
        for i in range(self.cfg["quantidade"]):
            x = round(i * passo + sorte.uniform(0, passo * 0.6))
            grossura = sorte.randint(*self.cfg.get("grossura", [3, 6]))
            topo = sorte.randint(altura // 6, altura // 3)
            lado = sorte.choice((-1, 1))  # para que lado sai o galho
            gy = topo + (altura - topo) // 3
            for dx in (-largura, 0, largura):  # emenda sem costura
                pygame.draw.rect(pequena, self.cor, (x + dx, topo, grossura, altura - topo))
                galho = (x + dx + lado * 6, gy - 5)
                pygame.draw.line(pequena, self.cor, (x + dx, gy), galho, 2)
            # copa: um cacho de círculos no alto do tronco
            bolas = [
                (sorte.randint(-12, 12), sorte.randint(-8, 4), sorte.randint(6, 11))
                for _ in range(7)
            ]
            for dx in (-largura, 0, largura):
                for bx, by, r in bolas:
                    pygame.draw.circle(pequena, cor_copa, (x + dx + bx, topo + by), r)

        # moitas no pé, de ponta a ponta
        x = 0
        while x < largura:
            r = sorte.randint(3, 6)
            for dx in (-largura, 0, largura):
                pygame.draw.circle(pequena, cor_copa, (x + dx, altura - 1), r)
            x += r + sorte.randint(1, 3)
        pequena.fill(cor_copa, (0, altura - 2, largura, 2))
        return _finalizar(pequena, esc)


class CamadaCopa(Camada):
    """Folhagem bem perto, pendurada no alto da tela: dá a sensação de mata fechada."""

    ANCORA = "topo"

    def montar(self, geral: dict) -> pygame.Surface:
        esc = self.cfg["escala"]
        largura = self.cfg["largura"] // esc
        altura = self.cfg["altura_faixa"] // esc
        pequena = _imagem_vazia(largura, altura)
        sorte = random.Random(self.cfg.get("semente", 1))
        cheio = altura // 3  # faixa de cima, toda fechada
        pequena.fill(self.cor, (0, 0, largura, cheio))
        x = 0
        while x < largura:
            r = sorte.randint(3, 7)
            # algumas folhas descem mais, em cachos
            fundo = cheio + sorte.randint(-1, altura - cheio - r)
            for dx in (-largura, 0, largura):
                pygame.draw.circle(pequena, self.cor, (x + dx, fundo), r)
                pygame.draw.rect(pequena, self.cor, (x + dx - r, 0, 2 * r, fundo))
            x += r + sorte.randint(0, 3)
        return _finalizar(pequena, esc)


class CamadaCastelo(Camada):
    """Silhueta de castelos ao longe (Fase 2, Parte 23): muralhas com ameias e torres
    de telhado pontudo, desenhadas por código e repetidas na horizontal."""

    def montar(self, geral: dict) -> pygame.Surface:
        esc = self.cfg["escala"]
        largura = self.cfg["largura"] // esc
        altura = self.cfg["altura_faixa"] // esc
        pequena = _imagem_vazia(largura, altura)
        sorte = random.Random(self.cfg.get("semente", 1))
        muralha = altura // 3  # altura da muralha
        cor_telhado = self.cor_secundaria("cor_telhado", geral)

        def ameias(x0: int, x1: int, topo: int) -> None:
            for x in range(x0, x1, 4):  # dente, vão, dente...
                pygame.draw.rect(pequena, self.cor, (x, topo - 2, 2, 2))

        for dx in (-largura, 0, largura):  # emenda sem costura
            pygame.draw.rect(pequena, self.cor, (dx, altura - muralha, largura, muralha))
        x = 0
        torres = []
        while x < largura:
            torres.append((x, sorte.randint(5, 9), sorte.randint(altura // 2, altura - 4)))
            x += sorte.randint(30, 60)
        for dx in (-largura, 0, largura):
            ameias(dx, dx + largura, altura - muralha)
            for tx, grossura, alto in torres:
                x0 = tx + dx
                topo = altura - alto
                pygame.draw.rect(pequena, self.cor, (x0, topo, grossura, alto))
                telhado = [
                    (x0 - 1, topo),
                    (x0 + grossura // 2, topo - grossura),
                    (x0 + grossura, topo),
                ]
                pygame.draw.polygon(pequena, cor_telhado, telhado)
                pygame.draw.rect(
                    pequena,
                    misturar(self.cor, (255, 236, 160), 0.5),
                    (x0 + grossura // 2 - 1, topo + 4, 1, 2),
                )
        return _finalizar(pequena, esc)


class CamadaImagem(Camada):
    """Uma pintura pronta (Parte 28, o vulcão): ocupa a tela toda e anda devagar.

    A imagem é espelhada e emendada com ela mesma, então a faixa se repete sem emenda
    visível. É opaca (cobre o céu e as camadas de trás), por isso não usa o preenchimento.
    """

    ANCORA = "topo"
    PREENCHER = False

    def montar(self, geral: dict) -> pygame.Surface:
        pintura = pygame.image.load(RAIZ / self.cfg["arquivo"]).convert()
        pintura = pygame.transform.smoothscale(
            pintura,
            (
                round(pintura.get_width() * self.altura_tela / pintura.get_height()),
                self.altura_tela,
            ),
        )
        par = _imagem_vazia(pintura.get_width() * 2, pintura.get_height())
        par.blit(pintura, (0, 0))
        par.blit(pygame.transform.flip(pintura, True, False), (pintura.get_width(), 0))
        return par


class CamadaParticulas:
    """Pontinhos de luz (pólen) flutuando devagar e piscando.

    Não usa imagem: cada pontinho é um `fill` de poucos pixels, então custa quase nada.
    """

    def __init__(self, cfg: dict, geral: dict, tamanho_tela: tuple[int, int]):
        self.cfg = cfg
        self.nome = cfg["nome"]
        self.fator_x = cfg["fator_x"]
        self.fator_y = cfg.get("fator_y", 0.0)
        self.largura_tela, self.altura_tela = tamanho_tela
        self.cor = tuple(cfg["cor"])
        self.tamanho = cfg.get("tamanho", 3)
        sorte = random.Random(cfg.get("semente", 1))
        y_min, y_max = cfg.get("faixa_altura", [0.2, 0.8])
        self.pontos = [
            (
                sorte.uniform(0, self.largura_tela),
                sorte.uniform(y_min, y_max) * self.altura_tela,
                sorte.uniform(0, math.tau),  # fase: cada um pisca e balança na sua hora
                sorte.uniform(0.6, 1.4),  # ritmo próprio
            )
            for _ in range(cfg["quantidade"])
        ]

    def desenhar(self, tela: pygame.Surface, camera, cam_y_max: float, tempo: float) -> None:
        desloc_x = camera.x * self.fator_x
        desloc_y = (camera.y - cam_y_max) * self.fator_y
        amplitude, subida = self.cfg.get("balanco", 12), self.cfg.get("subida", 6)
        lado = self.tamanho
        for x, y, fase, ritmo in self.pontos:
            if math.sin(tempo * 2.2 * ritmo + fase) < -0.2:
                continue  # apagado agora: o pisca-pisca
            px = (x + math.sin(tempo * 0.7 * ritmo + fase) * amplitude - desloc_x) % (
                self.largura_tela + lado
            ) - lado
            py = (y - tempo * subida * ritmo - desloc_y) % self.altura_tela
            tela.fill(self.cor, (round(px), round(py), lado, lado))


TIPOS = {
    "blocos": CamadaBlocos,
    "nuvens": CamadaNuvens,
    "raios": CamadaRaios,
    "troncos": CamadaTroncos,
    "copa": CamadaCopa,
    "particulas": CamadaParticulas,
    "castelo": CamadaCastelo,
    "imagem": CamadaImagem,
}


# ---------------------------------------------------------------------------------
# O fundo inteiro
# ---------------------------------------------------------------------------------


class Fundo:
    def __init__(self, cfg: dict, tamanho_tela: tuple[int, int], cam_y_max: float):
        """cfg vem de config/fases.toml, bloco [<fase>.fundo] e a lista de camadas."""
        self.cfg = cfg
        self.largura_tela, self.altura_tela = tamanho_tela
        self.cam_y_max = cam_y_max  # altura da câmera no ponto mais baixo da fase
        self.tempo = 0.0  # para o que anda sozinho (nuvens, pólen)

        # Céu em degradê "de faixas" (cada faixa é um fill: rápido e com cara de pixel art).
        ceu = cfg["ceu"]
        n = ceu["faixas"]
        alto = self.altura_tela * ceu.get("altura", 0.6)
        self.faixas_ceu = []  # (cor, y, altura) de cada faixa
        for i in range(n):
            y0 = round(alto * i / n)
            y1 = round(alto * (i + 1) / n) if i < n - 1 else self.altura_tela  # a última desce
            cor = misturar(ceu["cor_topo"], ceu["cor_horizonte"], i / (n - 1))
            self.faixas_ceu.append((cor, y0, y1 - y0))

        # Do fundo para a frente: a ordem da lista é a ordem de desenho.
        self.camadas = [TIPOS[c["tipo"]](c, cfg, tamanho_tela) for c in cfg["camadas"]]

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        for cor, y, altura in self.faixas_ceu:
            tela.fill(cor, (0, y, self.largura_tela, altura))
        for camada in self.camadas:
            camada.desenhar(tela, camera, self.cam_y_max, self.tempo)
