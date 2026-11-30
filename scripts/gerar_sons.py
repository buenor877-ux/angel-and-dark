"""Gera todos os sons do jogo: os efeitos e as músicas (Parte 16).

Uso:  uv run python scripts/gerar_sons.py
Precisa do ffmpeg instalado (só para gerar: o jogo usa os .ogg prontos).

Saída:
- assets/sons/<grupo>/<nome>.ogg   (pulo, orbe, dano, poderes...)
- assets/musicas/01_floresta/*.ogg (a trilha da fase e a da luta com a Árvore Anciã)

Por que gerar por código:
- **Efeitos:** é o mesmo jeito do sfxr/jsfxr (a escolha do docs/06). Cada som é uma
  onda simples (quadrada, serra, triângulo, ruído) com o tom subindo ou descendo e
  um envelope de volume. Aqui os números ficam escritos e dá para ajustar e gerar de novo.
- **Músicas:** compostas aqui, nota por nota (a "partitura" está em FLORESTA e
  ARVORE). São originais e do projeto: sem licença para conferir.

O áudio sai em 22050 Hz, mono: é o bastante para som retrô e fica leve para a web.
O navegador (pygbag) pede OGG, por isso o ffmpeg converte no fim.
"""

import math
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SONS = RAIZ / "assets" / "sons"
MUSICAS = RAIZ / "assets" / "musicas"
TAXA = 22050


# ---------------------------------------------------------------------------------
# O sintetizador
# ---------------------------------------------------------------------------------


def _onda(tipo: str, fase: float, duty: float) -> float:
    f = fase % 1.0
    if tipo == "quadrada":
        return 1.0 if f < duty else -1.0
    if tipo == "serra":
        return 2 * f - 1
    if tipo == "triangulo":
        return 4 * abs(f - 0.5) - 1
    if tipo == "flauta":  # seno com um pouco de harmônicos: som de flauta, redondo
        x = 2 * math.pi * f
        return 0.8 * math.sin(x) + 0.15 * math.sin(2 * x) + 0.05 * math.sin(3 * x)
    return math.sin(2 * math.pi * f)  # "seno"


def efeito(
    f0: float,
    f1: float | None = None,
    dur: float = 0.2,
    onda: str = "quadrada",
    duty: float = 0.5,
    ataque: float = 0.005,
    queda: float | None = None,
    vibrato: tuple[float, float] = (0.0, 0.0),
    arpejo: tuple[float, float] | None = None,
    volume: float = 0.6,
    suave: float = 0.0,
    semente: int = 1,
) -> list[float]:
    """Um som no estilo do sfxr.

    f0 → f1: o tom desliza (exponencial) durante o som. `onda` = quadrada, serra,
    triangulo, seno, flauta, cordas ou ruido ("cordas" = duas serras um pouco
    desafinadas entre si: o "coro" dos teclados de Super Nintendo).
    `queda`: quanto do fim o volume leva para sumir (padrão: o som todo).
    `vibrato` = (profundidade 0-1, vezes por segundo).
    `arpejo` = (quando, multiplicador): o tom pula de repente (a "moedinha").
    `suave` de 0 a 1: filtro que tira o chiado (deixa o som mais abafado).
    """
    f1 = f0 if f1 is None else f1
    n = max(1, round(dur * TAXA))
    queda = dur if queda is None else queda
    sorteio = random.Random(semente)
    fase, fase2, valor_ruido, filtrado = 0.0, 0.0, 0.0, 0.0
    saida = []
    for i in range(n):
        t = i / TAXA
        freq = f0 * (f1 / f0) ** (i / n)
        if arpejo is not None and t >= arpejo[0]:
            freq *= arpejo[1]
        if vibrato[0]:
            freq *= 1 + vibrato[0] * math.sin(2 * math.pi * vibrato[1] * t)
        antes = fase
        fase += freq / TAXA
        if onda == "ruido":
            if int(fase) != int(antes) or i == 0:  # troca o valor a cada ciclo
                valor_ruido = sorteio.uniform(-1, 1)
            amostra = valor_ruido
        elif onda == "cordas":
            fase2 += freq * 1.007 / TAXA
            amostra = (_onda("serra", fase, duty) + _onda("serra", fase2, duty)) / 2
        else:
            amostra = _onda(onda, fase, duty)
        if suave:
            filtrado += (amostra - filtrado) * (1 - suave)
            amostra = filtrado
        env = min(1.0, t / ataque) if ataque > 0 else 1.0
        resta = dur - t
        if resta < queda:
            env *= max(0.0, resta / queda)
        saida.append(amostra * env * volume)
    return saida


def mixar(*faixas: list[float], inicio: list[float] | None = None) -> list[float]:
    """Soma várias faixas (cada uma pode começar depois: `inicio` em segundos)."""
    inicio = inicio or [0.0] * len(faixas)
    deslocs = [round(s * TAXA) for s in inicio]
    n = max(len(f) + d for f, d in zip(faixas, deslocs, strict=True))
    saida = [0.0] * n
    for faixa, d in zip(faixas, deslocs, strict=True):
        for i, v in enumerate(faixa):
            saida[i + d] += v
    return saida


def seguidos(*faixas: list[float]) -> list[float]:
    saida = []
    for f in faixas:
        saida.extend(f)
    return saida


# ---------------------------------------------------------------------------------
# Os efeitos
# ---------------------------------------------------------------------------------


def _efeitos() -> dict[str, list[float]]:
    e = {}
    # ----- personagens -----
    e["personagens/pulo"] = efeito(260, 560, 0.16, "quadrada", 0.25, queda=0.1, volume=0.35)
    e["personagens/dano"] = mixar(
        efeito(420, 120, 0.25, "serra", volume=0.45),
        efeito(800, 200, 0.18, "ruido", volume=0.25, suave=0.3),
    )
    e["personagens/perdeu_vida"] = seguidos(
        efeito(520, 480, 0.12, "quadrada", 0.5, volume=0.4),
        efeito(440, 400, 0.12, "quadrada", 0.5, volume=0.4),
        efeito(360, 120, 0.45, "quadrada", 0.5, vibrato=(0.04, 10), volume=0.4),
    )
    e["personagens/cipo_pegar"] = efeito(180, 120, 0.08, "ruido", volume=0.3, suave=0.6)
    e["personagens/cipo_soltar"] = efeito(220, 440, 0.12, "triangulo", volume=0.45)
    # Angel: luz e dourado (sons agudos e brilhantes).
    e["personagens/luz"] = mixar(
        efeito(1200, 1800, 0.14, "quadrada", 0.125, queda=0.12, volume=0.25),
        efeito(2400, 3000, 0.1, "seno", volume=0.2),
    )
    e["personagens/soco"] = efeito(300, 90, 0.1, "ruido", volume=0.4, suave=0.5)
    e["personagens/estrondo"] = mixar(
        efeito(120, 40, 0.4, "seno", volume=0.8),
        efeito(400, 60, 0.35, "ruido", volume=0.5, suave=0.55),
    )
    e["personagens/teletransporte"] = seguidos(
        efeito(600, 1600, 0.09, "seno", vibrato=(0.1, 40), volume=0.35),
        efeito(1600, 900, 0.12, "triangulo", volume=0.3),
    )
    e["personagens/inteligencia"] = seguidos(
        *(efeito(f, dur=0.07, onda="triangulo", volume=0.35) for f in (880, 1108, 1318, 1760))
    )
    # Dark: escuridão e impacto (sons graves e elétricos).
    e["personagens/raio"] = mixar(
        efeito(160, 90, 0.28, "serra", vibrato=(0.3, 55), volume=0.4),
        efeito(3000, 1200, 0.28, "ruido", volume=0.25, suave=0.2),
    )
    e["personagens/esfera"] = efeito(200, 380, 0.25, "seno", vibrato=(0.15, 18), volume=0.5)
    e["personagens/buraco_negro"] = mixar(
        efeito(70, 45, 0.9, "serra", vibrato=(0.08, 6), volume=0.35, suave=0.6),
        efeito(500, 80, 0.9, "ruido", volume=0.2, suave=0.85),
    )
    e["personagens/velocidade"] = efeito(150, 600, 0.22, "ruido", volume=0.3, suave=0.5)
    e["personagens/sombra"] = efeito(300, 90, 0.25, "triangulo", vibrato=(0.1, 12), volume=0.45)

    # ----- inimigos -----
    e["inimigos/pisao"] = seguidos(
        efeito(500, 180, 0.07, "quadrada", 0.5, volume=0.4),
        efeito(220, 90, 0.08, "quadrada", 0.5, volume=0.35),
    )
    e["inimigos/arremessado"] = efeito(500, 1400, 0.3, "quadrada", 0.25, volume=0.25)
    e["inimigos/sugado"] = efeito(900, 120, 0.35, "seno", vibrato=(0.2, 30), volume=0.4)
    e["inimigos/tostado"] = mixar(
        efeito(4000, 3000, 0.5, "ruido", volume=0.25, suave=0.1, queda=0.4),
        efeito(110, 70, 0.2, "serra", vibrato=(0.4, 60), volume=0.3),
    )
    e["inimigos/bufar"] = efeito(400, 200, 0.3, "ruido", volume=0.35, suave=0.75, vibrato=(0.3, 14))
    e["inimigos/investida"] = efeito(90, 140, 0.25, "serra", volume=0.3, suave=0.5)
    e["inimigos/cuspe"] = efeito(700, 250, 0.1, "quadrada", 0.25, volume=0.3)
    # Fase 2, Medieval (Parte 22).
    e["inimigos/espada"] = efeito(500, 900, 0.18, "serra", volume=0.25, suave=0.4)
    e["inimigos/escudo"] = mixar(
        efeito(1800, 1500, 0.2, "quadrada", 0.5, volume=0.25, vibrato=(0.02, 40)),
        efeito(2600, 2400, 0.25, "triangulo", volume=0.25),
    )
    e["inimigos/arco"] = efeito(150, 260, 0.35, "serra", volume=0.2, suave=0.7)
    e["inimigos/flecha"] = efeito(1400, 600, 0.12, "ruido", volume=0.3, suave=0.3)
    e["inimigos/gargula"] = efeito(90, 140, 0.4, "serra", vibrato=(0.1, 9), volume=0.35, suave=0.5)
    e["inimigos/mergulho"] = efeito(900, 300, 0.4, "ruido", volume=0.3, suave=0.6)
    # A Árvore Anciã.
    e["inimigos/raiz_aviso"] = efeito(60, 50, 0.7, "ruido", volume=0.5, suave=0.92, ataque=0.15)
    e["inimigos/raiz_sai"] = mixar(
        efeito(160, 60, 0.3, "ruido", volume=0.5, suave=0.6),
        efeito(90, 40, 0.3, "seno", volume=0.5),
    )
    e["inimigos/frutos"] = seguidos(
        efeito(200, 260, 0.06, "ruido", volume=0.3, suave=0.5),
        efeito(500, 700, 0.1, "triangulo", volume=0.35),
    )
    e["inimigos/chefe_golpe"] = efeito(180, 80, 0.15, "quadrada", 0.5, volume=0.4)
    e["inimigos/acordou"] = efeito(55, 45, 1.0, "serra", vibrato=(0.05, 4), volume=0.4, suave=0.7)
    e["inimigos/purificacao"] = mixar(
        *(
            efeito(f, dur=0.9, onda="triangulo", ataque=0.02, volume=0.25)
            for f in (523, 659, 784, 1046)
        ),
        inicio=[0.0, 0.15, 0.3, 0.45],
    )

    # ----- cenário -----
    e["cenario/orbe"] = efeito(
        990, dur=0.12, onda="quadrada", duty=0.5, arpejo=(0.04, 1.5), volume=0.25
    )
    e["cenario/vida_extra"] = seguidos(
        *(efeito(f, dur=0.08, onda="quadrada", duty=0.25, volume=0.3) for f in (523, 659, 784)),
        efeito(1046, dur=0.25, onda="quadrada", duty=0.25, vibrato=(0.02, 8), volume=0.3),
    )
    e["cenario/secreto"] = seguidos(
        *(efeito(f, dur=0.1, onda="triangulo", volume=0.4) for f in (784, 988, 1175, 1568)),
    )
    e["cenario/checkpoint"] = seguidos(
        efeito(660, dur=0.1, onda="quadrada", duty=0.25, volume=0.3),
        efeito(990, dur=0.22, onda="quadrada", duty=0.25, volume=0.3),
    )
    e["cenario/galho_rachando"] = efeito(900, 300, 0.2, "ruido", volume=0.3, suave=0.3)

    # ----- interface -----
    e["interface/mover"] = efeito(600, dur=0.05, onda="quadrada", duty=0.25, volume=0.25)
    e["interface/confirmar"] = seguidos(
        efeito(660, dur=0.06, onda="quadrada", duty=0.25, volume=0.3),
        efeito(1320, dur=0.12, onda="quadrada", duty=0.25, volume=0.3),
    )
    e["interface/fase_concluida"] = _jingle("C5 E5 G5 C6 - - G5 C6 E6 - - - - - - -", 0.09, 0.3)
    e["interface/fim_de_jogo"] = _jingle("G4 - F#4 - F4 - E4 - - - - -", 0.13, 0.3)
    return e


def _jingle(notas: str, passo: float, volume: float) -> list[float]:
    return pauta(notas, passo, "quadrada", 0.25, volume)


# ---------------------------------------------------------------------------------
# As músicas
# ---------------------------------------------------------------------------------

NOMES = {
    "C": 0,
    "C#": 1,
    "D": 2,
    "D#": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "G": 7,
    "G#": 8,
    "A": 9,
    "A#": 10,
    "B": 11,
}


def frequencia(nota: str) -> float:
    """ "A4" = 440 Hz. Uma oitava acima dobra a frequência."""
    nome, oitava = nota[:-1], int(nota[-1])
    semitons = NOMES[nome] + 12 * (oitava + 1) - 69
    return 440.0 * 2 ** (semitons / 12)


def pauta(
    texto: str,
    passo: float,
    onda: str,
    duty: float,
    volume: float,
    soltar: float = 0.6,
    **som,
) -> list[float]:
    """Toca uma linha de notas. Cada palavra dura um `passo`:
    "C5" = nota, "-" = continua a nota de antes, "." = silêncio, "|" = só separa compassos.
    `som` vai direto para `efeito` (ataque, vibrato, suave): é o "jeito" do instrumento."""
    fichas = [f for f in texto.split() if f != "|"]
    saida = []
    i = 0
    while i < len(fichas):
        ficha = fichas[i]
        n = 1
        while i + n < len(fichas) and fichas[i + n] == "-":
            n += 1
        dur = n * passo
        if ficha in (".", "-"):
            saida.extend([0.0] * round(dur * TAXA))
        else:
            nota = efeito(
                frequencia(ficha),
                dur=dur,
                onda=onda,
                duty=duty,
                queda=min(dur, passo * soltar + (n - 1) * passo * 0.5),
                volume=volume,
                **{"ataque": 0.004, **som},
            )
            saida.extend(nota)
        i += n
    return saida


def bateria(texto: str, passo: float, volume: float) -> list[float]:
    """ "k" = bumbo, "s" = caixa, "h" = chimbal, "." = nada."""
    sons = {
        "k": efeito(150, 45, 0.12, "seno", volume=1.0),
        "s": mixar(
            efeito(3000, 1500, 0.11, "ruido", volume=0.5, suave=0.2),
            efeito(220, 120, 0.06, "triangulo", volume=0.5),
        ),
        "h": efeito(9000, dur=0.025, onda="ruido", volume=0.25),
    }
    n = round(passo * TAXA)
    fichas = [f for f in texto.split() if f != "|"]
    saida = [0.0] * (n * len(fichas) + TAXA // 4)
    for i, f in enumerate(fichas):
        if f in sons:
            for j, v in enumerate(sons[f]):
                saida[i * n + j] += v * volume
    return saida[: n * len(fichas)]


def acordes(
    cifras: list[str],
    oitava: int,
    passo: float,
    volume: float,
    onda: str = "quadrada",
    soltar: float = 0.9,
) -> list[float]:
    """Arpejo suave dos acordes (o "recheio"): as notas do acorde uma de cada vez, em oitavos."""
    tipos = {"": (0, 4, 7), "m": (0, 3, 7)}
    texto = []
    for cifra in cifras:
        raiz = cifra.rstrip("m") if cifra.endswith("m") else cifra
        tipo = "m" if cifra.endswith("m") else ""
        base = NOMES[raiz] + 12 * (oitava + 1)
        notas = [base + s for s in tipos[tipo]]
        for k in (0, 1, 2, 1, 0, 1, 2, 1):
            semitom = notas[k]
            nome = [n for n, v in NOMES.items() if v == semitom % 12][0]
            texto.append(f"{nome}{semitom // 12 - 1}")
    return pauta(" ".join(texto), passo, onda, 0.125, volume, soltar=soltar)


def baixo(cifras: list[str], oitava: int, passo: float, volume: float, padrao: str) -> list[float]:
    """Linha de baixo: `padrao` com R (raiz), O (raiz uma oitava acima), Q (quinta) e "."."""
    texto = []
    for cifra in cifras:
        raiz = cifra.rstrip("m")
        r = NOMES[raiz] + 12 * (oitava + 1)
        for p in padrao.split():
            if p in (".", "-"):  # silêncio, ou a nota de antes continuando
                texto.append(p)
                continue
            semitom = {"R": r, "O": r + 12, "Q": r + 7}[p]
            nome = [n for n, v in NOMES.items() if v == semitom % 12][0]
            texto.append(f"{nome}{semitom // 12 - 1}")
    return pauta(" ".join(texto), passo, "triangulo", 0.5, volume, soltar=0.8)


def cordas(cifras: list[str], oitava: int, passo: float, volume: float) -> list[float]:
    """As 3 notas de cada acorde seguradas o compasso todo, entrando devagar (as "cordas")."""
    tipos = {"": (0, 4, 7), "m": (0, 3, 7)}
    vozes = []
    for voz in range(3):
        texto = []
        for cifra in cifras:
            tipo = "m" if cifra.endswith("m") else ""
            semitom = NOMES[cifra.rstrip("m")] + 12 * (oitava + 1) + tipos[tipo][voz]
            nome = [n for n, v in NOMES.items() if v == semitom % 12][0]
            texto.append(f"{nome}{semitom // 12 - 1} - - - - - - -")
        vozes.append(
            pauta(" ".join(texto), passo, "cordas", 0.5, volume, soltar=3, ataque=0.35, suave=0.85)
        )
    return mixar(*vozes)


def reverb(faixa: list[float], ecos: list[tuple[float, float]]) -> list[float]:
    """O som "de sala": cópias mais baixas um pouco depois (atraso em segundos, volume)."""
    n = len(faixa)
    saida = list(faixa)
    for atraso, forca in ecos:
        d = round(atraso * TAXA)
        for i in range(d, n):
            saida[i] += faixa[i - d] * forca
    return saida


def normalizar(faixa: list[float], pico: float = 0.9) -> list[float]:
    maior = max(abs(v) for v in faixa) or 1.0
    return [v * pico / maior for v in faixa]


# Floresta (Parte 17, mais calma e no estilo Super Nintendo): Dó maior, 80 batidas por
# minuto, 16 compassos (~48 s). Cada palavra é uma colcheia (meio tempo); 8 por compasso.
# Camadas: flauta com vibrato e eco (a melodia), cordas segurando o acorde, harpa
# arpejando, baixo suave e só um chiadinho de ritmo. Por cima de tudo, um reverb.
FLORESTA = {
    "bpm": 80,
    "cifras": "C Am F G  C Am F G  Am F C G  Am F G C".split(),
    "melodia": """
        E5 - - - G5 - E5 - | C5 - - - - - . . | A4 - C5 - F5 - E5 - | D5 - - - - - . . |
        E5 - - - G5 - C6 - | B5 - A5 - - - . . | A5 - G5 - F5 - E5 - | D5 - - - - - - - |
        C5 - E5 - A5 - - - | G5 - F5 - - - . . | E5 - G5 - C6 - - - | B5 - A5 - G5 - - - |
        A5 - G5 - E5 - - - | F5 - E5 - C5 - - - | D5 - - - G5 - - - | C5 - - - - - - - |
    """,
    "bateria": ". . h . . . h . " * 16,
    "padrao_baixo": "R - - - Q - - -",
    "melodia_onda": "flauta",
    "melodia_volume": 0.34,
    "melodia_soltar": 1.6,
    "melodia_som": {"ataque": 0.05, "vibrato": (0.006, 5.0)},
    "eco": (3, 0.3),  # o eco repete a melodia 3 colcheias depois, com 30% do volume
    "acordes_onda": "seno",  # a harpa
    "acordes_volume": 0.09,
    "acordes_soltar": 1.2,
    "cordas_volume": 0.07,
    "baixo_volume": 0.28,
    "bateria_volume": 0.1,
    "reverb": [(0.09, 0.3), (0.17, 0.22), (0.26, 0.15), (0.38, 0.1), (0.52, 0.06)],
}

# A luta com a Árvore Anciã: tensa, em Lá menor, 150 batidas por minuto. 8 compassos
# tocados 2 vezes (~26 s), em loop. A 2ª volta tem a melodia uma oitava abaixo e mais bateria.
ARVORE = {
    "bpm": 150,
    "cifras": "Am Am F G Am Am E E".split() * 2,
    "melodia": """
        A5 . A5 C6 . A5 E5 . | G5 . A5 . C6 . D6 . | C6 . A5 . F5 . A5 . | B5 - G5 . D6 - B5 . |
        A5 . A5 C6 . A5 E5 . | G5 . A5 . C6 . E6 . | D6 - C6 B5 - . G#5 . | B5 - - - E5 . G#5 . |
        A4 . A4 C5 . A4 E4 . | G4 . A4 . C5 . D5 . | C5 . A4 . F4 . A4 . | B4 - G4 . D5 - B4 . |
        A4 . A4 C5 . A4 E5 . | G5 . A5 . C6 . E6 . | D6 - C6 B5 - . G#5 . | B5 - - - E5 . G#5 . |
    """,
    "bateria": ("k h s h k k s h " * 8) + ("k h s k k h s h " * 7) + "k s s s s s s s",
    "padrao_baixo": "R R O R R R O R",
}


# Fase 2, Medieval (Parte 24): uma marcha leve de aventura, em Sol maior, 96 batidas por
# minuto, 16 compassos (~40 s). Os mesmos instrumentos "de Super Nintendo" da Floresta,
# com um baixo marcado e a caixa de marcha.
MEDIEVAL = {
    "bpm": 96,
    "cifras": "G C D G  Em C D G  C D Bm Em  C D G G".split(),
    "melodia": """
        G5 - B5 - D6 - B5 - | C6 - B5 A5 G5 - E5 - | F#5 - A5 - D6 - - - | B5 - A5 G5 - - . . |
        E5 - G5 - B5 - G5 - | A5 - G5 E5 C5 - . . | D5 - F#5 A5 D6 - C6 B5 | G5 - - - - - . . |
        E6 - D6 C6 - - G5 - | F#5 - G5 A5 - - D5 - | B5 - A5 B5 D6 - B5 - | G5 - F#5 E5 - - . . |
        C6 - B5 C6 E6 - C6 - | D6 - C6 B5 A5 - F#5 - | G5 - B5 D6 G6 - D6 - | G6 - - - - - . . |
    """,
    "bateria": "k . s . k k s . " * 15 + "k . s s s s s s",
    "padrao_baixo": "R . Q . R . Q .",
    "melodia_onda": "flauta",
    "melodia_volume": 0.32,
    "melodia_soltar": 1.2,
    "melodia_som": {"ataque": 0.03, "vibrato": (0.006, 5.0)},
    "eco": (3, 0.25),
    "acordes_onda": "seno",
    "acordes_volume": 0.08,
    "acordes_soltar": 1.0,
    "cordas_volume": 0.06,
    "baixo_volume": 0.3,
    "bateria_volume": 0.2,
    "reverb": [(0.09, 0.25), (0.17, 0.18), (0.26, 0.12), (0.38, 0.08)],
}

# A luta com o General do Vento: Ré menor, 144 batidas por minuto, 8 compassos tocados
# 2 vezes (~27 s). Tensa como a da Árvore, mas com as cordas e um pouco de reverb.
GENERAL = {
    "bpm": 144,
    "cifras": "Dm Dm A# C Dm Dm A A".split() * 2,
    "melodia": """
        D5 . D5 F5 . D5 A5 . | C6 . A5 . F5 . E5 . | D5 . F5 . A#5 . A5 . | G5 - E5 . C6 - G5 . |
        D5 . D5 F5 . D5 A5 . | C6 . D6 . F6 . E6 . | C#6 - A5 E5 - . C#5 . | E5 - - - A4 . C#5 . |
    """
    * 2,
    "bateria": ("k h s h k k s h " * 8) + ("k k s h k k s h " * 7) + "k s s s s s s s",
    "padrao_baixo": "R R O R R R O R",
    "cordas_volume": 0.05,
    "reverb": [(0.07, 0.2), (0.13, 0.12)],
}


def musica(partitura: dict) -> list[float]:
    """Toca a partitura. Os instrumentos têm um padrão (o da luta) e cada música pode
    trocar: `melodia_onda`, `melodia_volume`, `eco`, `acordes_onda`... (ver FLORESTA)."""
    cfg = {
        "melodia_onda": "quadrada",
        "melodia_volume": 0.22,
        "melodia_soltar": 0.6,
        "eco": None,
        "acordes_onda": "quadrada",
        "acordes_volume": 0.07,
        "acordes_soltar": 0.9,
        "baixo_volume": 0.35,
        "bateria_volume": 0.35,
        "melodia_som": {},
        "cordas_volume": 0.0,
        "reverb": None,
        **partitura,
    }
    passo = 60 / cfg["bpm"] / 2  # colcheia
    cifras = cfg["cifras"]
    melodia = pauta(
        cfg["melodia"],
        passo,
        cfg["melodia_onda"],
        0.25,
        cfg["melodia_volume"],
        soltar=cfg["melodia_soltar"],
        **cfg["melodia_som"],
    )
    linhas = [melodia]
    inicios = [0.0]
    if cfg["eco"] is not None:
        atraso, forca = cfg["eco"]
        linhas.append([v * forca for v in melodia])
        inicios.append(atraso * passo)
    linhas += [
        baixo(cifras, 2, passo, cfg["baixo_volume"], cfg["padrao_baixo"]),
        acordes(
            cifras, 4, passo, cfg["acordes_volume"], cfg["acordes_onda"], cfg["acordes_soltar"]
        ),
        bateria(cfg["bateria"], passo, cfg["bateria_volume"]),
    ]
    inicios += [0.0, 0.0, 0.0]
    if cfg["cordas_volume"]:
        linhas.append(cordas(cifras, 3, passo, cfg["cordas_volume"]))
        inicios.append(0.0)
    tamanho = round(len(cifras) * 8 * passo * TAXA)  # o loop fecha certinho no compasso
    faixa = mixar(*linhas, inicio=inicios)
    if cfg["reverb"]:
        faixa = reverb(faixa + [0.0] * TAXA, cfg["reverb"])  # +1 s para a cauda do reverb
    # O que passa do fim (o eco, a última nota soando) volta para o começo: assim o
    # loop emenda sem corte.
    sobra = faixa[tamanho:]
    faixa = faixa[:tamanho] + [0.0] * max(0, tamanho - len(faixa))
    for i, v in enumerate(sobra):
        faixa[i % tamanho] += v
    return normalizar(faixa, 0.85)


# ---------------------------------------------------------------------------------
# Salvar
# ---------------------------------------------------------------------------------


def salvar_ogg(faixa: list[float], destino: Path, qualidade: int, ffmpeg: str) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as pasta:
        wav = Path(pasta) / "som.wav"
        with wave.open(str(wav), "wb") as arquivo:
            arquivo.setnchannels(1)
            arquivo.setsampwidth(2)
            arquivo.setframerate(TAXA)
            arquivo.writeframes(
                b"".join(struct.pack("<h", round(max(-1.0, min(1.0, v)) * 32767)) for v in faixa)
            )
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(wav),
                "-c:a",
                "libvorbis",
                "-q:a",
                str(qualidade),
                str(destino),
            ],
            check=True,
        )


def main() -> int:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        print("Precisa do ffmpeg para gerar os .ogg (winget install Gyan.FFmpeg).")
        return 1
    efeitos = _efeitos()
    for nome, faixa in efeitos.items():
        if max(abs(v) for v in faixa) > 0.9:  # só abaixa quem passou do limite
            faixa = normalizar(faixa, 0.9)
        salvar_ogg(faixa, SONS / f"{nome}.ogg", 3, ffmpeg)
    print(f"{len(efeitos)} efeitos em {SONS.relative_to(RAIZ)}")
    musicas = (
        ("01_floresta", "floresta", FLORESTA),
        ("01_floresta", "arvore_ancia", ARVORE),
        ("02_medieval", "medieval", MEDIEVAL),
        ("02_medieval", "general_do_vento", GENERAL),
    )
    for pasta, nome, partitura in musicas:
        destino = MUSICAS / pasta / f"{nome}.ogg"
        faixa = musica(partitura)
        salvar_ogg(faixa, destino, 2, ffmpeg)
        kb = destino.stat().st_size // 1024
        print(f"{destino.relative_to(RAIZ)}: {len(faixa) / TAXA:.1f} s, {kb} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
