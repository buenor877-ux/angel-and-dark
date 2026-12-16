"""Sala de teste do Vulcão (Parte 27): lava, gêiseres e plataformas que afundam.

Não faz parte do jogo: serve para sentir as mecânicas antes do mapa 03_vulcao existir.
    .venv/Scripts/python.exe scripts/sala_de_teste.py          (Angel)
    .venv/Scripts/python.exe scripts/sala_de_teste.py dark     (Dark)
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
    "plataformas": [(0, 640, 700, 80), (1300, 640, 900, 80), (2300, 640, 2000, 80)],
    # Trecho 1 (x 700-1300): poça de lava com 3 plataformas que afundam.
    "lavas": [(700, 440, 600, 280)],
    "afundam": [(790, 580, 108, 36), (1000, 540, 108, 36), (1180, 580, 108, 36)],
    # Trecho 2 (x 1300-2200): dois gêiseres fora de fase, para passar entre um e outro.
    "geiseres": [(1600, 480, 44, 160), (1900, 480, 44, 160, 1.4)],
    # Trecho 3 (x 2200-2300): uma poça de lava rápida (a "fuga"), mais larga que o pulo.
    "checkpoints": [(1330, 560, 24, 80)],
}
SALA["lavas"].append((2200, 560, 100, 160, 0.0, True))


def main() -> None:
    classe = Dark if "dark" in [a.lower() for a in sys.argv[1:]] else Angel
    jogo = Jogo()
    jogo.cena = CenaFase(jogo, classe, "03_vulcao", fase=Fase.de_dados(SALA))
    asyncio.run(jogo.rodar())


main()
