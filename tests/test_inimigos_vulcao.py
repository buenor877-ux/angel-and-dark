"""Inimigos da Fase 3, Vulcão: salamandra, golem de magma e morcego de brasa (Parte 29)."""

import pygame

from jogo import inimigos
from jogo.cenas.cena_fase import CenaFase
from jogo.fases.fase import Fase
from jogo.inimigos.golem_magma import EstadoGolem
from jogo.inimigos.morcego_brasa import EstadoMorcego
from jogo.inimigos.salamandra import EstadoSalamandra
from jogo.nucleo import config
from jogo.personagens.angel import Angel

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 4000, 80)
LONGE = pygame.Rect(-9999, -9999, 32, 48)
LAVA_SUPERFICIE = 1000


def jogador(x, y=None):
    return pygame.Rect(x, (CHAO.top if y is None else y) - 48, 32, 48)


def rodar(inimigo, segundos, alvo=LONGE, solidos=None):
    for _ in range(round(segundos * 60)):
        inimigo.atualizar(DT, [CHAO] if solidos is None else solidos, alvo)


# ---------- salamandra ----------


def salamandra(x=800):
    # o território é a faixa de salto: o fundo dele é a superfície da lava
    return inimigos.criar("salamandra", pygame.Rect(x, 800, 360, LAVA_SUPERFICIE - 800))


def test_salamandra_escondida_nao_machuca_nem_leva_golpe():
    s = salamandra()
    assert s.estado == EstadoSalamandra.ESCONDIDA
    assert not s.machuca(jogador(s.rect.centerx, 1000))
    s.levar_golpe(1)
    assert s.vivo  # debaixo da lava: o golpe não pega


def test_salamandra_avisa_bolhas_e_olhos_antes_de_saltar():
    s = salamandra()
    alvo = jogador(s.rect.centerx + 100)
    cfg = s.cfg
    rodar(s, cfg["tempo_escondida"] + 0.05, alvo)
    assert s.estado == EstadoSalamandra.AVISO and s.avisando
    assert not s.machuca(alvo)  # o aviso não machuca
    rodar(s, cfg["tempo_aviso"] / 2, alvo)
    assert s.estado == EstadoSalamandra.AVISO  # e dura o tempo todo
    rodar(s, cfg["tempo_aviso"] / 2 + 0.05, alvo)
    assert s.estado == EstadoSalamandra.SALTO


def test_salamandra_so_salta_com_o_jogador_perto():
    s = salamandra()
    rodar(s, s.cfg["tempo_escondida"] + 2, jogador(s.rect.centerx + 2000))
    assert s.estado == EstadoSalamandra.ESCONDIDA


def test_salamandra_salta_em_arco_dentro_do_territorio_e_volta_para_a_lava():
    s = salamandra()
    alvo = jogador(s.rect.centerx + 100)
    rodar(s, s.cfg["tempo_escondida"] + s.cfg["tempo_aviso"] + 0.05, alvo)
    assert s.estado == EstadoSalamandra.SALTO
    topo = s.rect.top
    for _ in range(200):
        s.atualizar(DT, [CHAO], alvo)
        topo = min(topo, s.rect.top)
        assert s.area.left <= s.rect.left and s.rect.right <= s.area.right
        assert s.rect.top >= s.area.top - 2
        if s.estado == EstadoSalamandra.EXPOSTA:
            break
    assert topo < s.area.bottom - s.rect.height - 40  # subiu de verdade
    assert s.estado == EstadoSalamandra.EXPOSTA
    assert s.rect.bottom == s.area.bottom  # pousou na superfície da lava


def test_salamandra_exposta_nao_machuca_mas_pode_ser_pisada_e_depois_se_esconde():
    s = salamandra()
    alvo = jogador(s.rect.centerx)
    for _ in range(600):  # roda até ela pousar cansada
        s.atualizar(DT, [CHAO], alvo)
        if s.estado == EstadoSalamandra.EXPOSTA:
            break
    assert s.estado == EstadoSalamandra.EXPOSTA
    assert not s.machuca(s.rect)  # cansada
    assert s.foi_pisado(s.rect.top - 4, 200, pygame.Rect(s.rect.x, s.rect.top - 40, 32, 44))
    rodar(s, s.cfg["tempo_exposta"] + 0.05, LONGE)
    assert s.estado == EstadoSalamandra.ESCONDIDA


def test_salamandra_no_ar_machuca_e_leva_golpe():
    s = salamandra()
    alvo = jogador(s.rect.centerx + 100)
    rodar(s, s.cfg["tempo_escondida"] + s.cfg["tempo_aviso"] + 0.2, alvo)
    assert s.estado == EstadoSalamandra.SALTO
    assert s.machuca(s.rect.copy())
    s.levar_golpe(1)
    assert s.derrotado


def test_salamandra_reiniciar_volta_para_a_lava():
    s = salamandra()
    rodar(s, 4, jogador(s.rect.centerx + 100))
    s.reiniciar()
    assert s.estado == EstadoSalamandra.ESCONDIDA and s.rect.bottom == s.area.bottom


# ---------- golem de magma ----------


def golem(x=800):
    return inimigos.criar("golem_magma", pygame.Rect(x, 900, 500, 100))


def test_golem_esquenta_avisa_e_depois_soca_na_frente():
    g = golem()
    alvo = jogador(g.rect.left - 60)  # à esquerda (ele olha para a esquerda)
    rodar(g, 0.1, alvo)
    assert g.estado == EstadoGolem.AVISO and g.avisando
    assert not g.machuca(pygame.Rect(g.punho()))  # o aviso ainda não machuca
    rodar(g, g.cfg["tempo_aviso"], alvo)
    assert g.estado == EstadoGolem.SOCO
    assert g.machuca(alvo)  # o punho no chão pega quem está à frente
    atras = jogador(g.rect.right + 30)
    assert not g.machuca(atras)
    rodar(g, g.cfg["tempo_soco"] + 0.05, LONGE)
    assert g.estado == EstadoGolem.DESCANSO
    rodar(g, g.cfg["tempo_descanso"] + 0.05, LONGE)
    assert g.estado == EstadoGolem.PATRULHA


def test_golem_esquenta_fica_mais_vermelho_durante_o_aviso():
    g = golem()
    alvo = jogador(g.rect.left - 60)
    rodar(g, 0.1, alvo)
    frio = g.cor_atual()
    rodar(g, g.cfg["tempo_aviso"] * 0.8, alvo)
    assert g.cor_atual()[0] > frio[0] and g.cor_atual()[1] > 0
    assert g.cor_atual() != g.cor


def test_golem_se_divide_em_dois_pequenos_ao_ser_derrotado():
    g = golem()
    g.derrotar()
    assert len(g.nascidos) == 2
    a, b = g.nascidos
    assert a.chave == b.chave == "golem_pequeno"
    assert a.olhando == -1 and b.olhando == 1  # cada um vai para um lado
    assert a.rect.width < g.rect.width
    assert a.cfg["velocidade"] > g.cfg["velocidade"]  # menores e mais rápidos
    g.derrotar()
    assert len(g.nascidos) == 2  # derrotar de novo não cria mais


def test_golem_pequeno_nao_soca_nem_se_divide():
    p = inimigos.criar("golem_pequeno", pygame.Rect(800, 900, 500, 100))
    rodar(p, 2, jogador(p.rect.left - 40))
    assert p.estado == EstadoGolem.PATRULHA  # nunca avisa
    p.derrotar()
    assert p.nascidos == []


def test_golem_derrotado_por_golpe_tambem_se_divide():
    g = golem()
    g.levar_golpe(1)
    assert len(g.nascidos) == 2


# ---------- morcego de brasa ----------


def morcego(x=800):
    return inimigos.criar("morcego_brasa", pygame.Rect(x, 700, 400, 300))


def test_morcego_zigue_zagueia_no_teto_dentro_do_territorio():
    m = morcego()
    for _ in range(400):
        m.atualizar(DT, [CHAO], LONGE)
        assert m.area.contains(m.rect)
        assert m.rect.top <= m.area.top + m.cfg["amplitude"] + 1
    assert m.estado == EstadoMorcego.ZIGUEZAGUE


def test_morcego_para_brilha_e_so_depois_mergulha_em_linha():
    m = morcego()
    rodar(m, m.cfg["descanso"] + 0.05, LONGE)  # o descanso do começo
    alvo = jogador(m.rect.centerx + 20)  # o jogador passa embaixo
    rodar(m, 0.05, alvo)
    assert m.estado == EstadoMorcego.AVISO and m.avisando
    parado = m.rect.center
    rodar(m, m.cfg["tempo_aviso"] / 2, alvo)
    assert m.rect.center == parado  # parado no ar, brilhando
    rodar(m, m.cfg["tempo_aviso"] / 2 + 0.05, alvo)
    assert m.estado == EstadoMorcego.MERGULHA
    antes = m.rect.centery
    rodar(m, 0.2, alvo)
    assert m.rect.centery > antes  # desce em direção ao jogador


def test_morcego_volta_ao_teto_depois_do_mergulho_e_espera_para_repetir():
    m = morcego()
    rodar(m, m.cfg["descanso"] + 0.05, LONGE)
    alvo = jogador(m.rect.centerx + 20)
    rodar(m, m.cfg["tempo_aviso"] + 3.0, alvo)
    assert m.estado in (EstadoMorcego.VOLTA, EstadoMorcego.ZIGUEZAGUE)
    rodar(m, 6.0, LONGE)
    assert m.estado == EstadoMorcego.ZIGUEZAGUE
    assert m.rect.top <= m.area.top + m.cfg["amplitude"] + 1
    assert m.descanso >= 0


def test_morcego_machuca_e_cai_com_um_golpe():
    m = morcego()
    assert m.machuca(m.rect.copy())
    m.levar_golpe(1)
    assert m.derrotado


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
    return CenaFase(jogo, Angel, "03_vulcao", fase=Fase.de_dados(base))


def test_cena_cria_os_inimigos_do_vulcao_a_partir_do_tiled():
    c = cena(
        inimigos=[
            ["salamandra", 800, 800, 360, 200],
            ["golem_magma", 1500, 900, 500, 100],
            ["morcego_brasa", 2200, 700, 400, 300],
        ]
    )
    assert [i.chave for i in c.inimigos] == ["salamandra", "golem_magma", "morcego_brasa"]


def test_cena_golem_pisado_vira_dois_pequenos_e_perder_a_vida_tira_os_pedacos():
    c = cena(inimigos=[["golem_magma", 1500, 900, 500, 100]])
    c.inimigos[0].levar_golpe(1)
    c.atualizar(DT, [])
    assert [i.chave for i in c.inimigos].count("golem_pequeno") == 2
    assert all(i.nascido for i in c.inimigos if i.chave == "golem_pequeno")
    c._perder_vida()
    assert [i.chave for i in c.inimigos] == ["golem_magma"]  # os pedaços somem
    assert c.inimigos[0].vivo  # e o grande volta inteiro


def test_inimigos_do_vulcao_desenham_em_todos_os_estados():
    tela = pygame.Surface((1600, 1200))

    class Cam:
        x = y = 0

        def na_tela(self, r):
            return r.copy()

    for tipo, area in (
        ("salamandra", pygame.Rect(800, 800, 360, 200)),
        ("golem_magma", pygame.Rect(800, 900, 500, 100)),
        ("morcego_brasa", pygame.Rect(800, 700, 400, 300)),
    ):
        e = inimigos.criar(tipo, area)
        alvo = jogador(e.rect.centerx - 60)
        for _ in range(420):
            e.atualizar(DT, [CHAO], alvo)
            e.desenhar(tela, Cam())
        e.derrotar()
        for _ in range(40):
            e.atualizar(DT, [CHAO], alvo)
            e.desenhar(tela, Cam())
