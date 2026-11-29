"""Sprites de Angel e Dark e o inimigo tostado pelo raio (Parte 14)."""

import pygame
import pytest

from jogo import inimigos
from jogo.cenario.cipo import Cipo
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.golpes import RaioNegro, Soco
from jogo.personagens.personagem import Estado
from jogo.personagens.sprites import PASTA, folha

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 3000, 80)
ANIMACOES = {"parado", "correndo", "pulo", "ataque1", "ataque2", "cipo", "dano"}


def parado(classe, x=500):
    p = classe.criar((x, CHAO.top - 48))
    for _ in range(5):
        p.atualizar(DT, Comandos(), [CHAO])
    return p


def rodar(p, n, **teclas):
    for _ in range(n):
        p.atualizar(DT, Comandos(**teclas), [CHAO])


# ---------- as folhas ----------


@pytest.mark.parametrize("nome, extras", [("angel", set()), ("dark", {"sombra"})])
def test_cada_folha_tem_todas_as_animacoes(nome, extras):
    f = folha(nome)
    assert set(f.quadros) == ANIMACOES | extras
    assert f.total("parado") == 4 and f.total("correndo") == 6
    assert f.total("ataque1") == 3 and f.total("ataque2") == 3


@pytest.mark.parametrize("nome", ["angel", "dark"])
def test_sprite_do_tamanho_do_corpo_e_leve_para_a_web(nome):
    """O desenho tem quase o tamanho do corpo (48 de altura): o cabelo passa um pouco."""
    quadro = folha(nome).quadro("parado", 0)
    assert 48 <= quadro.get_height() <= 58 and 26 <= quadro.get_width() <= 40
    assert quadro.get_colorkey() is not None  # sem alfa por pixel (rápido na web)
    assert (PASTA / f"{nome}.png").stat().st_size < 120_000


def test_olhando_para_a_esquerda_o_quadro_e_espelhado():
    f = folha("angel")
    direita, esquerda = f.quadro("correndo", 2, 1), f.quadro("correndo", 2, -1)
    w = direita.get_width()
    for y in range(0, direita.get_height(), 7):
        for x in range(0, w, 5):
            assert direita.get_at((x, y)) == esquerda.get_at((w - 1 - x, y))


# ---------- qual quadro aparece ----------


def test_parado_respira_e_correndo_mexe_as_pernas():
    p = parado(Angel)
    assert p.animacao()[0] == "parado"
    vistos = set()
    for _ in range(60):
        rodar(p, 1)
        vistos.add(p.animacao()[1] % 4)
    assert len(vistos) == 4  # os 4 quadros em 1 s
    rodar(p, 20, direita=True)
    assert p.animacao()[0] == "correndo"


def test_pulo_subindo_e_caindo():
    p = parado(Angel)
    rodar(p, 3, pulo_apertado=True, pulo_segurado=True)
    assert p.estado == Estado.PULANDO and p.animacao() == ("pulo", 0)
    while p.vel_y < 0:
        rodar(p, 1, pulo_segurado=True)
    rodar(p, 2)
    assert p.estado == Estado.CAINDO and p.animacao() == ("pulo", 1)


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_ataque_mostra_os_3_quadros_e_volta(classe):
    p = parado(classe)
    p.atualizar(DT, Comandos(ataque2=True), [CHAO])
    quadros = []
    for _ in range(30):
        quadros.append(p.animacao())
        rodar(p, 1)
    nomes = [n for n, _ in quadros]
    assert nomes[0] == "ataque2" and nomes[-1] == "parado"
    assert [i for n, i in quadros if n == "ataque2"][-1] == 2  # chegou ao 3º quadro


def test_levando_dano_e_pendurado():
    p = parado(Dark)
    p.levar_dano(p.rect.centerx + 50)
    p.atualizar(DT, Comandos(), [CHAO])
    assert p.animacao() == ("dano", 0)
    cipo = Cipo((500, 500), 200, config.carregar("cenario")["cipo"])
    a = Angel.criar((484, 640))
    a.atualizar(DT, Comandos(), [], cipos=[cipo])
    assert a.animacao() == ("cipo", 0)
    quadro = a.quadro_atual()
    assert a.onde_desenhar(quadro, a.rect).top == a.rect.top  # as mãos no cipó


def test_dark_sombra_rasteja():
    p = parado(Dark)
    rodar(p, 3, poder2_segurado=True)
    assert p.sombra and p.animacao() == ("sombra", 0)  # parado: não mexe
    vistos = set()
    for _ in range(30):
        rodar(p, 1, poder2_segurado=True, direita=True)
        vistos.add(p.animacao()[1] % 2)
    assert vistos == {0, 1}


def test_pes_do_desenho_nos_pes_do_corpo():
    p = parado(Dark)
    quadro = p.quadro_atual()
    lugar = p.onde_desenhar(quadro, p.rect)
    assert lugar.bottom == p.rect.bottom and lugar.centerx == p.rect.centerx


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_desenha_tudo_com_sprite(classe):
    tela = pygame.Surface((960, 540))

    class Cam:
        x = y = 0

        @staticmethod
        def na_tela(r):
            return r.move(-300, -700)

    p = parado(classe)
    for teclas in (
        {},
        {"direita": True, "poder1_segurado": True},  # o rastro do Dark
        {"ataque1": True},
        {"poder2_apertado": True, "poder2_segurado": True},  # a auréola / a sombra
    ):
        for _ in range(10):
            p.atualizar(DT, Comandos(**teclas), [CHAO])
            p.desenhar(tela, Cam)


# ---------- o raio do Dark tosta ----------


def javali_em(x):
    return inimigos.criar("javali", pygame.Rect(x - 100, CHAO.top - 30, 200, 30))


def test_o_raio_tosta_e_o_soco_nao():
    poderes = config.carregar("poderes")
    p = parado(Dark)
    alvo = javali_em(p.rect.right + 80)
    raio = RaioNegro(poderes["dark"]["ataque1"], p.rect, 1)
    for _ in range(60):
        raio.atualizar(DT, [CHAO], [alvo], [])
    assert not alvo.vivo and alvo.tostado
    outro = javali_em(p.rect.right + 30)
    soco = Soco(poderes["angel"]["ataque2"], p.rect, 1)
    for _ in range(60):
        soco.atualizar(DT, [CHAO], [outro], [])
    assert not outro.vivo and not outro.tostado


def test_tostado_fica_um_tempo_e_some():
    j = javali_em(600)
    j.levar_golpe(2, tostar=True)
    tempo = j.cfg["tempo_tostado"]
    for _ in range(round(tempo * 60) - 3):
        j.atualizar(DT, [CHAO], pygame.Rect(0, 0, 1, 1))
    assert not j.sumiu
    for _ in range(6):
        j.atualizar(DT, [CHAO], pygame.Rect(0, 0, 1, 1))
    assert j.sumiu


def test_vespa_tostada_cai_e_para_no_chao():
    v = inimigos.criar("vespa", pygame.Rect(500, 700, 200, 200))
    v.atualizar(DT, [CHAO], pygame.Rect(0, 0, 1, 1))
    v.levar_golpe(2, tostar=True)
    for _ in range(50):
        v.atualizar(DT, [CHAO], pygame.Rect(0, 0, 1, 1))
    assert v.rect.bottom == CHAO.top


def test_tostado_desenha_do_choque_ate_a_cinza():
    tela = pygame.Surface((300, 300))

    class Cam:
        x = y = 0

        @staticmethod
        def na_tela(r):
            return r.move(-450, -850)

    for tipo in ("javali", "vespa", "planta"):
        area = pygame.Rect(500, 900, 100, 100)
        inimigo = inimigos.criar(tipo, area)
        inimigo.levar_golpe(2, tostar=True)
        while not inimigo.sumiu:
            inimigo.atualizar(DT, [CHAO], pygame.Rect(0, 0, 1, 1))
            inimigo.desenhar(tela, Cam)
