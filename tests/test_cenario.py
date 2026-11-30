"""Peças de cenário da Parte 10: galho (mão única), galho podre e cipó."""

import math

import pygame
import pytest

from jogo.cenario.cipo import Cipo
from jogo.cenario.galho_podre import EstadoGalho, GalhoPodre, escurecer
from jogo.cenas.cena_fase import CenaFase
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.personagem import Estado

DT = 1 / 60
CHAO = [0, 1000, 3000, 80]


@pytest.fixture(scope="module")
def cfg():
    return config.carregar("cenario")


def rodar(personagem, quadros, comandos=None, plataformas=(), galhos=(), cipos=()):
    for _ in range(quadros):
        personagem.atualizar(DT, comandos or Comandos(), list(plataformas), galhos, cipos)


def no_chao(classe=Angel, x=100):
    """Personagem parado em cima do CHAO."""
    p = classe.criar((x, 1000 - 48))
    rodar(p, 5, plataformas=[pygame.Rect(*CHAO)])
    assert p.no_chao
    return p


# ---------- galho: pisa em cima, atravessa por baixo ----------


def test_pula_atravessando_o_galho_e_pousa_em_cima():
    chao = pygame.Rect(*CHAO)
    galho = pygame.Rect(60, 930, 120, 36)  # 70 px acima do chão, em cima do personagem
    p = no_chao()
    rodar(p, 1, Comandos(pulo_apertado=True, pulo_segurado=True), [chao], [galho])
    subiu_por_dentro = False
    for _ in range(90):
        rodar(p, 1, Comandos(pulo_segurado=True), [chao], [galho])
        subiu_por_dentro |= p.rect.colliderect(galho)
    assert subiu_por_dentro  # não bateu a cabeça: passou pelo galho
    assert p.no_chao and p.rect.bottom == galho.top  # e ficou em cima dele


def test_em_cima_do_galho_da_para_andar_e_pular_de_novo():
    chao = pygame.Rect(*CHAO)
    galho = pygame.Rect(0, 900, 400, 36)
    p = Angel.criar((100, 900 - 48))
    rodar(p, 5, plataformas=[chao], galhos=[galho])
    assert p.no_chao and p.rect.bottom == 900
    rodar(p, 20, Comandos(direita=True), [chao], [galho])
    assert p.no_chao and p.rect.bottom == 900 and p.rect.x > 120
    rodar(p, 1, Comandos(pulo_apertado=True, pulo_segurado=True), [chao], [galho])
    assert p.vel_y < 0


def test_sair_da_ponta_do_galho_cai():
    chao = pygame.Rect(*CHAO)
    galho = pygame.Rect(0, 900, 150, 36)
    p = Angel.criar((100, 900 - 48))
    rodar(p, 5, plataformas=[chao], galhos=[galho])
    rodar(p, 60, Comandos(direita=True), [chao], [galho])
    assert p.rect.bottom == chao.top  # passou da ponta e desceu até o chão


# ---------- galho podre ----------


def test_galho_podre_treme_cai_e_volta(cfg):
    g = GalhoPodre(pygame.Rect(0, 0, 72, 36), cfg["galho_podre"])
    g.atualizar(DT, pisado=False)
    assert g.estado == EstadoGalho.FIRME
    g.atualizar(DT, pisado=True)
    assert g.estado == EstadoGalho.TREMENDO and g.firme  # ainda aguenta
    tempo = 0.0
    while g.estado == EstadoGalho.TREMENDO:
        g.atualizar(DT, pisado=False)  # saiu de cima: cai do mesmo jeito
        tempo += DT
    assert tempo == pytest.approx(cfg["galho_podre"]["tempo_tremendo"], abs=2 * DT)
    assert g.estado == EstadoGalho.CAIDO and not g.firme
    while g.estado == EstadoGalho.CAIDO:
        g.atualizar(DT, pisado=False)
        tempo += DT
    assert g.estado == EstadoGalho.FIRME and g.queda == 0


def test_escurecer_nao_mostra_o_vazio():
    img = pygame.Surface((4, 1))
    img.fill((255, 0, 255))
    img.set_at((0, 0), (200, 160, 120))
    img.set_colorkey((255, 0, 255))
    escura = escurecer(img, (128, 128, 128))
    assert escura.get_colorkey() == (255, 0, 255, 255)
    assert escura.get_at((3, 0))[:3] == (255, 0, 255)  # o vazio continua vazio
    assert escura.get_at((0, 0))[0] < 200  # o desenho ficou mais escuro
    assert not escura.get_flags() & pygame.SRCALPHA  # leve na web


def fase_galho_podre():
    """Um buraco com um galho podre no meio: precisa pisar nele para passar."""
    return Fase.de_dados(
        {
            "tamanho": [3000, 1200],
            "inicio": [100, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 800, 80], [1100, 1000, 1900, 80]],
            "podres": [[900, 1000, 100, 36]],
        }
    )


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")
        self.pedidos = []

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo))

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe))


def test_na_cena_o_galho_podre_cai_debaixo_de_quem_fica_parado():
    c = CenaFase(JogoFalso(), Angel, "teste", fase=fase_galho_podre())
    p = c.personagem
    p.x, p.y = 930.0, 1000.0 - 48 - 20  # caindo em cima do galho
    p._sincronizar_rect()
    for _ in range(10):
        c.atualizar(DT, [])
    galho = c.galhos_podres[0]
    assert p.no_chao and galho.estado == EstadoGalho.TREMENDO
    for _ in range(40):
        c.atualizar(DT, [])
    assert galho.estado == EstadoGalho.CAIDO
    for _ in range(120):
        c.atualizar(DT, [])
        if p.vida.vidas < 3:
            break
    assert p.vida.vidas == 2  # ficou parado, caiu no buraco e perdeu 1 vida
    assert galho.estado == EstadoGalho.FIRME  # o trecho recomeça com o galho no lugar


# ---------- cipó ----------


def test_cipo_parado_fica_quase_reto(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    for _ in range(600):
        cipo.atualizar(DT)
    assert abs(math.degrees(cipo.angulo)) < 6  # só a brisa
    assert cipo.ponta[1] == pytest.approx(700, abs=5)


def test_pegar_transforma_a_corrida_em_balanco(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    cipo.pegar(200, vel_x=260, vel_y=0)
    assert cipo.vel_angular == pytest.approx(260 / 200)
    vx, vy = cipo.velocidade()
    assert vx == pytest.approx(260) and vy == pytest.approx(0)


def test_segurar_a_direcao_embala_e_sem_empurrar_vai_parando(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    cipo.pegar(200, 0, 0)
    for _ in range(300):
        cipo.atualizar(DT, direcao=1)
    embalado = max(abs(cipo.angulo), 0)
    maior = 0.0
    for _ in range(240):
        cipo.atualizar(DT, direcao=1)
        maior = max(maior, abs(cipo.angulo))
    assert math.degrees(maior) > 45  # balança forte
    for _ in range(1800):  # 30 s soltando a direção
        cipo.atualizar(DT, direcao=0)
    assert abs(cipo.angulo) < embalado / 2


def test_cipo_nao_passa_do_angulo_maximo(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    cipo.pegar(200, 2000, 0)  # embalo exagerado
    for _ in range(120):
        cipo.atualizar(DT, direcao=1)
        assert abs(math.degrees(cipo.angulo)) <= cfg["cipo"]["angulo_max"] + 1e-6


def test_onde_pegar(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    assert cipo.onde_pegar(pygame.Rect(484, 650, 32, 48)) == pytest.approx(150, abs=6)
    assert cipo.onde_pegar(pygame.Rect(484, 520, 32, 10)) is None  # perto demais da âncora
    assert cipo.onde_pegar(pygame.Rect(600, 650, 32, 48)) is None  # longe do cipó


def atravessar_com_cipo(classe, cfg, buraco=(800, 1100), soltar_em=30):
    """Corre, pula no cipó, embala segurando para a direita e solta quando o
    cipó passa de `soltar_em` graus indo para a frente. Devolve o personagem.

    O cipó fica a 110 px da borda de onde se pula, com a ponta 90 px acima do chão.
    """
    chao = [pygame.Rect(0, 1000, buraco[0], 80), pygame.Rect(buraco[1], 1000, 2000, 80)]
    cipo = Cipo((buraco[0] + 110, 1000 - 290), 200, cfg["cipo"])
    p = classe.criar((buraco[0] - 200, 1000 - 48))
    rodar(p, 5, plataformas=chao, cipos=[cipo])
    pulou = segurou = soltou = False
    for _ in range(60 * 12):
        cmd = Comandos(direita=True, pulo_segurado=True)
        if not pulou and p.rect.right >= buraco[0] - 4:
            cmd.pulo_apertado = pulou = True
        if p.cipo is not None:
            segurou = True
            indo_para_frente = cipo.vel_angular > 0
            if indo_para_frente and math.degrees(cipo.angulo) > soltar_em:
                cmd.pulo_apertado = soltou = True
        p.atualizar(DT, cmd, chao, (), [cipo])
        if soltou and p.no_chao:
            break
        if p.rect.top > 1300:
            break
    return p, segurou, soltou, chao


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_buraco_largo_demais_para_o_pulo_se_atravessa_com_o_cipo(classe, cfg):
    p, segurou, soltou, chao = atravessar_com_cipo(classe, cfg)
    assert segurou and soltou
    assert p.no_chao and p.rect.left >= chao[1].left  # do outro lado
    assert p.estado != Estado.PENDURADO


def test_sem_o_cipo_o_mesmo_buraco_nao_da(cfg):
    """Confere que o buraco do teste acima é mesmo largo demais para um pulo."""
    chao = [pygame.Rect(0, 1000, 800, 80), pygame.Rect(1100, 1000, 2000, 80)]
    p = Angel.criar((600, 1000 - 48))
    rodar(p, 5, plataformas=chao)
    pulou = False
    for _ in range(240):
        cmd = Comandos(direita=True, pulo_segurado=True)
        if not pulou and p.rect.right >= 796:
            cmd.pulo_apertado = pulou = True
        p.atualizar(DT, cmd, chao)
    assert p.rect.top > 1000  # caiu no buraco


def test_soltar_leva_o_embalo_e_nao_agarra_de_novo_na_hora(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    p = Angel.criar((0, 0))
    p.vel_x = 300.0
    p.x, p.y = 484.0, 640.0
    p._sincronizar_rect()
    p.no_chao = False
    rodar(p, 1, Comandos(direita=True), cipos=[cipo])
    assert p.cipo is cipo and cipo.segurado and p.estado == Estado.PENDURADO
    rodar(p, 10, Comandos(direita=True), cipos=[cipo])
    rodar(p, 1, Comandos(direita=True, pulo_apertado=True, pulo_segurado=True), cipos=[cipo])
    assert p.cipo is None and not cipo.segurado
    assert p.vel_y < 0 and p.vel_x > 0  # pulou para cima e para a frente
    rodar(p, 3, Comandos(direita=True, pulo_segurado=True), cipos=[cipo])
    assert p.cipo is None  # ainda encostado no cipó, mas acabou de soltar


def test_levar_dano_derruba_do_cipo(cfg):
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    p = Angel.criar((0, 0))
    p.x, p.y = 484.0, 640.0
    p._sincronizar_rect()
    rodar(p, 1, cipos=[cipo])
    assert p.cipo is cipo
    assert p.levar_dano(400)
    assert p.cipo is None and not cipo.segurado


def test_balanco_que_bate_na_parede_para(cfg):
    parede = pygame.Rect(560, 0, 100, 2000)
    cipo = Cipo((500, 500), 200, cfg["cipo"])
    p = Angel.criar((0, 0))
    p.x, p.y = 484.0, 640.0
    p._sincronizar_rect()
    rodar(p, 1, plataformas=[parede], cipos=[cipo])
    for _ in range(300):
        rodar(p, 1, Comandos(direita=True), [parede], cipos=[cipo])
        assert not p.rect.colliderect(parede)


def test_perder_vida_solta_e_endireita_os_cipos():
    fase = Fase.de_dados(
        {
            "tamanho": [3000, 1200],
            "inicio": [100, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 800, 80], [1100, 1000, 1900, 80]],
            "cipos": [[950, 720, 190]],
        }
    )
    c = CenaFase(JogoFalso(), Angel, "teste", fase=fase)
    p = c.personagem
    p.x, p.y = 934.0, 860.0
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert p.cipo is c.cipos[0]
    p.levar_dano(0)
    p.y = 2000.0  # caiu no buraco
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert p.vida.vidas == 2 and p.cipo is None
    assert c.cipos[0].angulo == 0 and not c.cipos[0].segurado
    c.desenhar(pygame.Surface((960, 540)))
