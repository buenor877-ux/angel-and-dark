"""Carrega fases feitas no Tiled (assets/mapas/<nome>.tmx).

É o único lugar do jogo que conhece o Tiled e o pytmx. Se um dia trocar de editor
(LDtk, por exemplo), só este arquivo muda: o resto do jogo continua recebendo uma Fase.

Combinado com o mapa:
- camada de blocos com a propriedade `solido = true` → o personagem bate nela;
- camada de blocos com `perigo = true` → encostou, leva dano. A propriedade
  `altura_dano` (0 a 1) diz quanto do bloco, de baixo para cima, machuca;
- camada de blocos com `frente = true` → desenhada na frente do personagem (água);
- camada de blocos com `galho = true` → plataforma de mão única: o personagem pisa
  em cima, mas atravessa por baixo (pula "através" do galho);
- camada de blocos com `oculto = true` → sólida como o chão, mas INVISÍVEL: só
  aparece com a super inteligência da Angel. (O Dark também pisa nela; só não a vê.)
  Com `galho = true` junto, vira um galho invisível (de mão única);
- camada de blocos com `parede = true` → sólida, mas o topo NÃO conta como chão
  (ex.: o tronco gigante que vai até o teto do mundo). Ela é só um obstáculo.
- camada de blocos com `podre = true` → cada trecho seguido de blocos vira um
  galho podre (mão única, treme e cai depois de pisado). Os blocos pintados são o
  desenho dele, então esta camada não entra no desenho fixo do cenário;
- outras camadas de blocos → só desenho atrás do personagem (decoração);
- camada de objetos "objetos": ponto "inicio" (pés), retângulo "chegada" e
  objetos-bloco "checkpoint" (podem ser vários) e retângulos de inimigo, com o
  nome do tipo ("javali", "planta" ou "vespa"). O retângulo do inimigo é o
  território dele: quem anda no chão fica com os pés no fundo do retângulo e vai
  até as pontas; a vespa voa dentro dele. Propriedades do objeto (ex.: olhando =
  "direita") chegam ao inimigo.
- orbes, na mesma camada "objetos": um ponto (ou bloco) "orbe" é uma orbe só;
  uma linha (polilinha) "orbes" com a propriedade `quantidade` espalha essa
  quantidade de orbes por igual ao longo da linha, da primeira à última ponta.
  Assim uma fileira ou um arco de orbes é UM objeto no Tiled, fácil de mover;
- objeto-bloco "secreto": um item secreto (a imagem do bloco é a do jogo);
- retângulo com o nome do sub-chefe ("arvore_ancia"): o corpo dele; e um
  retângulo "arena": onde a luta acontece (ao entrar, a arena fecha);
- retângulo "vento" (Parte 21): uma faixa de vento. Propriedades: `direcao`
  ("direita", "esquerda" ou "cima" para uma corrente de ar), `troca` (muda de lado
  a cada rajada), `atraso` (segundos) e `oculto` (só a inteligência da Angel mostra);
- retângulo "lava" (Parte 27): a lava que sobe e desce; é até onde ela chega no ponto
  mais alto. Propriedades: `atraso` (segundos), `rapida` (o ritmo veloz da fuga) e
  `fixa` (uma poça sempre cheia);
- retângulo "geiser" (Parte 27): a coluna de fogo, do bico (embaixo) ao topo.
  Propriedades: `atraso` e `quieto` (segundos parado);
- camada de blocos com a propriedade `afunda` (Parte 27): plataformas de pedra que
  tremem, afundam na lava e voltam, como o galho podre, mas mais devagar;
- linha "cipo" de 2 pontas: a primeira é onde o cipó está preso (âncora), a
  segunda é a ponta dele quando está parado. O tamanho do cipó é essa distância.
"""

from pathlib import Path

import pygame
import pytmx

from jogo.fases.fase import (
    Checkpoint,
    Fase,
    LugarChefe,
    LugarCipo,
    LugarGalhoPodre,
    LugarGeiser,
    LugarInimigo,
    LugarLava,
    LugarSecreto,
    LugarVento,
)

# Nomes de objeto que viram inimigo (os 3 últimos são da Fase 2, Medieval).
TIPOS_INIMIGO = {
    "javali",
    "planta",
    "vespa",
    "cavaleiro",
    "arqueiro",
    "gargula",
    "salamandra",
    "golem_magma",
    "morcego_brasa",
}
TIPOS_CHEFE = {
    "arvore_ancia",
    "general_do_vento",
    "fenix_corrompida",
}  # nomes de objeto que viram sub-chefe

RAIZ = Path(__file__).resolve().parents[2]
PASTA_MAPAS = RAIZ / "assets" / "mapas"

# Cor que significa "vazio" nas camadas do cenário. Não aparece na arte da Kenney
# (conferido: nenhum pixel rosa e nenhum pixel semitransparente).
COR_CHAVE = (255, 0, 255)


def _camada_vazia(tamanho: tuple[int, int]) -> pygame.Surface:
    """Imagem do tamanho do mundo, toda "vazia", pronta para receber blocos.

    Por que não usar transparência por pixel (SRCALPHA): a cada quadro o navegador
    misturava todos os pixels da tela, até os vazios, e cada camada custava ~16 ms
    (o limite para 60 FPS é 16,7 ms). Pixel art não tem meio-transparente, então
    uma cor-chave com RLE (que pula os trechos vazios de uma vez) dá o mesmo visual.
    """
    camada = pygame.Surface(tamanho)
    camada.fill(COR_CHAVE)
    camada.set_colorkey(COR_CHAVE, pygame.RLEACCEL)
    return camada


def carregar(nome: str, escala: int) -> Fase:
    mapa = pytmx.load_pygame(str(PASTA_MAPAS / f"{nome}.tmx"))
    tam = mapa.tilewidth * escala  # tamanho do bloco no jogo, em pixels
    tamanho_mundo = (mapa.width * tam, mapa.height * tam)

    solidos = [[False] * mapa.width for _ in range(mapa.height)]
    galhos = [[False] * mapa.width for _ in range(mapa.height)]
    podres: dict[tuple[int, int], pygame.Surface] = {}  # (coluna, linha) → bloco
    afundam: dict[tuple[int, int], pygame.Surface] = {}  # as plataformas que afundam
    perigos = []
    desenho = _camada_vazia(tamanho_mundo)
    desenho_frente = None
    desenho_oculto = None
    ocultos = [[False] * mapa.width for _ in range(mapa.height)]
    paredes = [[False] * mapa.width for _ in range(mapa.height)]

    for camada in mapa.visible_layers:
        if not isinstance(camada, pytmx.TiledTileLayer):
            continue
        props = camada.properties
        e_solida = bool(props.get("solido", False))
        e_perigo = bool(props.get("perigo", False))
        altura_dano = float(props.get("altura_dano", 1.0))
        if props.get("podre", False) or props.get("afunda", False):
            destino_podre = podres if props.get("podre", False) else afundam
            for x, y, gid in camada.iter_data():
                imagem = gid and mapa.get_tile_image_by_gid(gid)
                if imagem:
                    destino_podre[(x, y)] = pygame.transform.scale(imagem, (tam, tam))
            continue
        e_galho = bool(props.get("galho", False))
        e_oculto = bool(props.get("oculto", False))
        e_parede = bool(props.get("parede", False))
        e_solida = e_solida or e_parede or (e_oculto and not e_galho)
        if e_oculto:
            desenho_oculto = desenho_oculto or _camada_vazia(tamanho_mundo)
            destino = desenho_oculto
        elif props.get("frente", False):
            desenho_frente = desenho_frente or _camada_vazia(tamanho_mundo)
            destino = desenho_frente
        else:
            destino = desenho

        for x, y, gid in camada.iter_data():
            if not gid:
                continue
            imagem = mapa.get_tile_image_by_gid(gid)
            if imagem is not None:
                destino.blit(pygame.transform.scale(imagem, (tam, tam)), (x * tam, y * tam))
            if e_solida:
                solidos[y][x] = True
            if e_galho:
                galhos[y][x] = True
            if e_oculto:
                ocultos[y][x] = True
            if e_parede:
                paredes[y][x] = True
            if e_perigo:
                perigos.append(_area_de_dano(x, y, tam, altura_dano))

    inicio = chegada = None
    checkpoints = []
    inimigos = []
    orbes = []
    secretos = []
    cipos = []
    chefe = arena = None
    ventos = []
    lavas = []
    geiseres = []
    for o in mapa.get_layer_by_name("objetos"):
        if o.name == "inicio":
            inicio = (round(o.x * escala), round(o.y * escala))
        elif o.name == "chegada":
            chegada = _escalar(o, escala)
        elif o.name == "checkpoint":
            img = o.image and pygame.transform.scale(o.image, (tam, tam))
            checkpoints.append(Checkpoint(_escalar(o, escala), img))
        elif o.name in TIPOS_INIMIGO:
            inimigos.append(LugarInimigo(o.name, _escalar(o, escala), dict(o.properties)))
        elif o.name == "orbe":
            orbes.append(_escalar(o, escala).center)
        elif o.name == "orbes":
            pontos = [(p.x * escala, p.y * escala) for p in o.points]
            orbes.extend(espalhar(pontos, int(o.properties.get("quantidade", 2))))
        elif o.name == "secreto":
            img = o.image and pygame.transform.scale(o.image, (tam, tam))
            secretos.append(LugarSecreto(_escalar(o, escala), img))
        elif o.name in TIPOS_CHEFE:
            chefe = (o.name, _escalar(o, escala))
        elif o.name == "arena":
            arena = _escalar(o, escala)
        elif o.name == "vento":
            props = o.properties
            ventos.append(
                LugarVento(
                    _escalar(o, escala),
                    props.get("direcao", "direita"),
                    bool(props.get("troca", False)),
                    float(props.get("atraso", 0.0)),
                    bool(props.get("oculto", False)),
                )
            )
        elif o.name == "lava":
            props = o.properties
            lavas.append(
                LugarLava(
                    _escalar(o, escala),
                    float(props.get("atraso", 0.0)),
                    bool(props.get("rapida", False)),
                    bool(props.get("fixa", False)),
                )
            )
        elif o.name == "geiser":
            props = o.properties
            quieto = props.get("quieto")
            geiseres.append(
                LugarGeiser(
                    _escalar(o, escala),
                    float(props.get("atraso", 0.0)),
                    None if quieto is None else float(quieto),
                )
            )
        elif o.name == "cipo":
            (ax, ay), (px, py) = [(p.x * escala, p.y * escala) for p in o.points[:2]]
            comprimento = ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
            cipos.append(LugarCipo((round(ax), round(ay)), comprimento))
    if inicio is None or chegada is None:
        raise ValueError(f"{nome}.tmx precisa dos objetos 'inicio' e 'chegada'")

    if (chefe is None) != (arena is None):
        raise ValueError(f"{nome}.tmx: o sub-chefe e a 'arena' andam juntos")
    lugar_chefe = LugarChefe(chefe[0], chefe[1], arena) if chefe else None
    rects_galhos = juntar_blocos(galhos, tam)
    galhos_podres = juntar_podres(podres, tam)
    plataformas_afundam = juntar_podres(afundam, tam)
    superficies = achar_superficies(solidos, tam, paredes) + rects_galhos
    superficies += [g.area for g in galhos_podres + plataformas_afundam]
    return Fase(
        largura=tamanho_mundo[0],
        altura=tamanho_mundo[1],
        inicio=inicio,
        chegada=chegada,
        plataformas=juntar_blocos(solidos, tam),
        superficies=superficies,
        perigos=perigos,
        checkpoints=checkpoints,
        inimigos=inimigos,
        orbes=orbes,
        secretos=secretos,
        galhos=rects_galhos,
        ocultos=juntar_blocos(ocultos, tam),
        desenho_oculto=desenho_oculto,
        chefe=lugar_chefe,
        ventos=ventos,
        lavas=lavas,
        geiseres=geiseres,
        afundam=plataformas_afundam,
        galhos_podres=galhos_podres,
        cipos=cipos,
        desenho=desenho,
        desenho_frente=desenho_frente,
        nome=mapa.properties.get("nome", nome),
    )


def _escalar(objeto, escala: int) -> pygame.Rect:
    return pygame.Rect(
        round(objeto.x * escala),
        round(objeto.y * escala),
        round(objeto.width * escala),
        round(objeto.height * escala),
    )


def espalhar(pontos: list[tuple[float, float]], quantidade: int) -> list[tuple[int, int]]:
    """`quantidade` posições à mesma distância umas das outras ao longo da linha.

    A primeira fica na primeira ponta e a última na última ponta.
    """
    trechos = list(zip(pontos, pontos[1:], strict=False))
    comprimentos = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in trechos]
    total = sum(comprimentos)
    if quantidade == 1 or total == 0:
        return [(round(pontos[0][0]), round(pontos[0][1]))] * quantidade
    resultado = []
    for i in range(quantidade):
        falta = total * i / (quantidade - 1)  # quanto andar desde a primeira ponta
        for n, ((a, b), comp) in enumerate(zip(trechos, comprimentos, strict=True)):
            ultimo = n == len(trechos) - 1
            if falta <= comp or ultimo:  # o ponto cai neste trecho
                t = min(1.0, falta / comp) if comp else 0.0
                resultado.append((round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)))
                break
            falta -= comp
    return resultado


def juntar_podres(blocos: dict[tuple[int, int], pygame.Surface], tam: int) -> list:
    """Cada sequência de blocos na mesma linha vira UM galho podre, com o desenho deles."""
    galhos = []
    for x, y in sorted(blocos, key=lambda c: (c[1], c[0])):
        if (x - 1, y) in blocos:
            continue  # não é o começo de um trecho
        fim = x
        while (fim + 1, y) in blocos:
            fim += 1
        imagem = _camada_vazia(((fim - x + 1) * tam, tam))
        for i in range(x, fim + 1):
            imagem.blit(blocos[(i, y)], ((i - x) * tam, 0))
        area = pygame.Rect(x * tam, y * tam, (fim - x + 1) * tam, tam)
        galhos.append(LugarGalhoPodre(area, imagem))
    return galhos


def _area_de_dano(x: int, y: int, tam: int, altura_dano: float) -> pygame.Rect:
    """Só a parte de baixo do bloco machuca (o espinho não ocupa o bloco todo).

    Também encolhe um pouco dos lados: raspar na pontinha não deve doer.
    """
    altura = max(1, round(tam * altura_dano))
    margem = round(tam * 0.15)
    return pygame.Rect(x * tam + margem, (y + 1) * tam - altura, tam - 2 * margem, altura)


def juntar_blocos(solidos: list[list[bool]], tam: int) -> list[pygame.Rect]:
    """Junta blocos vizinhos em retângulos maiores.

    Testar colisão com 287 blocos a cada quadro é desperdício: juntando as sequências
    na horizontal e depois as faixas iguais na vertical, sobram poucos retângulos.
    """
    faixas: dict[tuple[int, int], pygame.Rect] = {}  # (início, fim) da faixa → retângulo aberto
    resultado = []
    for y, linha in enumerate(solidos):
        atuais = set()
        x = 0
        while x < len(linha):
            if not linha[x]:
                x += 1
                continue
            inicio = x
            while x < len(linha) and linha[x]:
                x += 1
            chave = (inicio, x)
            atuais.add(chave)
            if chave in faixas:
                faixas[chave].height += tam  # mesma faixa da linha de cima: cresce para baixo
            else:
                faixas[chave] = pygame.Rect(inicio * tam, y * tam, (x - inicio) * tam, tam)
        for chave in list(faixas):
            if chave not in atuais:  # a faixa acabou
                resultado.append(faixas.pop(chave))
    resultado.extend(faixas.values())
    return resultado


def achar_superficies(
    solidos: list[list[bool]], tam: int, paredes: list[list[bool]] | None = None
) -> list[pygame.Rect]:
    """Topos onde dá para pisar: bloco sólido com espaço vazio logo acima.

    Blocos de `paredes` não contam (são obstáculos, ninguém precisa pisar neles).
    """

    def e_topo(x: int, y: int) -> bool:
        if not solidos[y][x] or (paredes and paredes[y][x]):
            return False
        return y == 0 or not solidos[y - 1][x]

    superficies = []
    for y, linha in enumerate(solidos):
        x = 0
        while x < len(linha):
            if not e_topo(x, y):
                x += 1
                continue
            inicio = x
            while x < len(linha) and e_topo(x, y):
                x += 1
            superficies.append(pygame.Rect(inicio * tam, y * tam, (x - inicio) * tam, tam))
    return superficies
