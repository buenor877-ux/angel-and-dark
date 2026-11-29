"""Testes das fases: o mapa do Tiled, a junção de blocos e o alcance (dá para chegar em tudo?)."""

import copy
from functools import cache

import pygame
import pytest

from jogo.cenario.cipo import Cipo
from jogo.fases import carregador_fases
from jogo.fases.fase import Fase, LugarCipo
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.personagem import carregar_config

MARGEM = 0.85  # regra de design: usar no máximo 85% do pulo
ESCALA = 2
DT = 1 / 60


@pytest.fixture(scope="module")
def floresta():
    return carregador_fases.carregar("01_floresta", ESCALA)


def test_configs_carregam():
    assert config.carregar("jogo")["janela"]["fps"] == 60
    assert {"movimento", "angel", "dark"} <= config.carregar("personagens").keys()
    assert "fundo" in config.carregar("fases")["01_floresta"]


# ---------- o mapa da Floresta ----------


def test_floresta_tem_tamanho_e_desenho(floresta):
    assert floresta.tamanho == (187 * 18 * ESCALA, 30 * 18 * ESCALA)  # 7 telas (a última é a arena)
    assert floresta.desenho.get_size() == floresta.tamanho
    assert floresta.nome == "Floresta 1"


def test_inicio_e_chegada_dentro_do_mundo(floresta):
    mundo = pygame.Rect(0, 0, *floresta.tamanho)
    assert mundo.collidepoint(floresta.inicio)
    assert mundo.contains(floresta.chegada)


def test_inicio_fica_logo_acima_de_um_chao(floresta):
    x, y = floresta.inicio
    abaixo = pygame.Rect(x, y, 1, 40)
    assert abaixo.collidelist(floresta.plataformas) != -1


def test_blocos_viram_poucos_retangulos(floresta):
    """287 blocos de chão no mapa: juntados, a colisão fica bem mais leve."""
    assert len(floresta.plataformas) < 30


def test_detecta_queda_e_chegada(floresta):
    assert floresta.caiu_para_fora(pygame.Rect(100, floresta.altura + 200, 32, 48))
    assert not floresta.caiu_para_fora(pygame.Rect(100, 100, 32, 48))
    assert floresta.chegou(floresta.chegada.copy())


# ---------- juntar blocos ----------


def test_juntar_blocos_faz_retangulos_maiores():
    X, _ = True, False
    grade = [
        [_, X, X, _],
        [_, X, X, _],
        [X, X, X, X],
    ]
    rects = carregador_fases.juntar_blocos(grade, 10)
    area = sum(r.w * r.h for r in rects)
    assert area == 8 * 100  # 8 blocos de 10×10, nada sobrando nem faltando
    assert pygame.Rect(10, 0, 20, 20) in rects  # os 4 de cima viraram um só
    assert len(rects) == 2


def test_superficies_sao_so_os_topos():
    X, _ = True, False
    grade = [
        [_, X, _],
        [X, X, X],
    ]
    sup = carregador_fases.achar_superficies(grade, 10)
    assert pygame.Rect(10, 0, 10, 10) in sup  # topo do bloco do meio
    assert pygame.Rect(0, 10, 10, 10) in sup  # topos dos lados, na linha de baixo
    assert pygame.Rect(20, 10, 10, 10) in sup
    assert len(sup) == 3  # o bloco embaixo do topo não é superfície


# ---------- alcance: dá para chegar em todo lugar? ----------


@cache
def alcance_do_pulo():
    """Altura e distância máximas de um pulo, pelo personagem que alcança menos."""
    alcances = []
    for chave in ("angel", "dark"):
        cfg = carregar_config(chave)
        v, g = cfg["forca_pulo"], cfg["gravidade"]
        altura = v**2 / (2 * g)
        distancia = (2 * v / g) * cfg["velocidade"]  # tempo no ar × velocidade
        alcances.append((altura * MARGEM, distancia * MARGEM))
    return min(a for a, _ in alcances), min(d for _, d in alcances)


def vao_horizontal(a: pygame.Rect, b: pygame.Rect) -> int:
    return max(0, max(a.left, b.left) - min(a.right, b.right))


def da_para_ir(de: pygame.Rect, para: pygame.Rect, altura_max: float, dist_max: float) -> bool:
    """Saindo de cima de `de`, dá para pousar em `para`?"""
    if vao_horizontal(de, para) > dist_max:
        return False
    subida = de.top - para.top
    return subida <= altura_max  # descer (subida negativa) sempre dá


def zona_do_cipo(lugar: LugarCipo) -> pygame.Rect:
    """Onde dá para agarrar o cipó parado (do comprimento mínimo até a ponta)."""
    minimo = config.carregar("cenario")["cipo"]["comprimento_min"]
    ax, ay = lugar.ancora
    return pygame.Rect(ax - 2, ay + minimo, 4, round(lugar.comprimento) - minimo)


def pousos_de_um(classe, lugar: LugarCipo, superficies: list[pygame.Rect]) -> set[int]:
    """Em quais superfícies `classe` pousa saindo deste cipó?

    Simula com a física de verdade: agarra a ponta do cipó parado (o pior caso, sem
    embalo da corrida), embala segurando uma direção e, a cada poucos quadros,
    experimenta soltar ali. O voo vale com a margem de 85% na distância.
    """
    cfg = config.carregar("cenario")["cipo"]
    pousos = set()
    for direcao in (-1, 1):
        cmd = Comandos(direita=direcao > 0, esquerda=direcao < 0, pulo_segurado=True)
        cipo = Cipo(lugar.ancora, lugar.comprimento, cfg)
        p = classe.criar((0, 0))
        cipo.pegar(lugar.comprimento, 0, 0)
        p.cipo = cipo
        for quadro in range(180):  # 3 s embalando
            p.atualizar(DT, cmd, [])
            if quadro % 4:
                continue
            voo = copy.deepcopy(p)
            voo.atualizar(DT, Comandos(pulo_apertado=True, pulo_segurado=True), [])  # solta
            x0 = voo.rect.centerx
            for _ in range(150):
                pes_antes = voo.rect.bottom
                voo.atualizar(DT, cmd, [])
                if voo.vel_y <= 0:
                    continue  # subindo: ainda não pousa
                corpo = voo.rect.copy()
                corpo.centerx = round(x0 + (voo.rect.centerx - x0) * MARGEM)
                for i, s in enumerate(superficies):
                    if pes_antes <= s.top <= corpo.bottom and corpo.right > s.left:
                        if corpo.left < s.right:
                            pousos.add(i)
    return pousos


@cache
def pousos_do_cipo(ancora, comprimento, superficies: tuple) -> set[int]:
    """Pousos que valem para os dois personagens."""
    lugar = LugarCipo(ancora, comprimento)
    rects = [pygame.Rect(s) for s in superficies]
    return pousos_de_um(Angel, lugar, rects) & pousos_de_um(Dark, lugar, rects)


PODERES = config.carregar("poderes")
ALTURA = carregar_config("angel")["altura"]  # altura do corpo (os dois são iguais)
LARGURA = carregar_config("angel")["largura"]


def trechos(fase: Fase) -> tuple[list[pygame.Rect], set[tuple[int, int]]]:
    """Os chãos cortados onde uma parede atravessa a altura do corpo (Parte 12).

    Ex.: o tronco gigante corta o chão em dois trechos. Devolve os trechos e as
    "frestas": pares de trechos vizinhos separados só por uma parede que deixa um
    vão embaixo, baixo demais para passar de pé, mas onde passa a sombra do Dark.
    """
    altura_sombra = PODERES["dark"]["poder2"]["altura"]
    pedacos: list[pygame.Rect] = []
    frestas: set[tuple[int, int]] = set()
    for s in fase.superficies:
        faixa = pygame.Rect(s.left, s.top - ALTURA, s.width, ALTURA)
        cortes = sorted((r for r in fase.plataformas if r.colliderect(faixa)), key=lambda r: r.left)
        x = s.left
        anterior = None  # índice do trecho antes do corte
        fresta = True  # os cortes desde o último trecho deixam passar a sombra?
        for r in cortes:
            if r.left > x:
                pedacos.append(pygame.Rect(x, s.top, r.left - x, s.height))
                if anterior is not None and fresta:
                    frestas.add((anterior, len(pedacos) - 1))
                anterior, fresta = len(pedacos) - 1, True
            fresta = fresta and r.bottom <= s.top - altura_sombra
            x = max(x, r.right)
        if x < s.right:
            pedacos.append(pygame.Rect(x, s.top, s.right - x, s.height))
            if anterior is not None and fresta:
                frestas.add((anterior, len(pedacos) - 1))
    return pedacos, frestas


def paredes_no_caminho(de: pygame.Rect, para: pygame.Rect, fase: Fase) -> list[pygame.Rect]:
    """Blocos entre os dois chãos altos demais para passar pulando (paredes de verdade)."""
    if vao_horizontal(de, para) == 0:
        return []
    altura_max, _ = alcance_do_pulo()
    esq, dir_ = (de, para) if de.right <= para.left else (para, de)
    vao = pygame.Rect(esq.right, 0, dir_.left - esq.right, fase.altura)
    topo_dos_pes = de.top - altura_max  # até onde os pés sobem no pulo
    baixo = min(de.top, para.top) - ALTURA  # o corpo passa a esta altura
    return [
        r
        for r in fase.plataformas
        if r.colliderect(vao) and r.top < topo_dos_pes and r.bottom > baixo
    ]


def ligacoes(quem: str, de: pygame.Rect, para: pygame.Rect, fase: Fase) -> bool:
    """Saindo de `de`, `quem` chega em `para` pulando (e usando os poderes dele)?

    quem = "nenhum" (sem poderes), "angel" ou "dark".
    """
    altura_max, dist_max = alcance_do_pulo()
    if de.top - para.top > altura_max:
        return False
    vao = vao_horizontal(de, para)
    paredes = paredes_no_caminho(de, para, fase)
    if vao <= dist_max and not paredes:
        return True
    poderes = PODERES
    if quem == "angel":
        # Pula e se teletransporta no ar: alcance do pulo + a distância do teletransporte.
        # Atravessa paredes que cabem no teletransporte (o corpo precisa caber do outro lado).
        distancia = poderes["angel"]["poder1"]["distancia"]
        grossura = sum(r.width for r in paredes)
        return vao <= dist_max + distancia * MARGEM and grossura <= (distancia - LARGURA) * MARGEM
    if quem == "dark":
        # Supervelocidade: pula mais longe (mas não atravessa parede).
        multiplicador = poderes["dark"]["poder1"]["multiplicador"]
        return vao <= dist_max * multiplicador and not paredes
    return False


def alcancaveis(fase: Fase, quem: str = "os dois", com_cipos: bool = True) -> set[int]:
    """Percorre a fase como um jogador: parte de onde ele começa e marca os trechos que alcança.

    `quem`: "angel", "dark", "nenhum" (sem poderes de cenário) ou "os dois" (o
    que os dois alcançam: a regra do jogo é que a fase se vence com qualquer um).
    Cada cipó é mais um "lugar": chega-se nele pulando de um chão (o corpo encosta
    no cipó) e, dele, nos chãos onde a simulação do balanço pousa.
    """
    if quem == "os dois":
        return alcancaveis(fase, "angel", com_cipos) & alcancaveis(fase, "dark", com_cipos)
    sup, frestas = trechos(fase)
    cipos = list(fase.cipos) if com_cipos else []
    x, y = fase.inicio
    pe = pygame.Rect(x, y, 1, 40)
    primeira = pe.collidelist(sup)
    visitadas = {primeira}
    fila = [primeira]
    while fila:
        i_atual = fila.pop()
        atual = sup[i_atual]
        novas = {i for i, s in enumerate(sup) if ligacoes(quem, atual, s, fase)}
        if quem == "dark":  # a sombra passa pelas frestas
            novas |= {b for a, b in frestas if a == i_atual} | {
                a for a, b in frestas if b == i_atual
            }
        for lugar in list(cipos):
            if corpo_toca(atual, zona_do_cipo(lugar)):
                cipos.remove(lugar)  # cada cipó só precisa ser simulado uma vez
                chaves = tuple(tuple(r) for r in sup)
                novas |= pousos_do_cipo(lugar.ancora, lugar.comprimento, chaves)
        for i in novas - visitadas:
            visitadas.add(i)
            fila.append(i)
    return visitadas


def alcancados(fase: Fase, quem: str = "os dois") -> list[pygame.Rect]:
    sup, _ = trechos(fase)
    return [sup[i] for i in alcancaveis(fase, quem)]


@pytest.mark.parametrize("quem", ["angel", "dark"])
def test_toda_superficie_da_floresta_e_alcancavel(floresta, quem):
    """A regra do jogo: a fase inteira se vence com QUALQUER um dos dois."""
    sup, _ = trechos(floresta)
    visitadas = alcancaveis(floresta, quem)
    faltando = [tuple(s) for i, s in enumerate(sup) if i not in visitadas]
    assert not faltando, f"{quem}: lugares impossíveis de alcançar: {faltando}"


@pytest.mark.parametrize("quem", ["angel", "dark"])
def test_da_para_chegar_na_bandeira(floresta, quem):
    altura_max, _ = alcance_do_pulo()
    perto = [
        s
        for s in alcancados(floresta, quem)
        if vao_horizontal(s, floresta.chegada) == 0
        and 0 <= s.top - floresta.chegada.bottom <= altura_max
    ]
    assert perto, f"{quem}: nenhum chão alcançável embaixo da bandeira"


def test_o_teste_de_alcance_reprova_lugar_impossivel():
    """Confere que o próprio teste funciona: uma plataforma alta demais é pega."""
    fase = Fase.de_dados(
        {
            "tamanho": [2000, 1000],
            "inicio": [50, 900],
            "chegada": [1900, 850, 20, 50],
            "plataformas": [[0, 900, 2000, 100], [300, 500, 100, 20]],  # 400 px acima
        }
    )
    assert alcancaveis(fase) == {0}


# ---------- perigos e checkpoints da Floresta ----------


def test_floresta_tem_espinhos_e_checkpoints_no_meio_e_antes_do_chefe(floresta):
    assert len(floresta.perigos) >= 4
    assert len(floresta.checkpoints) == 2
    meio = floresta.largura / 2
    assert abs(floresta.checkpoints[0].rect.centerx - meio) < floresta.largura * 0.1
    # O 2º fica logo antes da arena: perdeu para o chefe, recomeça perto dele.
    arena = floresta.chefe.arena
    assert 0 < arena.left - floresta.checkpoints[1].rect.right < 5 * 36
    assert floresta.desenho_frente is not None  # a água


def test_area_de_dano_do_espinho_e_so_a_parte_de_baixo(floresta):
    bloco = 18 * ESCALA
    for p in floresta.perigos:
        assert p.height < bloco / 2
        assert p.width < bloco


def test_checkpoints_ficam_em_chao_alcancavel(floresta):
    visitadas = alcancaveis(floresta)
    sup, _ = trechos(floresta)
    for c in floresta.checkpoints:
        x, y = c.pes
        embaixo = pygame.Rect(x, y, 1, 4).collidelist(sup)
        assert embaixo in visitadas, f"checkpoint em {c.pes} não está num chão alcançável"


def test_ponto_de_volta_e_o_ultimo_checkpoint_ativo(floresta):
    assert floresta.ponto_de_volta() == floresta.inicio
    checkpoint = floresta.checkpoints[0]
    floresta.ativar_checkpoints(pygame.Rect(checkpoint.rect.centerx - 100, 0, 32, 48))
    assert floresta.ponto_de_volta() == floresta.inicio  # ainda não passou
    floresta.ativar_checkpoints(pygame.Rect(checkpoint.rect.centerx + 10, 0, 32, 48))
    assert floresta.ponto_de_volta() == checkpoint.pes
    for c in floresta.checkpoints:  # não deixa o estado vazar para outros testes
        c.ativo = False


# ---------- orbes e secretos: dá para pegar todos? ----------


def corpo_toca(de: pygame.Rect, item: pygame.Rect) -> bool:
    """Pulando de cima de `de`, o corpo do personagem encosta em `item`?

    Simula o pulo com a física dos personagens (já com a margem de 85%), quadro a
    quadro, até ele voltar à altura de onde saiu. A cada instante, ele pode ter
    andado no ar qualquer distância até o máximo, para os dois lados.
    Itens mais baixos que `de` são testados a partir do chão de baixo.
    """
    for chave in ("angel", "dark"):
        cfg = carregar_config(chave)
        v, g, vel = cfg["forca_pulo"], cfg["gravidade"], cfg["velocidade"]
        meia_largura, altura = cfg["largura"] / 2, cfg["altura"]
        t = 0.0
        tocou = False
        while not tocou:
            subida = (v * t - g * t * t / 2) * MARGEM
            if t > 0 and subida < 0:
                break  # voltou à altura de onde pulou
            anda = vel * t * MARGEM + meia_largura
            pes = de.top - subida
            toca_x = de.left - anda < item.right and item.left < de.right + anda
            toca_y = pes - altura < item.bottom and item.top < pes
            tocou = toca_x and toca_y
            t += 1 / 120
        if not tocou:
            return False
    return True


def itens(fase: Fase) -> list[pygame.Rect]:
    orbes = []
    for centro in fase.orbes:
        r = pygame.Rect(0, 0, 24, 24)
        r.center = centro
        orbes.append(r)
    return orbes + [s.area for s in fase.secretos]


def test_floresta_tem_100_orbes_e_3_secretos(floresta):
    """Decisão da Parte 9: quem pega tudo numa fase ganha exatamente 1 vida."""
    assert len(floresta.orbes) == config.carregar("coletaveis")["orbe"]["por_vida"] == 100
    assert len(floresta.secretos) == 3
    assert all(s.imagem is not None for s in floresta.secretos)


def test_toda_orbe_e_todo_secreto_sao_alcancaveis(floresta):
    visitadas = alcancados(floresta)
    faltando = [tuple(i) for i in itens(floresta) if not any(corpo_toca(s, i) for s in visitadas)]
    assert not faltando, f"itens impossíveis de pegar: {faltando}"


def test_nenhum_item_dentro_de_bloco_ou_em_cima_de_espinho(floresta):
    for item in itens(floresta):
        assert item.collidelist(floresta.plataformas) == -1, f"item dentro do chão: {item}"
        assert item.collidelist(floresta.perigos) == -1, f"item no espinho: {item}"


def test_secreto_nao_se_pega_so_andando(floresta):
    """Secreto pede exploração: parado em qualquer chão, o corpo não alcança."""
    altura = carregar_config("angel")["altura"]
    for s in floresta.secretos:
        for chao in floresta.superficies:
            corpo = pygame.Rect(chao.left, chao.top - altura, chao.width, altura)
            assert not corpo.colliderect(s.area), f"secreto em {s.area} se pega andando"


def test_um_secreto_fica_escondido_atras_da_folhagem(floresta):
    """O 3º secreto está atrás de cenário: a folhagem (desenhada na frente) cobre o meio dele."""
    frente = floresta.desenho_frente
    cobertos = [s for s in floresta.secretos if frente.get_at(s.area.center)[:3] != (255, 0, 255)]
    assert len(cobertos) == 1


def test_o_teste_de_alcance_dos_itens_reprova_item_alto_demais():
    chao = pygame.Rect(0, 900, 2000, 100)
    assert corpo_toca(chao, pygame.Rect(100, 820, 24, 24))  # um pulo pega
    assert not corpo_toca(chao, pygame.Rect(100, 700, 24, 24))  # alto demais
    assert not corpo_toca(chao, pygame.Rect(2400, 880, 24, 24))  # longe demais


# ---------- galhos e cipós da Floresta (Parte 10) ----------


def test_floresta_tem_galho_galho_podre_e_2_cipos(floresta):
    visiveis = [g for g in floresta.galhos if g not in floresta.ocultos]
    assert len(visiveis) == 1
    assert len(floresta.galhos_podres) == 1 and floresta.galhos_podres[0].imagem is not None
    assert len(floresta.cipos) == 2


def test_galho_de_ensinar_fica_ao_alcance_do_pulo_e_por_cima_do_caminho(floresta):
    """Ensinar: o galho fica em cima de um chão, a um pulo dele, e quem anda embaixo passa."""
    altura_max, _ = alcance_do_pulo()
    (galho,) = [g for g in floresta.galhos if g not in floresta.ocultos]
    altura = carregar_config("angel")["altura"]
    embaixo = [
        s for s in floresta.superficies if vao_horizontal(s, galho) == 0 and s.top > galho.top
    ]
    assert embaixo
    chao = min(embaixo, key=lambda s: s.top)
    assert chao.top - galho.top <= altura_max
    # O desenho do galho ocupa só a metade de cima do bloco: andando embaixo,
    # a cabeça passa abaixo dele (e, por ser de mão única, nunca trava).
    assert chao.top - altura >= galho.top + galho.height // 2


def borda(fase: Fase, x: int, top: int, lado: str) -> pygame.Rect:
    """O trecho de chão que termina (lado="fim") ou começa (lado="inicio") em `x`."""
    sup, _ = trechos(fase)
    pos = (lambda s: s.right) if lado == "fim" else (lambda s: s.left)
    return next(s for s in sup if pos(s) == x and s.top == top)


def test_buraco_largo_se_passa_com_o_cipo_ou_com_um_poder(floresta):
    """Testar: sem poderes, o buraco de 92 a 98 só se passa de cipó.
    A Angel (pulo + teletransporte) e o Dark (supervelocidade) têm um caminho a mais."""
    t = 36
    antes, depois = (
        borda(floresta, 92 * t, 27 * t, "fim"),
        borda(floresta, 99 * t, 27 * t, "inicio"),
    )
    assert not ligacoes("nenhum", antes, depois, floresta)
    assert ligacoes("angel", antes, depois, floresta)
    assert ligacoes("dark", antes, depois, floresta)


def test_cada_cipo_se_alcanca_pulando_e_leva_a_um_chao(floresta):
    sup, _ = trechos(floresta)
    visitadas = alcancados(floresta)
    chaves = tuple(tuple(r) for r in sup)
    for lugar in floresta.cipos:
        zona = zona_do_cipo(lugar)
        assert any(corpo_toca(s, zona) for s in visitadas), (
            f"cipó em {lugar.ancora} fora de alcance"
        )
        pousos = [sup[i] for i in pousos_do_cipo(lugar.ancora, lugar.comprimento, chaves)]
        assert any(s.left > lugar.ancora[0] for s in pousos), "o cipó não leva para a frente"


def test_ponta_do_cipo_fica_acima_da_agua_e_do_chao(floresta):
    """Pendurado parado, o personagem não encosta no chão nem na água."""
    altura = carregar_config("angel")["altura"]
    mao = config.carregar("cenario")["cipo"]["mao"]
    for lugar in floresta.cipos:
        ax, ay = lugar.ancora
        corpo = pygame.Rect(ax - 16, ay + lugar.comprimento - mao, 32, altura)
        assert corpo.collidelist(floresta.plataformas) == -1
        assert corpo.bottom < floresta.altura - 2 * 36  # a água fica nas 2 últimas linhas


def test_vao_do_fim_pede_o_galho_podre_ou_um_poder(floresta):
    """Surpreender: sem poderes, o vão de 125 a 129 é largo demais para um pulo com a
    margem; o galho podre é o apoio (e cai se o jogador parar em cima)."""
    t = 36
    antes, depois = (
        borda(floresta, 125 * t, 25 * t, "fim"),
        borda(floresta, 130 * t, 25 * t, "inicio"),
    )
    assert not ligacoes("nenhum", antes, depois, floresta)
    (podre,) = [g.area for g in floresta.galhos_podres]
    assert ligacoes("nenhum", antes, podre, floresta) and ligacoes(
        "nenhum", podre, depois, floresta
    )
    assert ligacoes("angel", antes, depois, floresta) and ligacoes("dark", antes, depois, floresta)


# ---------- poderes de cenário na Floresta (Parte 12) ----------


def moita(fase: Fase) -> pygame.Rect:
    """A moita alta do começo (Parte 13: substituiu o tronco gigante da Parte 12)."""
    return next(r for r in fase.plataformas if r.left == 15 * 36 and r.bottom == 26 * 36)


def test_sem_poderes_a_moita_fecha_o_caminho(floresta):
    """Ensinar: logo no começo, uma moita alta e cerrada. Sem poder, não se passa."""
    sup, _ = trechos(floresta)
    sem = [sup[i] for i in alcancaveis(floresta, "nenhum")]
    assert all(s.right <= moita(floresta).left for s in sem)


def test_a_moita_e_alta_demais_para_pular_e_do_tamanho_das_copas(floresta):
    altura_max, _ = alcance_do_pulo()
    chao = next(s for s in trechos(floresta)[0] if s.right == moita(floresta).left)
    assert moita(floresta).top < chao.top - altura_max - 36  # nem no pulo mais alto
    assert moita(floresta).height <= 4 * 36 and moita(floresta).width == 2 * 36


def test_a_moita_tem_uma_toca_para_a_sombra_e_cabe_no_teletransporte(floresta):
    sup, frestas = trechos(floresta)
    tronco = moita(floresta)
    pares = [(sup[a], sup[b]) for a, b in frestas]
    assert any(a.right == tronco.left and b.left == tronco.right for a, b in pares)
    chao = next(s for s in sup if s.right == tronco.left)
    fresta = chao.top - tronco.bottom  # vão embaixo do tronco
    assert PODERES["dark"]["poder2"]["altura"] < fresta < ALTURA
    assert tronco.width + LARGURA <= PODERES["angel"]["poder1"]["distancia"]


def test_galho_oculto_fica_invisivel_e_e_de_mao_unica(floresta):
    """O galho escondido sobre a água do começo: só a inteligência da Angel mostra."""
    assert floresta.ocultos and floresta.desenho_oculto is not None
    for r in floresta.ocultos:
        assert r in floresta.galhos  # de mão única: não bate a cabeça de quem pula embaixo
        assert floresta.desenho.get_at(r.center)[:3] == (255, 0, 255)  # nada no desenho normal
