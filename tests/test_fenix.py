"""Fênix corrompida, o sub-chefe da Fase 3, Vulcão (Parte 30)."""

import pygame

from jogo.cenas.cena_fase import CenaFase
from jogo.fases.fase import Fase
from jogo.inimigos.chefes import EstadoChefe, FenixCorrompida, criar
from jogo.nucleo import config
from jogo.personagens.angel import Angel

DT = 1 / 60
ARENA = pygame.Rect(1000, 100, 1200, 620)  # o fundo da arena é y = 720
CORPO = pygame.Rect(1500, 160, 110, 70)
PLATAFORMAS = [pygame.Rect(1100, 540, 160, 24), pygame.Rect(1500, 500, 160, 24)]
CFG = config.carregar("chefes")["fenix_corrompida"]


def fenix():
    f = criar("fenix_corrompida", CORPO, ARENA)
    f.acordar()
    return f


def alvo(x=1700, y=680):
    return pygame.Rect(x, y - 48, 32, 48)


def rodar(f, segundos, a=None, solidos=None):
    for _ in range(round(segundos * 60)):
        f.atualizar(DT, PLATAFORMAS if solidos is None else solidos, a or alvo())


def ate(f, condicao, maximo=900, a=None):
    for _ in range(maximo):
        f.atualizar(DT, PLATAFORMAS, a or alvo())
        if condicao(f):
            return True
    return False


def baixar_vida(f, ate_vida):
    f.tempo_invulneravel = 0
    f.levar_golpe(f.vida - ate_vida)
    f.tempo_invulneravel = 0


# ---------- o começo ----------


def test_dorme_ate_acordar_e_so_depois_ataca():
    f = criar("fenix_corrompida", CORPO, ARENA)
    rodar(f, 5)
    assert f.estado == EstadoChefe.DORMINDO and f.ataque is None
    f.acordar()
    assert f.vivo and f.vida == 28


# ---------- mergulho ----------


def test_mergulho_avisa_com_a_linha_no_alvo_e_depois_cai_em_linha_reta():
    f = fenix()
    a = alvo(1700)
    assert ate(f, lambda f: f.ataque == "mergulho", a=a)
    assert f.fase_ataque == "aviso"
    marcado = f.alvo
    assert marcado == (float(a.centerx), float(a.centery))
    assert not f.machuca(a)  # o aviso, por si, não encosta
    # Muda de lugar durante o aviso: o alvo marcado NÃO muda (a linha é a promessa).
    ate(f, lambda f: f.fase_ataque == "ataque", a=alvo(1200))
    assert f.alvo == marcado
    assert ate(f, lambda f: f.fase_ataque == "cansada", a=alvo(1200))
    assert f.rect.center == (a.centerx, a.centery)  # chegou exatamente onde marcou


def test_mergulho_deixa_cansada_um_tempo_e_volta_ao_poleiro():
    f = fenix()
    ate(f, lambda f: f.fase_ataque == "cansada")
    assert f.tremor > 0
    rodar(f, CFG["mergulho"]["cansada"] + 0.05)
    assert f.fase_ataque == "volta"
    assert ate(f, lambda f: f.ataque is None)
    assert f.rect.center == CORPO.center


def test_etapa_2_mergulha_mais_rapido():
    assert CFG["mergulho"]["velocidade"][1] > CFG["mergulho"]["velocidade"][0]
    assert CFG["mergulho"]["aviso"][1] < CFG["mergulho"]["aviso"][0]


# ---------- penas ----------


def test_penas_so_saem_depois_do_aviso_de_asas_abertas():
    f = fenix()
    f.proximo = 1  # a segunda do ciclo da etapa 1 é a chuva de penas
    assert ate(f, lambda f: f.ataque == "penas")
    rodar(f, CFG["penas"]["aviso"][0] - 0.1)
    assert f.disparos == []  # ainda avisando
    assert ate(f, lambda f: len(f.disparos) >= 5)
    angulos = {round(p.vel_x) for p in f.disparos}
    assert len(angulos) >= 4  # um leque, não uma linha só
    assert all(p.vel_y > 0 for p in f.disparos)  # caem para baixo


# ---------- etapa 2: a enchente ----------


def test_etapa_2_comeca_com_a_enchente_e_o_chao_some():
    f = fenix()
    assert f.solidos_extra() == [f.piso] and f.lava is None
    baixar_vida(f, 14)
    assert f.etapa == 2
    assert ate(f, lambda f: f.ataque == "enchente")
    assert f.fase_ataque == "aviso"
    assert f.solidos_extra() == [f.piso]  # o chão só some depois do aviso (tempo de subir)
    assert f.tremor > 0
    assert ate(f, lambda f: f.enchente >= 1.0)
    assert f.solidos_extra() == []  # coberto pela lava: só sobram as plataformas
    assert f.altura_lava == CFG["lava_alta"]


def test_lava_so_machuca_quem_esta_dentro_e_nao_quem_pisa_na_plataforma():
    f = fenix()
    baixar_vida(f, 14)
    ate(f, lambda f: f.enchente >= 1.0)
    na_lava = alvo(1300, 700)
    na_plataforma = pygame.Rect(1550, PLATAFORMAS[1].top - 48, 32, 48)
    assert f.lava_queima(na_lava)
    assert not f.lava_queima(na_plataforma)


def test_enchente_so_acontece_uma_vez():
    f = fenix()
    baixar_vida(f, 14)
    ate(f, lambda f: f.enchente >= 1.0)
    ataques = set()
    for _ in range(3000):
        f.atualizar(DT, PLATAFORMAS, alvo())
        ataques.add(f.ataque)
    assert "enchente" not in ataques


def test_ponto_seguro_e_o_topo_da_plataforma_mais_perto():
    f = fenix()
    x, y = f.ponto_seguro(alvo(1180, 700), PLATAFORMAS + [f.piso])
    assert (x, y) == (PLATAFORMAS[0].centerx, PLATAFORMAS[0].top)
    x, y = f.ponto_seguro(alvo(1650, 700), PLATAFORMAS + [f.piso])
    assert (x, y) == (PLATAFORMAS[1].centerx, PLATAFORMAS[1].top)


# ---------- explosões ----------


def test_explosoes_avisam_com_marcas_e_depois_acendem_as_colunas():
    f = fenix()
    baixar_vida(f, 14)
    ate(f, lambda f: f.enchente >= 1.0)
    assert ate(f, lambda f: f.ataque == "explosoes")
    assert f.perigos() == []  # o aviso: só as marcas brilhando
    assert len(f.marcas) == 3
    a = alvo(1550, PLATAFORMAS[1].top)
    assert ate(f, lambda f: bool(f.perigos()), a=a)
    colunas = f.perigos()
    assert len(colunas) == 3 and f.tremor > 0
    assert any(c.collidepoint(f.marcas[1], f.base_marcas - 10) for c in colunas)
    rodar(f, CFG["explosoes"]["duracao"] + 0.1)
    assert f.perigos() == []


# ---------- derrota e purificação ----------


def test_golpe_derruba_vida_e_a_invulnerabilidade_segura_o_proximo():
    f = fenix()
    f.levar_golpe(1)
    assert f.vida == 27
    f.levar_golpe(1)
    assert f.vida == 27  # o piscar de dano
    rodar(f, 0.3)
    f.levar_golpe(1)
    assert f.vida == 26


def test_purificada_fica_dourada_a_lava_abaixa_e_o_chao_volta():
    f = fenix()
    baixar_vida(f, 14)
    ate(f, lambda f: f.enchente >= 1.0)
    f.tempo_invulneravel = 0
    f.levar_golpe(99)
    assert f.estado == EstadoChefe.PURIFICANDO and not f.machuca(f.rect)
    assert ate(f, lambda f: f.purificada)
    assert f.lava is None and f.solidos_extra() == [f.piso]
    assert f.perigos() == []


# ---------- na cena ----------


def cena(**dados):
    base = {
        "tamanho": (3000, 720),
        "inicio": (100, 680),
        "chegada": (2100, 600, 80, 80),
        "plataformas": [(0, 680, 900, 40)] + [tuple(p) for p in PLATAFORMAS],
        "chefe": ["fenix_corrompida", tuple(CORPO), tuple(ARENA)],
    }
    jogo = type("JogoFalso", (), {})()
    jogo.cfg = config.carregar("jogo")
    base.update(dados)
    return CenaFase(jogo, Angel, "03_vulcao", fase=Fase.de_dados(base))


def test_cena_cria_a_fenix_e_o_piso_da_arena_e_solido_ate_a_enchente():
    c = cena()
    assert isinstance(c.chefe, FenixCorrompida)
    assert c.chefe.piso in c.solidos
    c.chefe.acordar()
    baixar_vida(c.chefe, 14)
    ate(c.chefe, lambda f: f.enchente >= 1.0)
    assert c.chefe.piso not in c.solidos  # a cena soma o que a Fênix manda


def test_cena_lava_da_fenix_tira_um_coracao_e_leva_para_a_plataforma():
    c = cena()
    c.chefe.acordar()
    baixar_vida(c.chefe, 14)
    ate(c.chefe, lambda f: f.enchente >= 1.0)
    p = c.personagem
    p.rect.midbottom = (1300, 715)  # dentro da lava da arena
    p.x, p.y = float(p.rect.x), float(p.rect.y)
    antes = p.vida.coracoes
    c.atualizar(DT, [])
    assert p.vida.coracoes == antes - 1
    assert p.rect.bottom == PLATAFORMAS[0].top or p.rect.bottom == PLATAFORMAS[1].top


def test_cena_perder_a_vida_reinicia_a_fenix_e_a_lava():
    c = cena()
    c.chefe.acordar()
    baixar_vida(c.chefe, 14)
    ate(c.chefe, lambda f: f.enchente >= 1.0)
    c._perder_vida()
    assert c.chefe.vida == 28 and c.chefe.lava is None and c.chefe.estado == EstadoChefe.DORMINDO


def test_fenix_desenha_em_todos_os_momentos_da_luta():
    tela = pygame.Surface((3000, 720))

    class Cam:
        x = y = 0

        def na_tela(self, r):
            return r.copy()

    f = fenix()
    f.proximo = 0
    cam = Cam()
    for _ in range(60 * 40):
        if f.vida > 14 and f.tempo_estado > 12:
            baixar_vida(f, 14)
        f.atualizar(DT, PLATAFORMAS, alvo(1700, PLATAFORMAS[1].top))
        f.desenhar(tela, cam, f.tempo_estado)
    f.tempo_invulneravel = 0
    f.levar_golpe(99)
    for _ in range(60 * 4):
        f.atualizar(DT, PLATAFORMAS, alvo())
        f.desenhar(tela, cam, f.tempo_estado)
    assert f.purificada
