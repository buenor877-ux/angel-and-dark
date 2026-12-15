"""Uma fase: tamanho, colisão, galhos, cipós, perigos, checkpoints, itens, início e chegada.

A fase não sabe de onde veio (Tiled, dicionário de teste). Quem cria é o carregador_fases.py.
"""

from dataclasses import dataclass, field

import pygame

ESPESSURA_PAREDE = 100


@dataclass
class LugarInimigo:
    """Onde um inimigo nasce: o tipo ("javali") e a área dele.

    A fase só guarda o lugar; quem cria o inimigo de verdade é a cena
    (assim a fase não precisa conhecer as classes de inimigo).
    A área é o território: o inimigo nasce no meio, com os pés no fundo dela,
    e não sai dela nem patrulhando nem investindo.
    """

    tipo: str
    area: pygame.Rect
    propriedades: dict = field(default_factory=dict)  # do Tiled (ex.: olhando = "direita")


def _lugar_inimigo(dados: list) -> LugarInimigo:
    """["planta", x, y, largura, altura] e, se quiser, as propriedades no fim."""
    propriedades = dados[5] if len(dados) > 5 else {}
    return LugarInimigo(dados[0], pygame.Rect(*dados[1:5]), propriedades)


@dataclass
class LugarVento:
    """Uma faixa de vento (Parte 21): a área, o lado e o ritmo."""

    area: pygame.Rect
    direcao: str  # direita, esquerda ou cima (corrente de ar)
    troca: bool = False  # muda de lado a cada rajada
    atraso: float = 0.0  # segundos até a primeira rajada
    oculto: bool = False  # só a inteligência da Angel mostra


def _lugar_vento(dados: list) -> "LugarVento":
    """[x, y, largura, altura, direcao, troca?, atraso?, oculto?]."""
    return LugarVento(pygame.Rect(*dados[:4]), *dados[4:])


@dataclass
class LugarLava:
    """Uma lava que sobe e desce (Parte 27): a área até onde ela chega e o ritmo."""

    area: pygame.Rect
    atraso: float = 0.0  # segundos até a primeira subida
    rapida: bool = False  # o ritmo veloz da fuga
    fixa: bool = False  # uma poça sempre cheia


@dataclass
class LugarGeiser:
    """Um gêiser de fogo (Parte 27): a coluna (do bico ao topo) e o ritmo."""

    area: pygame.Rect
    atraso: float = 0.0
    quieto: float | None = None  # tempo parado deste gêiser (None = o padrão do config)


def _lugar_lava(dados: list) -> "LugarLava":
    """[x, y, largura, altura, atraso?, rapida?, fixa?]."""
    return LugarLava(pygame.Rect(*dados[:4]), *dados[4:])


def _lugar_geiser(dados: list) -> "LugarGeiser":
    """[x, y, largura, altura, atraso?, quieto?]."""
    return LugarGeiser(pygame.Rect(*dados[:4]), *dados[4:])


def _lugar_chefe(dados: list) -> "LugarChefe":
    """["arvore_ancia", [x, y, largura, altura], [arena x, y, largura, altura]]."""
    return LugarChefe(dados[0], pygame.Rect(*dados[1]), pygame.Rect(*dados[2]))


@dataclass
class LugarSecreto:
    """Onde fica um item secreto (área no mundo) e a imagem dele, se tiver."""

    area: pygame.Rect
    imagem: pygame.Surface | None = None


@dataclass
class LugarGalhoPodre:
    """Onde fica um galho podre e o desenho dele (quem cria o galho de verdade é a cena)."""

    area: pygame.Rect
    imagem: pygame.Surface | None = None


@dataclass
class LugarCipo:
    """Onde o cipó está preso (âncora) e o tamanho dele, em px."""

    ancora: tuple[int, int]
    comprimento: float


@dataclass
class LugarChefe:
    """Onde o sub-chefe fica (o corpo dele) e a arena da luta."""

    tipo: str
    area: pygame.Rect
    arena: pygame.Rect


class Checkpoint:
    """Bandeirinha que vira o novo ponto de volta quando o personagem passa por ela."""

    def __init__(self, rect: pygame.Rect, imagem: pygame.Surface | None = None):
        self.rect = rect
        self.ativo = False
        self.imagem = imagem
        # Apagada (cinza) até ser ativada.
        self.imagem_apagada = pygame.transform.grayscale(imagem) if imagem else None

    @property
    def pes(self) -> tuple[int, int]:
        """Onde ficam os pés do personagem ao voltar aqui."""
        return self.rect.centerx, self.rect.bottom


class Fase:
    def __init__(
        self,
        largura: int,
        altura: int,
        inicio: tuple[int, int],
        chegada: pygame.Rect,
        plataformas: list[pygame.Rect],
        superficies: list[pygame.Rect] | None = None,
        perigos: list[pygame.Rect] | None = None,
        checkpoints: list[Checkpoint] | None = None,
        inimigos: list[LugarInimigo] | None = None,
        orbes: list[tuple[int, int]] | None = None,
        secretos: list[LugarSecreto] | None = None,
        galhos: list[pygame.Rect] | None = None,
        galhos_podres: list[LugarGalhoPodre] | None = None,
        cipos: list[LugarCipo] | None = None,
        ocultos: list[pygame.Rect] | None = None,
        desenho_oculto: pygame.Surface | None = None,
        chefe: LugarChefe | None = None,
        ventos: list[LugarVento] | None = None,
        lavas: list[LugarLava] | None = None,
        geiseres: list[LugarGeiser] | None = None,
        afundam: list[LugarGalhoPodre] | None = None,
        desenho: pygame.Surface | None = None,
        desenho_frente: pygame.Surface | None = None,
        nome: str = "",
    ):
        self.largura, self.altura = largura, altura
        self.inicio = inicio  # posição dos PÉS do personagem no começo
        self.chegada = chegada
        self.plataformas = plataformas  # retângulos sólidos (já juntados)
        self.galhos = galhos or []  # de mão única: pisa em cima, atravessa por baixo
        self.galhos_podres = galhos_podres or []  # como o galho, mas cai depois de pisado
        self.cipos = cipos or []
        # Plataformas ocultas: já estão em `plataformas` (são sólidas); aqui ficam
        # de novo só para o desenho, que aparece com a inteligência da Angel.
        self.ocultos = ocultos or []
        self.desenho_oculto = desenho_oculto
        self.chefe = chefe  # sub-chefe da fase (Parte 13), ou None
        self.ventos = ventos or []  # faixas de vento (Parte 21)
        self.lavas = lavas or []  # lava que sobe e desce (Parte 27)
        self.geiseres = geiseres or []  # gêiseres de fogo (Parte 27)
        self.afundam = afundam or []  # plataformas que afundam (Parte 27)
        # Superfícies = topos onde dá para pisar. Usadas para conferir o alcance.
        if superficies is None:
            superficies = (
                plataformas
                + self.galhos
                + [g.area for g in self.galhos_podres]
                + [g.area for g in self.afundam]
            )
        self.superficies = superficies
        self.perigos = perigos or []  # encostou, leva dano
        self.checkpoints = sorted(checkpoints or [], key=lambda c: c.rect.x)
        self.inimigos = sorted(inimigos or [], key=lambda i: i.area.x)
        self.orbes = orbes or []  # centro de cada orbe
        self.secretos = sorted(secretos or [], key=lambda s: s.area.x)  # numerados da esquerda
        self.desenho = desenho  # cenário desenhado atrás do personagem
        self.desenho_frente = desenho_frente  # desenhado na frente (água, por exemplo)
        self.nome = nome
        # Paredes invisíveis nas bordas: o personagem não sai do mundo pelos lados.
        self.paredes = [
            pygame.Rect(-ESPESSURA_PAREDE, -altura, ESPESSURA_PAREDE, altura * 3),
            pygame.Rect(largura, -altura, ESPESSURA_PAREDE, altura * 3),
        ]
        self.limite_queda = altura + 100  # passou disto, caiu para fora

    @classmethod
    def de_dados(cls, dados: dict) -> "Fase":
        """Fase simples a partir de um dicionário (usada nos testes)."""
        largura, altura = dados["tamanho"]
        ocultos = [pygame.Rect(*o) for o in dados.get("ocultos", [])]
        return cls(
            largura,
            altura,
            tuple(dados["inicio"]),
            pygame.Rect(*dados["chegada"]),
            [pygame.Rect(*p) for p in dados["plataformas"]] + ocultos,
            perigos=[pygame.Rect(*p) for p in dados.get("perigos", [])],
            checkpoints=[Checkpoint(pygame.Rect(*c)) for c in dados.get("checkpoints", [])],
            inimigos=[_lugar_inimigo(i) for i in dados.get("inimigos", [])],
            orbes=[tuple(o) for o in dados.get("orbes", [])],
            secretos=[LugarSecreto(pygame.Rect(*s)) for s in dados.get("secretos", [])],
            galhos=[pygame.Rect(*g) for g in dados.get("galhos", [])],
            galhos_podres=[LugarGalhoPodre(pygame.Rect(*g)) for g in dados.get("podres", [])],
            cipos=[LugarCipo(tuple(c[:2]), c[2]) for c in dados.get("cipos", [])],
            ocultos=[pygame.Rect(*o) for o in dados.get("ocultos", [])],
            chefe=_lugar_chefe(dados["chefe"]) if "chefe" in dados else None,
            ventos=[_lugar_vento(v) for v in dados.get("ventos", [])],
            lavas=[_lugar_lava(v) for v in dados.get("lavas", [])],
            geiseres=[_lugar_geiser(v) for v in dados.get("geiseres", [])],
            afundam=[LugarGalhoPodre(pygame.Rect(*g)) for g in dados.get("afundam", [])],
        )

    @property
    def tamanho(self) -> tuple[int, int]:
        return self.largura, self.altura

    @property
    def solidos(self) -> list[pygame.Rect]:
        """Tudo em que o personagem bate."""
        return self.plataformas + self.paredes

    def caiu_para_fora(self, rect: pygame.Rect) -> bool:
        return rect.top > self.limite_queda

    def chegou(self, rect: pygame.Rect) -> bool:
        return rect.colliderect(self.chegada)

    def perigo_tocado(self, rect: pygame.Rect) -> pygame.Rect | None:
        """O perigo em que o personagem encostou, ou None."""
        i = rect.collidelist(self.perigos)
        return self.perigos[i] if i != -1 else None

    def ativar_checkpoints(self, rect: pygame.Rect) -> bool:
        """Ativa os checkpoints que o personagem já passou. True se ativou algum novo."""
        novo = False
        for c in self.checkpoints:
            if not c.ativo and rect.centerx >= c.rect.centerx:  # passou, mesmo pulando por cima
                c.ativo = True
                novo = True
        return novo

    def ponto_de_volta(self) -> tuple[int, int]:
        """Pés do personagem ao perder uma vida: último checkpoint ativo, ou o início."""
        ativos = [c for c in self.checkpoints if c.ativo]
        return ativos[-1].pes if ativos else self.inicio

    # ---------- desenho ----------

    def _area(self, tela: pygame.Surface, camera) -> pygame.Rect:
        return pygame.Rect(round(camera.x), round(camera.y), *tela.get_size())

    def desenhar(self, tela: pygame.Surface, cores: dict, camera) -> None:
        if self.desenho is not None:
            # Copia só o pedaço do cenário que a câmera está vendo.
            tela.blit(self.desenho, (0, 0), self._area(tela, camera))
        else:
            # Sem desenho (fases de teste): retângulos simples.
            for p in self.plataformas + self.galhos:
                if p not in self.ocultos:
                    pygame.draw.rect(tela, cores["plataforma"], camera.na_tela(p))
            for p in self.perigos:
                pygame.draw.rect(tela, cores["perigo"], camera.na_tela(p))
            pygame.draw.rect(tela, cores["destaque"], camera.na_tela(self.chegada))

        for c in self.checkpoints:
            imagem = c.imagem if c.ativo else c.imagem_apagada
            if imagem is not None:
                tela.blit(imagem, camera.na_tela(c.rect))
            else:
                cor = cores["destaque"] if c.ativo else cores["plataforma"]
                pygame.draw.rect(tela, cor, camera.na_tela(c.rect))

    def desenhar_ocultos(self, tela: pygame.Surface, camera, tempo: float) -> None:
        """As plataformas ocultas, reveladas pela inteligência: o desenho e um contorno azul."""
        if self.desenho_oculto is not None:
            tela.blit(self.desenho_oculto, (0, 0), self._area(tela, camera))
        pisca = int(tempo * 6) % 2 == 0
        for r in self.ocultos:
            pygame.draw.rect(
                tela, (140, 210, 255) if pisca else (255, 255, 255), camera.na_tela(r), 2
            )

    def desenhar_frente(self, tela: pygame.Surface, camera) -> None:
        """O que fica na frente do personagem (água)."""
        if self.desenho_frente is not None:
            tela.blit(self.desenho_frente, (0, 0), self._area(tela, camera))
