"""Sala de teste do Vulcão (Partes 27 e 29): lava, gêiseres, plataformas e inimigos.

Não faz parte do jogo: serve para sentir as mecânicas antes do mapa 03_vulcao existir.
    .venv/Scripts/python.exe scripts/sala_de_teste.py          (Angel)
    .venv/Scripts/python.exe scripts/sala_de_teste.py dark     (Dark)
    .venv/Scripts/python.exe scripts/sala_de_teste.py fenix    (a luta com a Fênix, Parte 30)
Se perder todas as vidas, o jogo volta para a Floresta (é o jogo normal).
O fundo é o do Vulcão (Parte 28); a música ainda é nenhuma (vem depois).
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jogo.cenas.cena_fase import CenaFase  # noqa: E402
from jogo.fases.fase import Fase  # noqa: E402
from jogo.nucleo.jogo import Jogo  # noqa: E402
from jogo.personagens.angel import Angel  # noqa: E402
from jogo.personagens.dark import Dark  # noqa: E402

SALA = {
    "tamanho": (4300, 720),
    "inicio": (100, 640),
    "chegada": (4100, 540, 100, 100),
    "plataformas": [
        (0, 640, 700, 80),
        (1300, 640, 900, 80),
        (2300, 640, 1000, 80),
        (3700, 640, 600, 80),
    ],
    # Trecho 1 (x 700-1300): poça de lava com 3 plataformas que afundam.
    "lavas": [(700, 440, 600, 280), (3300, 600, 400, 120, 0.0, False, True)],
    "afundam": [
        (790, 580, 108, 36),
        (1000, 540, 108, 36),
        (1180, 580, 108, 36),
        (3390, 560, 108, 36),
        (3520, 560, 108, 36),
    ],
    # Trecho 4 (x 2300-3300): um golem de magma (esquenta e soca; se divide) e um morcego de brasa.
    # Trecho 5 (x 3300-3700): poça de lava com a salamandra, atravessada em plataformas que afundam.
    "inimigos": [
        ["golem_magma", 2400, 540, 400, 100],
        ["morcego_brasa", 2850, 300, 440, 340],
        ["salamandra", 3300, 440, 400, 160],
    ],
    # Trecho 2 (x 1300-2200): dois gêiseres fora de fase, para passar entre um e outro.
    "geiseres": [(1600, 480, 44, 160), (1900, 480, 44, 160, 1.4)],
    # Trecho 3 (x 2200-2300): uma poça de lava rápida (a "fuga"), mais larga que o pulo.
    "checkpoints": [(1330, 560, 24, 80)],
}
SALA["lavas"].append((2200, 560, 100, 160, 0.0, True))

# A luta com a Fênix corrompida: um corredor de entrada e a arena (a boca da cratera).
# O chão da arena NÃO é desenhado aqui: é da Fênix (some na etapa 2, quando a lava sobe).
ARENA_FENIX = {
    "tamanho": (1800, 720),
    "inicio": (100, 680),
    "chegada": (1400, 600, 80, 80),
    "plataformas": [
        (0, 680, 300, 40),
        (450, 530, 150, 22),
        (800, 470, 150, 22),
        (1150, 530, 150, 22),
        (640, 400, 130, 22),
        (980, 400, 130, 22),
    ],
    "chefe": ["fenix_corrompida", [800, 300, 110, 70], [300, 250, 1200, 470]],
}


def main() -> None:
    classe = Dark if "dark" in [a.lower() for a in sys.argv[1:]] else Angel
    jogo = Jogo()
    sala = ARENA_FENIX if "fenix" in [a.lower() for a in sys.argv[1:]] else SALA
    jogo.cena = CenaFase(jogo, classe, "03_vulcao", fase=Fase.de_dados(sala))
    asyncio.run(jogo.rodar())


main()
