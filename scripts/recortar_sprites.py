"""Recorta as folhas de sprites geradas no ChatGPT e monta as do jogo (Parte 14).

Uso:  uv run python scripts/recortar_sprites.py

Entrada: docs/conceitos/<nome>_sprites_v1.png (a folha grande, fundo magenta).
Saída:   assets/imagens/personagens/<nome>.png  (os quadros já no tamanho do jogo)
         assets/imagens/personagens/<nome>.toml (onde está cada quadro na folha)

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
SAIDA = RAIZ / "assets" / "imagens" / "personagens"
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
}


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
    mascara.to_surface(saida, setsurface=opaco, unsetcolor=None)
    return saida.convert()


def montar(nome: str) -> None:
    folha = pygame.image.load(str(ENTRADA / f"{nome}_sprites_v1.png")).convert()
    limpa = fundo_transparente(folha)
    anims = QUADROS[nome]
    escala = ALTURA_PARADO / anims["parado"][0][3]

    quadros: list[tuple[str, pygame.Surface]] = []
    for anim, rects in anims.items():
        for r in rects:
            recorte = so_o_maior_pedaco(limpa.subsurface(pygame.Rect(r)).copy())
            quadros.append((anim, reduzir(recorte, escala)))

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

    SAIDA.mkdir(parents=True, exist_ok=True)
    pygame.image.save(saida, str(SAIDA / f"{nome}.png"))
    linhas = [
        f"# Gerado por scripts/recortar_sprites.py (de docs/conceitos/{nome}_sprites_v1.png).",
        "# Não edite à mão: rode o script de novo. Quadro = [x, y, largura, altura] na folha.",
        f'imagem = "assets/imagens/personagens/{nome}.png"',
        "",
        "[quadros]",
    ]
    linhas += [f"{anim} = {rects}" for anim, rects in indice.items()]
    texto = "\n".join(linhas) + "\n"
    (SAIDA / f"{nome}.toml").write_text(texto, encoding="utf-8", newline="\n")
    tomllib.loads((SAIDA / f"{nome}.toml").read_text(encoding="utf-8"))  # confere
    print(f"{nome}: {len(quadros)} quadros, folha {largura}x{altura}")


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1, 1))
    for nome in QUADROS:
        montar(nome)
    return 0


if __name__ == "__main__":
    sys.exit(main())
