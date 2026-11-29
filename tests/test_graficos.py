"""Sprites dos inimigos e da Árvore Anciã, e os efeitos novos dos poderes (Parte 15)."""

import pygame
import pytest

from jogo import inimigos
from jogo.inimigos.chefes import ArvoreAncia, EstadoChefe
from jogo.inimigos.javali import EstadoJavali
from jogo.inimigos.planta import EstadoPlanta
from jogo.nucleo import config
from jogo.personagens.habilidades.efeitos import brilho, faiscas
from jogo.personagens.habilidades.golpes import Lampejo
from jogo.personagens.sprites import IMAGENS, folha

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 3000, 80)
LONGE = pygame.Rect(-9999, -9999, 1, 1)


class Cam:
    x = y = 0

    @staticmethod
    def na_tela(r):
        return r.move(-400, -800)


def criar(tipo, x=600):
    area = pygame.Rect(x - 100, CHAO.top - 60, 200, 60)
    if tipo == "vespa":
        area = pygame.Rect(x - 100, CHAO.top - 300, 200, 200)
    return inimigos.criar(tipo, area)


# ---------- as folhas ----------


@pytest.mark.parametrize(
    "nome, animacoes",
    [
        ("javali", {"andando", "aviso", "investindo"}),
        ("planta", {"parada", "cuspindo", "semente"}),
        ("vespa", {"voando"}),
        (
            "arvore_ancia",
            {"corrompida", "sacudindo", "olhos_acesos", "purificada", "raiz", "fruto"},
        ),
    ],
)
def test_cada_folha_de_inimigo_tem_suas_animacoes(nome, animacoes):
    f = folha(nome, "inimigos")
    assert set(f.quadros) == animacoes
    assert (IMAGENS / "inimigos" / f"{nome}.png").stat().st_size < 150_000


def test_a_folha_dos_inimigos_olha_para_a_esquerda():
    """Os inimigos vêm na direção do jogador: a folha olha para a esquerda e vira para a direita."""
    f = folha("javali", "inimigos")
    assert f.lado == -1
    assert f.quadro("andando", 0, -1) is f.quadros["andando"][0]
    assert f.quadro("andando", 0, 1) is not f.quadros["andando"][0]


@pytest.mark.parametrize(
    "tipo, largura, altura", [("javali", 44, 30), ("planta", 30, 40), ("vespa", 28, 22)]
)
def test_sprite_perto_do_tamanho_do_corpo(tipo, largura, altura):
    """O desenho passa um pouco do corpo (presas, folhas, asas), mas não muito."""
    i = criar(tipo)
    quadro = i.quadro_sprite()
    assert altura <= quadro.get_height() <= altura * 1.7
    assert largura * 0.8 <= quadro.get_width() <= largura * 1.6


# ---------- qual quadro aparece ----------


def test_javali_anda_avisa_e_investe_com_quadros_diferentes():
    j = criar("javali")
    for _ in range(30):
        j.atualizar(DT, [CHAO], LONGE)
    assert j.animacao()[0] == "andando"
    j.estado = EstadoJavali.AVISO
    assert j.animacao()[0] == "aviso" and j.avisando
    j.estado = EstadoJavali.INVESTIDA
    assert j.animacao()[0] == "investindo" and not j.avisando


def test_planta_abre_a_boca_no_aviso_e_a_semente_tem_sprite():
    p = criar("planta")
    assert p.animacao()[0] == "parada"
    p.estado, p.cronometro = EstadoPlanta.AVISO, p.cfg["tempo_aviso"]
    assert p.animacao() == ("cuspindo", 0)
    p.cronometro = 0.01
    assert p.animacao() == ("cuspindo", 2)  # boca toda aberta: a semente vem
    p.cuspir()
    assert p.disparos[0].imagem is not None


def test_vespa_bate_as_asas_e_fica_centrada_no_corpo():
    v = criar("vespa")
    quadros = set()
    for _ in range(20):
        v.atualizar(DT, [CHAO], LONGE)
        quadros.add(v.animacao()[1] % 3)
    assert len(quadros) == 3
    q = v.quadro_sprite()
    assert v.onde_desenhar(q, v.rect).center == v.rect.center


@pytest.mark.parametrize("tipo", ["javali", "planta", "vespa"])
def test_inimigo_desenha_todos_os_estados_com_sprite(tipo):
    tela = pygame.Surface((960, 540))
    for efeito in ({}, {"arremesso": (400, -300)}, {"sugar_para": (650, 900)}, {"tostar": True}):
        i = criar(tipo)
        i.desenhar(tela, Cam)
        if not efeito:  # pisado: pisca branco e amassa
            i.derrotar()
        else:
            i.levar_golpe(1, **efeito)
        while not i.sumiu:
            i.atualizar(DT, [CHAO], LONGE)
            i.desenhar(tela, Cam)


# ---------- a Árvore Anciã ----------


def arvore():
    return ArvoreAncia(pygame.Rect(1500, 784, 144, 216), config.carregar("chefes")["arvore_ancia"])


def test_arvore_raiz_e_fruto_usam_o_sprite():
    a = arvore()
    a.acordar()
    alvo = pygame.Rect(600, CHAO.top - 48, 32, 48)
    for _ in range(60 * 8):
        a.atualizar(DT, [CHAO], alvo)
        if a.raizes:
            assert a.raizes[0].imagem is not None
        if a.disparos:
            break
    assert a.disparos and a.disparos[0].imagem is not None


def test_arvore_desenha_da_luta_ate_purificada():
    tela = pygame.Surface((960, 1200))

    class CamArvore:
        x, y = 1000, 0

        @staticmethod
        def na_tela(r):
            return r.move(-1000, 0)

    a = arvore()
    a.desenhar(tela, CamArvore, 0)
    a.acordar()
    alvo = pygame.Rect(1300, CHAO.top - 48, 32, 48)
    for i in range(60 * 6):
        a.atualizar(DT, [CHAO], alvo)
        a.desenhar(tela, CamArvore, i * DT)
    a.vida, a.tempo_invulneravel = 1, 0
    a.levar_golpe(1)
    for i in range(200):
        a.atualizar(DT, [CHAO], alvo)
        a.desenhar(tela, CamArvore, i * DT)
    assert a.estado == EstadoChefe.PURIFICADA


# ---------- efeitos dos poderes ----------


def test_brilho_clareia_como_luz_e_so_em_volta():
    tela = pygame.Surface((100, 100))
    tela.fill((40, 40, 40))
    brilho(tela, (50, 50), 20, (200, 100, 0))
    centro = tela.get_at((50, 50))
    assert centro.r > 200 and centro.g > 100 and centro.b == 40  # somou a cor
    assert tela.get_at((5, 5)) == (40, 40, 40)  # longe: nada muda
    branco = pygame.Surface((10, 10))
    branco.fill((255, 255, 255))
    brilho(branco, (5, 5), 5, (200, 100, 0))
    assert branco.get_at((5, 5)) == (255, 255, 255)  # luz no branco continua branco


def test_faiscas_mesmo_instante_mesmo_desenho():
    a, b = pygame.Surface((80, 80)), pygame.Surface((80, 80))
    faiscas(a, (40, 40), 0.4, 10, 30, (255, 255, 0), 7)
    faiscas(b, (40, 40), 0.4, 10, 30, (255, 255, 0), 7)
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB")


def test_lampejo_desenha_sem_transparencia():
    cfg = config.carregar("poderes")["angel"]["poder1"]
    tela = pygame.Surface((960, 540))
    lampejo = Lampejo(cfg, pygame.Rect(400, 900, 32, 48), pygame.Rect(540, 900, 32, 48))
    while lampejo.ativo:
        lampejo.atualizar(DT, [], [], [])
        lampejo.desenhar(tela, Cam)
    assert not tela.get_flags() & pygame.SRCALPHA
