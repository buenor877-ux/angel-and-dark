"""Recorta as folhas de sprites geradas no ChatGPT e monta as do jogo (Partes 14 e 15).

Uso:  uv run python scripts/recortar_sprites.py

Entrada: docs/conceitos/<fonte>_sprites_v1.png (a folha grande, fundo magenta).
Saída:   assets/imagens/<pasta>/<nome>.png  (os quadros já no tamanho do jogo)
         assets/imagens/<pasta>/<nome>.toml (onde está cada quadro na folha)
Uma folha de entrada pode virar várias de saída: a dos inimigos vira javali, planta
e vespa (ver FOLHAS).

Por que um script e não recortar à mão: se o ChatGPT gerar uma folha nova (v2),
é só trocar o arquivo e rodar de novo. O jogo só lê a saída, pequena e pronta.

Como funciona:
1. Tudo que é quase magenta vira fundo (a imagem da IA não tem um magenta exato).
2. Cada quadro é um retângulo da folha (QUADROS, abaixo). Os efeitos que a IA
   desenhou junto (o raio, a luz) são cortados: o jogo desenha os dele.
3. O quadro é reduzido para o tamanho do jogo. A borda fica escura (vira contorno)
   e o fundo volta a ser o magenta puro que o jogo usa como "vazio".
"""

import os
import sys
import tomllib
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "docs" / "conceitos"
IMAGENS = RAIZ / "assets" / "imagens"
COR_CHAVE = (255, 0, 255)
MAGENTA = (250, 5, 250)
TOLERANCIA = (80, 80, 80, 255)  # quão longe do magenta ainda conta como fundo
COR_BORDA = (24, 14, 30)  # cor da borda que sobra ao reduzir: vira um contorno escuro
ALTURA_PARADO = 54  # altura do quadro "parado" no jogo (o corpo tem 48; o cabelo passa)

# Os quadros de cada folha: (x, y, largura, altura) na folha original.
# Os retângulos saíram de uma busca pelos pedaços não magenta, e os efeitos foram
# cortados na mão (a largura menor nos ataques).
QUADROS = {
    "angel": {
        "parado": [(472, 18, 96, 166), (630, 18, 96, 166), (790, 18, 95, 166), (952, 18, 95, 166)],
        "correndo": [
            (278, 196, 134, 170),
            (446, 195, 140, 170),
            (634, 196, 119, 172),
            (792, 196, 132, 170),
            (960, 196, 129, 172),
            (1126, 196, 143, 172),
        ],
        "pulo": [(587, 382, 116, 160), (806, 382, 112, 160)],
        "ataque1": [(376, 536, 150, 145), (600, 536, 150, 145), (913, 536, 150, 145)],
        "ataque2": [(390, 690, 130, 142), (666, 690, 150, 142), (932, 690, 158, 142)],
        "cipo": [(505, 850, 99, 162)],
        "dano": [(800, 854, 132, 158)],
    },
    "dark": {
        "parado": [
            (279, 13, 119, 191),
            (455, 13, 123, 191),
            (638, 13, 120, 191),
            (820, 13, 122, 191),
        ],
        "correndo": [
            (34, 234, 170, 194),
            (231, 234, 160, 194),
            (419, 234, 159, 194),
            (608, 234, 157, 194),
            (795, 234, 175, 194),
            (1001, 234, 165, 194),
        ],
        "pulo": [(437, 435, 148, 185), (641, 470, 127, 160)],
        "ataque1": [(187, 628, 174, 169), (429, 628, 176, 169), (757, 628, 176, 169)],
        "ataque2": [(235, 808, 182, 173), (490, 808, 201, 173), (776, 808, 195, 173)],
        "cipo": [(93, 1050, 123, 214)],
        "dano": [(351, 1038, 157, 212)],
        "sombra": [(636, 1123, 190, 123), (924, 1150, 232, 96)],
    },
    # Parte 15. Aqui os retângulos têm folga: o quadro é aparado no desenho depois.
    "javali": {
        "andando": [
            (176, 34, 248, 162),
            (472, 34, 248, 162),
            (770, 34, 246, 162),
            (1064, 34, 245, 162),
        ],
        "aviso": [(441, 216, 267, 144), (792, 216, 249, 144)],
        "investindo": [
            (142, 380, 275, 150),
            (451, 380, 276, 150),
            (763, 380, 283, 150),
            (1092, 380, 278, 150),
        ],
    },
    "planta": {
        "parada": [(156, 550, 192, 212), (405, 550, 192, 212)],
        "cuspindo": [(678, 548, 172, 218), (911, 550, 172, 216), (1141, 559, 171, 205)],
        "semente": [(1370, 661, 66, 63)],
    },
    "vespa": {
        "voando": [(325, 790, 200, 188), (644, 793, 191, 193), (971, 786, 189, 200)],
    },
    # Parte 25: os inimigos da Fase 2 (docs/09, seção 6.1). A folha não trouxe o quadro
    # de "soltando a flecha": o arqueiro usa o 2º quadro de "mirando".
    "cavaleiro": {
        "andando": [
            (58, 51, 192, 219),
            (322, 48, 190, 219),
            (582, 48, 162, 222),
            (839, 48, 142, 232),
        ],
        "aviso": [(1079, 18, 141, 266), (1332, 28, 152, 261)],
        "golpe": [(18, 360, 220, 190), (278, 364, 234, 186)],
    },
    "arqueiro": {
        "parado": [(602, 368, 153, 187), (834, 361, 149, 192)],
        "mirando": [(1051, 360, 169, 192), (1301, 364, 171, 188)],
        "flecha": [(75, 722, 173, 44)],
    },
    "gargula": {
        "dormindo": [(420, 638, 168, 234)],
        "acordando": [(654, 643, 168, 229)],
        "mergulhando": [(860, 607, 303, 256), (1200, 607, 312, 270)],
    },
    # Parte 26: o General do Vento (docs/09, seção 6.2). Esta folha olha para a DIREITA.
    "general_do_vento": {
        "parado": [(66, 22, 207, 270), (308, 22, 208, 271)],
        "recuando": [(558, 82, 234, 210)],
        "investindo": [(824, 101, 389, 191), (1162, 106, 364, 186)],
        "girando": [(134, 380, 269, 266), (475, 339, 292, 327)],
        "pulo": [(808, 352, 273, 254)],
        "cravando": [(1105, 413, 249, 253)],
        "purificado": [(235, 678, 244, 294)],
    },
    "arvore_ancia": {
        "corrompida": [(6, 80, 387, 511)],
        "sacudindo": [(402, 78, 376, 513)],  # alterna com o "corrompida" no jogo
        "olhos_acesos": [(780, 80, 376, 511)],
        "purificada": [(1162, 80, 370, 511)],
        "raiz": [(408, 659, 366, 278)],
        "fruto": [(923, 740, 117, 129)],
    },
}

# Cada folha do jogo: de que imagem sai, para que pasta vai e o tamanho no jogo.
# `referencia` = (animação, altura em px no jogo): a escala sai do 1º quadro dela.
# `alturas` = animações com tamanho próprio (a raiz e o fruto não seguem a árvore).
# `limpar` = tirar os pedacinhos soltos (nos personagens, as estrelinhas do dano).
# `aparar` = cortar a folga em volta do desenho (os pés ficam no fundo do quadro).
FOLHAS = {
    "angel": {"fonte": "angel", "pasta": "personagens", "referencia": ("parado", ALTURA_PARADO)},
    "dark": {"fonte": "dark", "pasta": "personagens", "referencia": ("parado", ALTURA_PARADO)},
    "javali": {"fonte": "inimigos", "pasta": "inimigos", "referencia": ("andando", 36)},
    "planta": {
        "fonte": "inimigos",
        "pasta": "inimigos",
        "referencia": ("parada", 46),
        "alturas": {"semente": 14},
    },
    "vespa": {"fonte": "inimigos", "pasta": "inimigos", "referencia": ("voando", 34)},
    "cavaleiro": {"fonte": "inimigos_medieval", "pasta": "inimigos", "referencia": ("andando", 50)},
    "arqueiro": {
        "fonte": "inimigos_medieval",
        "pasta": "inimigos",
        "referencia": ("parado", 46),
        "alturas": {"flecha": 9},
    },
    "gargula": {"fonte": "inimigos_medieval", "pasta": "inimigos", "referencia": ("dormindo", 40)},
    "general_do_vento": {
        "fonte": "general_do_vento",
        "pasta": "inimigos",
        "referencia": ("parado", 124),
        "olhando": 1,  # a folha dele olha para a direita
    },
    "arvore_ancia": {
        "fonte": "arvore_ancia",
        "pasta": "inimigos",
        "referencia": ("corrompida", 236),
        "alturas": {"raiz": 112, "fruto": 24},
    },
}
for _cfg in FOLHAS.values():
    _cfg.setdefault("alturas", {})
    _cfg.setdefault("limpar", _cfg["pasta"] == "personagens")
    _cfg.setdefault("aparar", _cfg["pasta"] != "personagens")
    _cfg.setdefault("olhando", -1 if _cfg["pasta"] == "inimigos" else 1)  # para onde olha


def fundo_transparente(folha: pygame.Surface) -> pygame.Surface:
    """Cópia da folha com alfa: o (quase) magenta vira transparente e escuro."""
    fundo = pygame.mask.from_threshold(folha, MAGENTA, TOLERANCIA)
    corpo = fundo.copy()
    corpo.invert()
    limpa = pygame.Surface(folha.get_size(), pygame.SRCALPHA)
    limpa.fill((*COR_BORDA, 0))
    desenho = folha.convert_alpha()
    corpo.to_surface(limpa, setsurface=desenho, unsetcolor=None)
    return limpa


def so_o_maior_pedaco(quadro: pygame.Surface) -> pygame.Surface:
    """Tira os pedacinhos soltos (estrelinhas, faíscas): fica o personagem."""
    mascara = pygame.mask.from_surface(quadro, 127)
    pedacos = mascara.connected_components(minimum=1)
    if not pedacos:
        return quadro
    maior = max(pedacos, key=lambda m: m.count())
    grandes = [m for m in pedacos if m.count() >= maior.count() * 0.08]  # mão solta, mecha
    junto = pygame.mask.Mask(quadro.get_size())
    for m in grandes:
        junto.draw(m, (0, 0))
    limpo = pygame.Surface(quadro.get_size(), pygame.SRCALPHA)
    limpo.fill((*COR_BORDA, 0))
    junto.to_surface(limpo, setsurface=quadro, unsetcolor=None)
    return limpo


def aparar(quadro: pygame.Surface) -> pygame.Surface:
    """Corta a folga em volta do desenho."""
    caixas = pygame.mask.from_surface(quadro, 127).get_bounding_rects()
    if not caixas:
        return quadro
    return quadro.subsurface(caixas[0].unionall(caixas[1:])).copy()


def reduzir(quadro: pygame.Surface, escala: float) -> pygame.Surface:
    """Reduz o quadro e volta ao formato do jogo: fundo magenta puro, sem alfa."""
    w = max(1, round(quadro.get_width() * escala))
    h = max(1, round(quadro.get_height() * escala))
    pequeno = pygame.transform.smoothscale(quadro, (w, h))
    mascara = pygame.mask.from_surface(pequeno, 110)
    saida = pygame.Surface((w, h), pygame.SRCALPHA)
    saida.fill(COR_CHAVE)
    opaco = pequeno.copy()
    opaco.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MAX)  # tira o alfa
    # Menos tons (de 8 em 8): o olho não vê a diferença e o PNG fica bem menor.
    pixels = pygame.PixelArray(opaco)
    for x in range(w):
        for y in range(h):
            r, g, b, _ = opaco.unmap_rgb(pixels[x, y])
            pixels[x, y] = (r & 0xF8, g & 0xF8, b & 0xF8, 255)
    del pixels
    mascara.to_surface(saida, setsurface=opaco, unsetcolor=None)
    return saida.convert()


def recortar(limpa: pygame.Surface, r: tuple, cfg: dict) -> pygame.Surface:
    recorte = limpa.subsurface(pygame.Rect(r)).copy()
    if cfg["limpar"]:
        recorte = so_o_maior_pedaco(recorte)
    return aparar(recorte) if cfg["aparar"] else recorte


def montar(nome: str, limpas: dict) -> None:
    cfg = FOLHAS[nome]
    if cfg["fonte"] not in limpas:  # cada folha de entrada é limpa uma vez só
        caminho = ENTRADA / f"{cfg['fonte']}_sprites_v1.png"
        limpas[cfg["fonte"]] = fundo_transparente(pygame.image.load(str(caminho)).convert())
    limpa = limpas[cfg["fonte"]]
    anims = QUADROS[nome]
    ref, altura_ref = cfg["referencia"]
    escala = altura_ref / recortar(limpa, anims[ref][0], cfg).get_height()

    quadros: list[tuple[str, pygame.Surface]] = []
    for anim, rects in anims.items():
        for r in rects:
            recorte = recortar(limpa, r, cfg)
            esc = escala
            if anim in cfg["alturas"]:
                esc = cfg["alturas"][anim] / recorte.get_height()
            quadros.append((anim, reduzir(recorte, esc)))

    # Folha de saída: os quadros lado a lado, com 2 px de folga entre eles.
    largura = sum(q.get_width() + 2 for _, q in quadros)
    altura = max(q.get_height() for _, q in quadros)
    saida = pygame.Surface((largura, altura))
    saida.fill(COR_CHAVE)
    indice: dict[str, list] = {}
    x = 0
    for anim, q in quadros:
        saida.blit(q, (x, 0))
        indice.setdefault(anim, []).append([x, 0, q.get_width(), q.get_height()])
        x += q.get_width() + 2

    pasta = IMAGENS / cfg["pasta"]
    pasta.mkdir(parents=True, exist_ok=True)
    pygame.image.save(saida, str(pasta / f"{nome}.png"))
    fonte = cfg["fonte"]
    linhas = [
        f"# Gerado por scripts/recortar_sprites.py (de docs/conceitos/{fonte}_sprites_v1.png).",
        "# Não edite à mão: rode o script de novo. Quadro = [x, y, largura, altura] na folha.",
        f'imagem = "assets/imagens/{cfg["pasta"]}/{nome}.png"',
        f"olhando = {cfg['olhando']}  # 1 = a folha olha para a direita, -1 = para a esquerda",
        "",
        "[quadros]",
    ]
    linhas += [f"{anim} = {rects}" for anim, rects in indice.items()]
    texto = "\n".join(linhas) + "\n"
    (pasta / f"{nome}.toml").write_text(texto, encoding="utf-8", newline="\n")
    tomllib.loads((pasta / f"{nome}.toml").read_text(encoding="utf-8"))  # confere
    print(f"{nome}: {len(quadros)} quadros, folha {largura}x{altura}")


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1, 1))
    limpas: dict = {}
    for nome in FOLHAS:
        montar(nome, limpas)
    return 0


if __name__ == "__main__":
    sys.exit(main())
