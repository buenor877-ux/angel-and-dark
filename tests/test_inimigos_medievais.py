"""Inimigos da Fase 2, Medieval: cavaleiro com escudo, arqueiro e gárgula (Parte 22)."""

import pygame

from jogo import inimigos
from jogo.inimigos.arqueiro import EstadoArqueiro
from jogo.inimigos.cavaleiro import EstadoCavaleiro
from jogo.inimigos.gargula import EstadoGargula
from jogo.nucleo import config
from jogo.personagens.habilidades.golpes import DisparoLuz, EsferaNegra

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 4000, 80)
LONGE = pygame.Rect(-9999, -9999, 32, 48)
PODERES = config.carregar("poderes")


def jogador(x, y=None):
    return pygame.Rect(x, (CHAO.top if y is None else y) - 48, 32, 48)


def rodar(inimigo, segundos, alvo=LONGE):
    for _ in range(round(segundos * 60)):
        inimigo.atualizar(DT, [CHAO], alvo)


def luz_de(x, direcao, alvo):
    """Uma luz da Angel saindo de `x` na direção `direcao` e voando até acertar."""
    golpe = DisparoLuz(PODERES["angel"]["ataque1"], pygame.Rect(x, CHAO.top - 48, 32, 48), direcao)
    for _ in range(90):
        if not golpe.ativo:
            break
        golpe.atualizar(DT, [CHAO], [alvo], [])
    return golpe


# ---------- cavaleiro ----------


def cavaleiro(x=800):
    c = inimigos.criar("cavaleiro", pygame.Rect(x - 200, CHAO.top - 46, 400, 46))
    rodar(c, 0.1)
    c.sons.clear()
    return c


def test_cavaleiro_avisa_golpeia_e_abre_o_escudo():
    c = cavaleiro()
    c.olhando = -1
    alvo = jogador(c.rect.left - 90)
    rodar(c, DT, alvo)
    assert c.estado == EstadoCavaleiro.PREPARA and c.avisando and "inimigos/espada" in c.sons
    assert not c.machuca(alvo)  # o aviso não machuca
    rodar(c, c.cfg["tempo_aviso"], alvo)
    assert c.estado == EstadoCavaleiro.GOLPE and c.espada is not None
    perto = jogador(c.rect.left - 30)
    assert c.machuca(perto)  # a espada alcança quem está na frente
    rodar(c, c.cfg["tempo_golpe"] + 0.02, alvo)
    assert c.estado == EstadoCavaleiro.ABERTO and not c.escudo_erguido
    rodar(c, c.cfg["tempo_aberto"] + 0.05)
    assert c.estado == EstadoCavaleiro.PATRULHA


def test_de_frente_o_escudo_bloqueia_e_pelas_costas_pega():
    c = cavaleiro()
    c.olhando = -1  # olhando para a esquerda
    luz_de(c.rect.left - 300, 1, c)  # vem da esquerda: de frente
    assert c.vivo and "inimigos/escudo" in c.sons and c.tempo_bloqueio > 0
    luz_de(c.rect.right + 200, -1, c)  # vem da direita: pelas costas
    assert not c.vivo


def test_com_o_escudo_abaixado_pega_de_frente():
    c = cavaleiro()
    c.olhando = -1
    c.estado = EstadoCavaleiro.ABERTO
    c.cronometro = 1.0
    luz_de(c.rect.left - 300, 1, c)
    assert not c.vivo


def test_pisao_e_buraco_negro_vencem_o_escudo():
    c = cavaleiro()
    pes_antes = c.rect.top - 2
    pisando = pygame.Rect(c.rect.x, c.rect.top - 44, 32, 48)
    assert c.foi_pisado(pes_antes, 300, pisando)
    c2 = cavaleiro()
    c2.olhando = -1
    esfera = EsferaNegra(
        PODERES["dark"]["ataque2"], pygame.Rect(c2.rect.left - 120, CHAO.top - 48, 32, 48), 1
    )
    for _ in range(120):
        if not esfera.ativo:
            break
        esfera.atualizar(DT, [CHAO], [c2], [])
    assert not c2.vivo


# ---------- arqueiro ----------


def arqueiro(x=900):
    a = inimigos.criar("arqueiro", pygame.Rect(x - 20, CHAO.top - 44, 40, 44))
    rodar(a, 0.1)
    return a


def test_arqueiro_so_atira_com_o_jogador_perto_e_sempre_avisa():
    a = arqueiro()
    rodar(a, 5, LONGE)
    assert not a.disparos
    alvo = jogador(600)
    for _ in range(600):
        a.atualizar(DT, [CHAO], alvo)
        if a.estado == EstadoArqueiro.MIRA:
            break
    assert a.avisando and not a.disparos  # puxando o arco: ainda sem flecha
    assert a.olhando == -1  # virou para o jogador
    rodar(a, a.cfg["tempo_aviso"] + 0.05, alvo)
    assert len(a.disparos) == 1 and a.disparos[0].imagem is not None


def test_flecha_em_arco_cai_perto_do_jogador():
    a = arqueiro()
    alvo = jogador(500)
    a.olhando = -1
    a.atirar(alvo)
    flecha = a.disparos[0]
    assert flecha.vel_y < 0 and flecha.gravidade > 0  # sobe e cai
    for _ in range(300):
        flecha.atualizar(DT, [])
        if flecha.rect.centery >= alvo.centery and flecha.vel_y > 0:
            break
    assert abs(flecha.rect.centerx - alvo.centerx) < 40


# ---------- gárgula ----------


def gargula():
    g = inimigos.criar("gargula", pygame.Rect(700, 700, 400, 300))
    rodar(g, 0.1)
    return g


def test_gargula_dorme_acorda_mergulha_e_volta():
    g = gargula()
    casa = g.rect.topleft
    assert g.estado == EstadoGargula.DORME and not g.machuca(g.rect)
    alvo = jogador(900)  # embaixo dela, dentro do território
    rodar(g, DT, alvo)
    assert g.estado == EstadoGargula.ACORDA and g.avisando
    rodar(g, g.cfg["tempo_aviso"] + 0.05, alvo)
    assert g.estado == EstadoGargula.MERGULHA
    alvo_antes = alvo.center
    for _ in range(200):
        g.atualizar(DT, [CHAO], LONGE)  # o jogador saiu: ela segue para onde ele ESTAVA
        if g.estado != EstadoGargula.MERGULHA:
            break
    assert g.estado == EstadoGargula.VOLTA
    assert abs(g.rect.centerx - alvo_antes[0]) < 40
    rodar(g, 6)
    assert g.estado == EstadoGargula.DORME and g.rect.topleft == casa


def test_gargula_dormindo_e_de_pedra_e_voltando_pode_ser_acertada():
    g = gargula()
    g.levar_golpe(1, direcao=1)
    assert g.vivo and "inimigos/escudo" in g.sons
    g.estado = EstadoGargula.VOLTA
    g.levar_golpe(1, direcao=1)
    assert not g.vivo


def test_gargula_nao_acorda_com_o_jogador_fora_do_territorio():
    g = gargula()
    rodar(g, 1, jogador(200))
    assert g.estado == EstadoGargula.DORME


# ---------- desenho ----------


def test_todos_desenham_em_todos_os_estados():
    tela = pygame.Surface((960, 540))

    class Cam:
        x = y = 0

        @staticmethod
        def na_tela(r):
            return r.move(-400, -700)

    c, a, g = cavaleiro(), arqueiro(), gargula()
    for estado in EstadoCavaleiro:
        c.estado = estado
        c.desenhar(tela, Cam)
    c.tempo_bloqueio = 0.1
    c.desenhar(tela, Cam)
    for estado in EstadoArqueiro:
        a.estado = estado
        a.desenhar(tela, Cam)
    for estado in EstadoGargula:
        g.estado = estado
        g.desenhar(tela, Cam)
    for i in (c, a, g):
        i.levar_golpe(1, tostar=True)
        while not i.sumiu:
            i.atualizar(DT, [CHAO], LONGE)
            i.desenhar(tela, Cam)


# ---------- sprites (Parte 25) ----------


class CameraFalsa:
    x = y = 0

    def na_tela(self, r):
        return r.copy()


def test_inimigos_medievais_tem_sprite_e_desenham_em_todos_os_estados():
    tela = pygame.Surface((400, 400))
    estados = {
        "cavaleiro": list(EstadoCavaleiro),
        "arqueiro": list(EstadoArqueiro),
        "gargula": list(EstadoGargula),
    }
    for tipo, lista in estados.items():
        for estado in lista:
            ini = inimigos.criar(tipo, pygame.Rect(0, 300, 400, 80))
            assert ini.folha is not None, tipo
            ini.estado = estado
            ini.cronometro = 0.3
            ini.tempo_animacao = 0.7
            anim, i = ini.animacao()
            assert ini.folha.tem(anim), (tipo, estado)
            ini.desenhar(tela, CameraFalsa())  # a gárgula acordando pisca: precisa de cor_aviso


def test_flecha_do_arqueiro_usa_o_sprite_e_vira_para_o_lado_do_tiro():
    arq = inimigos.criar("arqueiro", pygame.Rect(0, 300, 400, 80))
    arq.atirar(jogador(arq.rect.centerx + 300))
    para_direita = arq.disparos[-1].imagem
    arq.atirar(jogador(arq.rect.centerx - 300))
    para_esquerda = arq.disparos[-1].imagem
    assert para_direita.get_size() == arq.folha.quadro("flecha", 0, 1).get_size()
    assert pygame.image.tobytes(para_direita, "RGB") != pygame.image.tobytes(para_esquerda, "RGB")
