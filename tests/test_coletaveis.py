"""Orbes e secretos: coleta, contador, 100 = 1 vida, secretos achados e o que acontece ao morrer."""

import pygame
import pytest

from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.coletaveis.efeitos import Aviso, Estalo
from jogo.coletaveis.itens import desenhar_orbe
from jogo.coletaveis.placar import Placar
from jogo.fases.carregador_fases import espalhar
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.personagens.angel import Angel

DT = 1 / 60


# ---------- o placar, sozinho ----------


def test_cada_orbe_soma_1_no_contador():
    placar = Placar(100, total_orbes=100)
    for _ in range(37):
        assert not placar.pegar_orbe()
    assert placar.orbes == placar.orbes_na_fase == 37


def test_100_orbes_dao_1_vida_e_o_contador_volta_a_0():
    placar = Placar(100)
    ganhou = [placar.pegar_orbe() for _ in range(100)]
    assert ganhou.count(True) == 1 and ganhou[-1]  # só na centésima
    assert placar.orbes == 0
    assert placar.orbes_na_fase == 100  # o total da fase continua contando


def test_250_orbes_dao_2_vidas_e_sobram_50():
    placar = Placar(100)
    vidas = sum(placar.pegar_orbe() for _ in range(250))
    assert (vidas, placar.orbes) == (2, 50)


def test_secretos_contam_e_aparecem_no_resumo():
    placar = Placar(100, total_orbes=100, total_secretos=3)
    placar.pegar_secreto()
    for _ in range(64):
        placar.pegar_orbe()
    assert placar.secretos == 1
    assert placar.resumo == "Orbes 64/100    Secretos 1/3"


# ---------- espalhar orbes numa linha do Tiled ----------


def test_espalhar_numa_reta_inclui_as_duas_pontas():
    assert espalhar([(0, 0), (100, 0)], 5) == [(0, 0), (25, 0), (50, 0), (75, 0), (100, 0)]


def test_espalhar_num_arco_poe_a_do_meio_no_pico():
    arco = espalhar([(0, 50), (40, 20), (80, 50)], 3)
    assert arco == [(0, 50), (40, 20), (80, 50)]


def test_espalhar_uma_so():
    assert espalhar([(10, 20), (90, 20)], 1) == [(10, 20)]


# ---------- leve na web ----------


def test_orbe_sem_transparencia_por_pixel_e_maior_que_o_polen():
    cfg = config.carregar("coletaveis")["orbe"]
    img = desenhar_orbe(cfg)
    assert not (img.get_flags() & pygame.SRCALPHA)
    assert img.get_colorkey() is not None
    polen = next(
        c
        for c in config.carregar("fases")["01_floresta"]["fundo"]["camadas"]
        if c["nome"] == "pólen"
    )
    assert img.get_width() >= 4 * polen["tamanho"]  # não dá para confundir orbe com pólen


# ---------- na cena ----------


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")
        self.pedidos = []

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo))

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe))


def fase_com_itens():
    """Chão comprido, 3 orbes no caminho, 1 secreto, 1 checkpoint (x 1500) e a chegada."""
    return Fase.de_dados(
        {
            "tamanho": [3000, 1080],
            "inicio": [100, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 3000, 80]],
            "checkpoints": [[1500, 964, 36, 36]],
            "orbes": [[400, 976], [440, 976], [1800, 976]],
            "secretos": [[600, 958, 36, 36]],
        }
    )


def cena():
    c = CenaFase(JogoFalso(), Angel, "teste", fase=fase_com_itens())
    rodar(c, 10)  # pousa no chão
    return c


def mover(c, x):
    p = c.personagem
    p.x = float(x)
    p._sincronizar_rect()


def rodar(c, quadros):
    for _ in range(quadros):
        c.atualizar(DT, [])


def cair_no_buraco(c):
    c.personagem.y = 2000.0
    c.personagem._sincronizar_rect()
    rodar(c, 1)


def test_encostar_na_orbe_pega_e_mostra_o_estalo():
    c = cena()
    assert c.placar.orbes == 0
    mover(c, 400 - 16)
    rodar(c, 1)
    assert c.orbes[0].coletado
    assert c.placar.orbes == 1
    assert any(isinstance(e, Estalo) for e in c.efeitos)
    rodar(c, 30)  # o estalo dura 0,3 s e some
    assert not c.efeitos


def test_orbe_pega_nao_conta_de_novo():
    c = cena()
    mover(c, 400 - 16)
    rodar(c, 20)  # fica parado em cima dela
    assert c.placar.orbes == 1


def test_centesima_orbe_da_vida_extra_na_cena():
    c = cena()
    c.placar.orbes = 99
    vidas = c.personagem.vida.vidas
    mover(c, 400 - 16)
    rodar(c, 1)
    assert c.personagem.vida.vidas == vidas + 1
    assert c.placar.orbes == 0
    assert any(isinstance(e, Aviso) for e in c.efeitos)  # "+1 VIDA!"


def test_achar_o_secreto():
    c = cena()
    mover(c, 600)
    rodar(c, 1)
    assert c.secretos[0].coletado
    assert (c.placar.secretos, c.placar.total_secretos) == (1, 1)
    assert any(isinstance(e, Aviso) for e in c.efeitos)  # "Secreto 1/1!"


def test_morrer_nao_devolve_orbes_nem_secretos():
    c = cena()
    mover(c, 400 - 16)
    rodar(c, 1)
    mover(c, 600)
    rodar(c, 1)
    cair_no_buraco(c)
    assert c.personagem.vida.vidas == 2  # perdeu a vida...
    assert c.placar.orbes == 1 and c.placar.secretos == 1  # ...mas não o que pegou
    assert c.orbes[0].coletado and c.secretos[0].coletado  # e eles não reaparecem
    assert not c.orbes[1].coletado  # a que não foi pega continua lá


def test_voltar_ao_checkpoint_mantem_o_que_foi_pego_depois_dele():
    c = cena()
    mover(c, 1800 - 16)  # passa do checkpoint e pega a orbe de depois dele
    rodar(c, 1)
    cair_no_buraco(c)
    assert abs(c.personagem.rect.centerx - c.fase.checkpoints[0].pes[0]) < 5
    assert c.orbes[2].coletado and c.placar.orbes == 1


def test_game_over_recomeca_a_fase_com_tudo_de_volta():
    c = cena()
    mover(c, 400 - 16)
    rodar(c, 1)
    for _ in range(3):
        cair_no_buraco(c)
    assert c.estado == EstadoFase.FIM_DE_JOGO
    rodar(c, 130)
    assert c.jogo.pedidos == [("fase", Angel)]  # o Jogo cria uma cena nova...
    nova = CenaFase(c.jogo, Angel, "teste", fase=fase_com_itens())
    assert nova.placar.orbes == 0 and nova.placar.secretos == 0  # ...que começa zerada
    assert not any(o.coletado for o in nova.orbes)


def test_tela_de_fase_concluida_mostra_o_resumo():
    c = cena()
    mover(c, 400 - 16)
    rodar(c, 1)
    mover(c, 2900)
    rodar(c, 1)
    assert c.estado == EstadoFase.CONCLUIDA
    assert c.placar.resumo == "Orbes 1/3    Secretos 0/1"
    c.desenhar(pygame.Surface((960, 540)))


@pytest.fixture(scope="module")
def cena_floresta():
    return CenaFase(JogoFalso(), Angel, "01_floresta")


def test_floresta_cria_as_orbes_e_os_secretos_e_desenha(cena_floresta):
    c = cena_floresta
    assert len(c.orbes) == 100 and len(c.secretos) == 3
    assert [s.numero for s in c.secretos] == [1, 2, 3]
    tela = pygame.Surface((960, 540))
    for x in (0, 2000, 4000):  # desenha em 3 pontos da fase, com brilho e efeitos
        c.camera.x = x
        c.tempo = 0.05
        c.efeitos.append(Estalo((x + 300, 900), c.cfg_coletaveis["secreto"]["efeito"]))
        c.desenhar(tela)
