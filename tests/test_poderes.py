"""Poderes de cenário (Parte 12) e as melhorias dos ataques pedidas depois da Parte 11."""

import pygame
import pytest

from jogo import inimigos
from jogo.cenas.cena_fase import CenaFase, texto_ajuda
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.golpes import EsferaNegra, Lampejo, RaioNegro, Soco

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 3000, 80)
PODERES = config.carregar("poderes")


def rodar(p, quadros, plataformas, **teclas):
    for _ in range(quadros):
        p.atualizar(DT, Comandos(**teclas), plataformas)


def no_chao(classe, x=500):
    p = classe.criar((x, CHAO.top - 48))
    rodar(p, 5, [CHAO])
    assert p.no_chao
    return p


# ---------- Angel: teletransporte ----------


def test_teletransporte_atravessa_parede_fina():
    parede = pygame.Rect(540, 0, 36, 1000)  # vai até o teto: não dá para pular
    p = no_chao(Angel, x=500)  # encostada na parede
    energia = p.energia.valor
    rodar(p, 1, [CHAO, parede], poder1_apertado=True)
    assert p.rect.left >= parede.right  # apareceu do outro lado
    assert p.energia.valor == energia - PODERES["angel"]["poder1"]["custo"]
    assert any(isinstance(g, Lampejo) for g in p.golpes_novos)


def test_teletransporte_vai_ate_a_distancia_maxima_em_campo_aberto():
    p = no_chao(Angel, x=500)
    x = p.rect.x
    rodar(p, 1, [CHAO], poder1_apertado=True)
    assert p.rect.x - x == pytest.approx(PODERES["angel"]["poder1"]["distancia"], abs=2)


def test_teletransporte_nao_entra_em_parede_grossa_e_nao_gasta():
    grossa = pygame.Rect(532, 0, 400, 1000)
    p = no_chao(Angel, x=500)
    x, energia = p.rect.x, p.energia.valor
    rodar(p, 1, [CHAO, grossa], poder1_apertado=True)
    assert p.rect.x == x and p.energia.valor == energia
    assert not p.golpes_novos


def test_teletransporte_respeita_a_recarga():
    p = no_chao(Angel, x=500)
    rodar(p, 1, [CHAO], poder1_apertado=True)
    x = p.rect.x
    rodar(p, 1, [CHAO], poder1_apertado=True)  # logo em seguida: ainda recarregando
    assert p.rect.x == x


# ---------- Angel: inteligência ----------


def test_inteligencia_liga_por_um_tempo_e_gasta():
    cfg = PODERES["angel"]["poder2"]
    p = no_chao(Angel)
    rodar(p, 1, [CHAO], poder2_apertado=True)
    assert p.visao_ativa and p.energia.valor == 100 - cfg["custo"]
    rodar(p, round(cfg["duracao"] * 60) + 2, [CHAO])
    assert not p.visao_ativa


def test_na_cena_a_inteligencia_mostra_a_plataforma_oculta():
    fase = Fase.de_dados(
        {
            "tamanho": [3000, 1080],
            "inicio": [100, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 3000, 80]],
            "ocultos": [[200, 900, 108, 36]],
        }
    )
    assert pygame.Rect(200, 900, 108, 36) in fase.plataformas  # oculta, mas sólida
    c = CenaFase(JogoFalso(), Angel, "teste", fase=fase)
    tela = pygame.Surface((960, 540))
    c.desenhar(tela)
    antes = tela.get_at(c.camera.na_tela(fase.ocultos[0]).topleft)
    c.personagem.tempo_visao = 3.0
    c.desenhar(tela)
    depois = tela.get_at(c.camera.na_tela(fase.ocultos[0]).topleft)
    assert antes != depois  # o contorno azul aparece


# ---------- Dark: supervelocidade ----------


def test_supervelocidade_corre_mais_e_gasta_energia():
    cfg = PODERES["dark"]["poder1"]
    p = no_chao(Dark)
    rodar(p, 30, [CHAO], direita=True, poder1_segurado=True)
    assert p.vel_x == pytest.approx(260 * cfg["multiplicador"])
    assert p.energia.valor == pytest.approx(100 - cfg["custo_por_segundo"] * 30 / 60, abs=1)


def test_supervelocidade_acaba_junto_com_a_energia():
    p = no_chao(Dark)
    p.energia.valor = 2
    rodar(p, 30, [CHAO], direita=True, poder1_segurado=True)
    assert not p.veloz and p.vel_x == pytest.approx(260)


def test_supervelocidade_pula_mais_longe():
    def distancia(veloz):
        p = no_chao(Dark, x=100)
        rodar(p, 40, [CHAO], direita=True, poder1_segurado=veloz)
        x0 = p.rect.x
        rodar(
            p,
            1,
            [CHAO],
            direita=True,
            poder1_segurado=veloz,
            pulo_apertado=True,
            pulo_segurado=True,
        )
        while not p.no_chao:
            rodar(p, 1, [CHAO], direita=True, poder1_segurado=veloz, pulo_segurado=True)
        return p.rect.x - x0

    assert distancia(True) > distancia(False) * 1.5


# ---------- Dark: sombra ----------


def fresta():
    """Parede que vai até o teto, com um vão de 36 px embaixo (as raízes do tronco)."""
    return pygame.Rect(600, 0, 36, CHAO.top - 36)


def test_sombra_passa_pela_fresta_e_de_pe_nao():
    de_pe = no_chao(Dark, x=500)
    rodar(de_pe, 120, [CHAO, fresta()], direita=True)
    assert de_pe.rect.right <= fresta().left  # bateu

    p = no_chao(Dark, x=500)
    rodar(p, 120, [CHAO, fresta()], direita=True, poder2_segurado=True)
    assert p.sombra and p.rect.height == PODERES["dark"]["poder2"]["altura"]
    assert p.rect.left >= fresta().right  # passou por baixo
    rodar(p, 1, [CHAO, fresta()])  # soltou a tecla: levanta
    assert not p.sombra and p.rect.height == 48 and p.rect.bottom == CHAO.top


def test_sombra_nao_levanta_embaixo_da_fresta():
    p = no_chao(Dark, x=500)
    rodar(p, 25, [CHAO, fresta()], direita=True, poder2_segurado=True)
    embaixo = pygame.Rect(fresta().left, 0, fresta().width, 2000)
    assert p.rect.colliderect(embaixo)  # está bem embaixo do tronco
    p.energia.valor = 0  # acabou a energia bem embaixo do tronco
    rodar(p, 5, [CHAO, fresta()])
    assert p.sombra  # continua sombra (levantar o prenderia dentro do tronco)
    rodar(p, 60, [CHAO, fresta()], direita=True)
    assert not p.sombra  # saiu de baixo: levantou


def test_como_sombra_nao_pula_nem_ataca():
    p = no_chao(Dark)
    rodar(p, 3, [CHAO], poder2_segurado=True)
    rodar(p, 1, [CHAO], poder2_segurado=True, pulo_apertado=True, pulo_segurado=True, ataque1=True)
    assert p.no_chao and not p.golpes_novos


def test_sombra_so_liga_no_chao():
    p = Dark.criar((500, 500))  # no ar
    rodar(p, 1, [CHAO], poder2_segurado=True)
    assert not p.sombra


def test_voltar_ao_checkpoint_desfaz_a_sombra():
    p = no_chao(Dark)
    rodar(p, 3, [CHAO], poder2_segurado=True)
    p.reiniciar()
    assert not p.sombra and p.rect.height == 48


def test_ajuda_mostra_os_4_poderes():
    texto = texto_ajuda(Dark.criar((0, 0)))
    assert "L/Shift: Velocidade" in texto and "S/Baixo: Sombra" in texto
    assert "L/Shift: Teletransporte" in texto_ajuda(Angel.criar((0, 0)))


# ---------- as melhorias dos ataques ----------


def javali_em(x):
    j = inimigos.criar("javali", pygame.Rect(x - 100, CHAO.top - 30, 200, 30))
    for _ in range(3):
        j.atualizar(DT, [CHAO], pygame.Rect(-999, -999, 1, 1))
    return j


def test_soco_joga_o_inimigo_longe_e_faz_estrondo():
    p = no_chao(Angel)
    j = javali_em(p.rect.right + 30)
    soco = Soco(PODERES["angel"]["ataque2"], p.rect, 1)
    soco.atualizar(DT, [CHAO], [j], [])
    assert not j.vivo and j.voo is not None
    assert soco.tremor > 5  # o estrondo treme forte...
    x = j.rect.x
    tela = pygame.Surface((960, 540))
    for _ in range(20):
        j.atualizar(DT, [CHAO], p.rect)
        soco.atualizar(DT, [CHAO], [j], [])
        j.desenhar(tela, Cam)
        soco.desenhar(tela, Cam)
    assert j.rect.x - x > 150  # voou longe, para a frente
    assert soco.tremor < PODERES["angel"]["ataque2"]["tremor"]  # ...e vai acalmando


def test_raio_e_uma_descarga_em_zigue_zague():
    cfg = PODERES["dark"]["ataque1"]
    p = no_chao(Dark, x=100)
    raio = RaioNegro(cfg, p.rect, 1)
    while not raio.disparando:
        raio.atualizar(DT, [CHAO], [], [])
    tela = pygame.Surface((960, 1200))
    tela.fill((0, 0, 0))
    raio.desenhar(tela, Cam)
    meio = raio.rect.centery
    alturas = {
        y
        for x in range(raio.rect.left + 20, raio.rect.right - 20, 9)
        for y in range(meio - 30, meio + 30)
        if tela.get_at((x, y))[:3] == tuple(cfg["cor_borda"])
    }
    assert max(alturas) - min(alturas) > cfg["zigue"]  # o miolo sobe e desce


def test_buraco_negro_estica_e_depois_suga_girando():
    cfg = PODERES["dark"]["ataque2"]
    p = no_chao(Dark)
    esfera = EsferaNegra(cfg, p.rect, 1)
    while not esfera.aberto:
        esfera.atualizar(DT, [CHAO], [], [])
    j = javali_em(esfera.centro[0] + 100)
    esfera.atualizar(DT, [CHAO], [j], [])
    assert j.vivo and j.puxao is not None  # sendo puxado: o desenho estica
    tela = pygame.Surface((960, 1200))
    j.desenhar(tela, Cam)
    for _ in range(60):
        if not j.vivo:
            break
        j.atualizar(DT, [CHAO], p.rect)
        esfera.atualizar(DT, [CHAO], [j], [])
    assert not j.vivo and j.sugado_para == esfera.centro
    for _ in range(30):
        j.atualizar(DT, [CHAO], p.rect)
        j.desenhar(tela, Cam)
    assert j.sumiu


class Cam:
    x = y = 0

    @staticmethod
    def na_tela(r):
        return r.copy()


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")

    def ir_para_escolha(self, ultimo=None, fase=None):
        pass

    def iniciar_fase(self, classe, fase=None):
        pass
