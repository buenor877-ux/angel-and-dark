"""Lava que sobe e desce, gêiseres e plataformas que afundam (Parte 27)."""

import pygame
import pytest

from jogo.cenario.galho_podre import EstadoGalho, GalhoPodre
from jogo.cenario.lava import EstadoGeiser, EstadoLava, Geiser, Lava
from jogo.cenas.cena_fase import CenaFase
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.personagens.angel import Angel

DT = 1 / 60
CFG = config.carregar("cenario")
LAVA = CFG["lava"]
GEISER = CFG["geiser"]
CHAO = pygame.Rect(0, 1000, 4000, 80)
POCA = pygame.Rect(400, 800, 400, 200)  # a lava chega até 200 px de altura
BICO = pygame.Rect(1500, 860, 40, 140)


def rodar(coisa, segundos):
    for _ in range(round(segundos * 60)):
        coisa.atualizar(DT)


# ---------- a lava: o ritmo ----------


def test_lava_baixa_avisa_sobe_fica_alta_e_desce():
    lava = Lava(POCA, LAVA)
    assert lava.estado == EstadoLava.BAIXA and lava.nivel == 0
    rodar(lava, LAVA["baixa"] + 0.05)
    assert lava.estado == EstadoLava.AVISO  # borbulha antes de subir
    assert lava.altura == LAVA["altura_baixa"]  # e ainda não subiu nada
    rodar(lava, LAVA["aviso"] + LAVA["subindo"] / 2)
    assert lava.estado == EstadoLava.SUBINDO and 0.3 < lava.nivel < 0.7
    rodar(lava, LAVA["subindo"] / 2 + 0.1)
    assert lava.estado == EstadoLava.ALTA and lava.altura == POCA.height
    rodar(lava, LAVA["alta"] + LAVA["descendo"] / 2)
    assert lava.estado == EstadoLava.DESCENDO and 0.3 < lava.nivel < 0.7
    rodar(lava, LAVA["descendo"] / 2 + 0.05)
    assert lava.estado == EstadoLava.BAIXA  # e recomeça


def test_lava_rapida_sobe_mais_depressa_que_a_normal():
    normal, rapida = Lava(POCA, LAVA), Lava(POCA, LAVA, rapida=True)
    rodar(normal, 4.0)
    rodar(rapida, 4.0)
    assert rapida.nivel > normal.nivel


def test_atraso_segura_a_primeira_subida():
    lava = Lava(POCA, LAVA, atraso=2.0)
    rodar(lava, LAVA["baixa"] + 0.5)
    assert lava.estado == EstadoLava.BAIXA  # sem o atraso, já estaria avisando
    rodar(lava, 1.6)
    assert lava.estado == EstadoLava.AVISO


def test_lava_fixa_fica_sempre_cheia():
    lava = Lava(POCA, LAVA, fixa=True)
    assert lava.altura == POCA.height
    rodar(lava, 10)
    assert lava.altura == POCA.height


def test_reiniciar_volta_ao_comeco_do_ritmo():
    lava = Lava(POCA, LAVA)
    rodar(lava, 5)
    lava.reiniciar()
    assert lava.estado == EstadoLava.BAIXA


# ---------- a lava: o dano ----------


def test_lava_so_machuca_o_que_esta_dentro_dela():
    lava = Lava(POCA, LAVA)
    no_chao = pygame.Rect(500, POCA.bottom - 48, 32, 48)  # pés no fundo da poça
    acima = pygame.Rect(500, POCA.top, 32, 48)
    rodar(lava, LAVA["baixa"] - 0.1)
    assert not lava.queima(acima)
    rodar(lava, LAVA["aviso"] + LAVA["subindo"] + 0.2)  # cheia
    assert lava.queima(no_chao) and lava.queima(acima.move(0, 150))
    assert not lava.queima(acima.move(0, -40))  # raspar a superfície por cima não machuca


def test_lava_baixa_nao_machuca_quem_esta_numa_plataforma_alta():
    lava = Lava(POCA, LAVA)
    plataforma = pygame.Rect(500, POCA.bottom - 120 - 48, 32, 48)
    assert not lava.queima(plataforma)


# ---------- o gêiser ----------


def test_geiser_quieto_avisa_e_jorra_em_ritmo():
    g = Geiser(BICO, GEISER)
    assert g.estado == EstadoGeiser.QUIETO and g.perigo() is None
    rodar(g, GEISER["quieto"] + 0.05)
    assert g.estado == EstadoGeiser.AVISO and g.perigo() is None  # o bico brilha, sem machucar
    rodar(g, GEISER["aviso"])
    assert g.estado == EstadoGeiser.JORRANDO and g.perigo() is not None
    rodar(g, GEISER["jorrando"])
    assert g.estado == EstadoGeiser.QUIETO


def test_geiser_so_machuca_jorrando_e_dentro_da_coluna():
    g = Geiser(BICO, GEISER)
    na_coluna = pygame.Rect(BICO.x + 4, BICO.bottom - 48, 32, 48)
    fora = na_coluna.move(100, 0)
    assert not g.queima(na_coluna)  # quieto
    rodar(g, GEISER["quieto"] + GEISER["aviso"] + 0.1)
    assert g.queima(na_coluna) and not g.queima(fora)


def test_geiseres_ficam_fora_de_fase_com_atraso_e_quieto_proprio():
    a, b = Geiser(BICO, GEISER), Geiser(BICO, GEISER, atraso=1.5)
    rodar(a, GEISER["quieto"] + GEISER["aviso"] + 0.1)
    rodar(b, GEISER["quieto"] + GEISER["aviso"] + 0.1)
    assert a.estado == EstadoGeiser.JORRANDO and b.estado != EstadoGeiser.JORRANDO
    longo = Geiser(BICO, GEISER, quieto=5.0)
    rodar(longo, GEISER["quieto"] + 0.5)
    assert longo.estado == EstadoGeiser.QUIETO  # o dele é mais longo


# ---------- a plataforma que afunda ----------


def test_plataforma_afunda_treme_cai_e_volta_mais_devagar_que_o_galho():
    cfg = CFG["plataforma_afunda"]
    p = GalhoPodre(pygame.Rect(0, 900, 108, 36), cfg)
    p.atualizar(DT, pisado=True)
    assert p.estado == EstadoGalho.TREMENDO and p.firme  # o tremor é o aviso
    for _ in range(round(cfg["tempo_tremendo"] * 60) + 2):
        p.atualizar(DT, pisado=False)
    assert p.estado == EstadoGalho.CAIDO and not p.firme
    for _ in range(round(cfg["tempo_volta"] * 60) + 2):
        p.atualizar(DT, pisado=False)
    assert p.estado == EstadoGalho.FIRME and p.firme
    assert cfg["gravidade_queda"] < CFG["galho_podre"]["gravidade_queda"]  # afunda devagar


# ---------- na cena ----------


def cena(**dados):
    base = {
        "tamanho": (4000, 1200),
        "inicio": (100, 1000),
        "chegada": (3800, 900, 100, 100),
        "plataformas": [tuple(CHAO)],
    }
    jogo = type("JogoFalso", (), {})()
    jogo.cfg = config.carregar("jogo")
    base.update(dados)
    c = CenaFase(jogo, Angel, "01_floresta", fase=Fase.de_dados(base))
    return c


def pisar_na_lava(c):
    """Põe o personagem dentro da lava cheia e roda um quadro."""
    p = c.personagem
    c.lavas[0].tempo = LAVA["baixa"] + LAVA["aviso"] + LAVA["subindo"] + 0.1  # cheia
    p.rect.midbottom = (POCA.centerx, POCA.bottom)
    p.x, p.y = float(p.rect.x), float(p.rect.y)
    c.atualizar(DT, [])


def test_cena_cria_lavas_e_geiseres_da_fase():
    c = cena(
        lavas=[(*POCA, 0.0, False, False)],
        geiseres=[(*BICO, 0.0, 3.0)],
        afundam=[(0, 900, 108, 36)],
    )
    assert len(c.lavas) == 1 and len(c.geiseres) == 1
    assert c.geiseres[0].quieto == 3.0
    assert len(c.galhos_podres) == 1  # a plataforma que afunda é uma peça como o galho podre


def test_lava_tira_um_coracao_e_devolve_ao_ultimo_chao_seguro():
    c = cena(lavas=[(*POCA, 0.0, False, False)])
    p = c.personagem
    for _ in range(40):  # assenta no chão, longe da lava
        c.atualizar(DT, [])
    assert p.no_chao
    seguro = c.ultimo_seguro
    assert seguro[0] < POCA.left
    antes = p.vida.coracoes
    pisar_na_lava(c)
    assert p.vida.coracoes == antes - 1
    assert p.rect.midbottom == seguro  # de volta ao chão firme
    assert (p.vel_x, p.vel_y) == (0.0, 0.0)


def test_chao_dentro_da_area_da_lava_nao_vira_chao_seguro():
    c = cena(lavas=[(*POCA, 0.0, False, False)])
    p = c.personagem
    p.no_chao = True
    p.rect.midbottom = (POCA.centerx, POCA.bottom - 100)  # numa plataforma seca dentro da poça
    p.x, p.y = float(p.rect.x), float(p.rect.y)
    assert c._em_fogo_ou_instavel(p)
    seguro = c.ultimo_seguro
    c._fogo(p)
    assert c.ultimo_seguro == seguro  # a lava pode subir: ali não é um lugar para voltar
    p.rect.midbottom = (POCA.left - 300, CHAO.top)  # na margem, longe
    assert not c._em_fogo_ou_instavel(p)
    c._fogo(p)
    assert c.ultimo_seguro == p.rect.midbottom


def test_plataforma_que_afunda_nao_vira_chao_seguro():
    c = cena(afundam=[(300, 950, 108, 36)])
    p = c.personagem
    p.rect.midbottom = (350, 950)
    p.x, p.y = float(p.rect.x), float(p.rect.y)
    p.no_chao = True
    seguro = c.ultimo_seguro
    c._fogo(p)
    assert c.ultimo_seguro == seguro


def test_coluna_do_geiser_machuca_sem_devolver_ao_inicio():
    c = cena(geiseres=[(*BICO, 0.0)])
    p = c.personagem
    for _ in range(40):
        c.atualizar(DT, [])
    c.geiseres[0].tempo = GEISER["quieto"] + GEISER["aviso"] + 0.1  # jorrando
    p.rect.midbottom = (BICO.centerx, BICO.bottom)
    p.x, p.y = float(p.rect.x), float(p.rect.y)
    antes = p.vida.coracoes
    c.atualizar(DT, [])
    assert p.vida.coracoes == antes - 1


def test_perder_a_vida_recomeca_o_ritmo_da_lava_e_do_geiser():
    c = cena(lavas=[(*POCA, 0.0, False, False)], geiseres=[(*BICO, 0.0)])
    for _ in range(300):
        c.atualizar(DT, [])
    assert c.lavas[0].tempo > 0
    c._perder_vida()
    assert c.lavas[0].tempo == 0 and c.geiseres[0].tempo == 0


def test_lava_e_geiser_desenham_em_todos_os_estados():
    tela = pygame.Surface((1600, 1200))

    class Cam:
        x = y = 0

        def na_tela(self, r):
            return r.copy()

    for segundos in (0, LAVA["baixa"] + 0.5, 4.5, 6.5, 8.5):
        lava, geiser = Lava(POCA, LAVA), Geiser(BICO, GEISER)
        rodar(lava, segundos)
        rodar(geiser, segundos / 2)
        lava.desenhar(tela, Cam(), 0.3)
        geiser.desenhar(tela, Cam(), 0.3)


@pytest.mark.parametrize("dados", [{"lavas": [(0, 0, 10, 10)]}, {"geiseres": [(0, 0, 10, 10)]}])
def test_fase_de_dados_aceita_so_a_area(dados):
    base = {"tamanho": (100, 100), "inicio": (0, 0), "chegada": (0, 0, 1, 1), "plataformas": []}
    Fase.de_dados({**base, **dados})


# ---------- o fundo do vulcão (Parte 28) ----------


def test_fundo_do_vulcao_monta_e_desenha_com_a_camera_andando():
    from jogo.fases.fundo import CamadaImagem, Fundo

    cfg = config.carregar("fases")["03_vulcao"]["fundo"]
    fundo = Fundo(cfg, (960, 540), 180)
    assert any(isinstance(c, CamadaImagem) for c in fundo.camadas)
    tela = pygame.Surface((960, 540))

    class Cam:
        x = 0.0
        y = 0.0

    cam = Cam()
    for x in (0, 700, 4000):  # a imagem espelhada emenda sem buraco em qualquer ponto
        cam.x = x
        fundo.atualizar(0.5)
        fundo.desenhar(tela, cam)
        assert tela.get_at((480, 300)) != (255, 0, 255)  # nunca sobra a cor-chave
