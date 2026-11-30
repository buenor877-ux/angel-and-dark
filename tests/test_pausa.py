"""Menu de pausa (Parte 19)."""

import pygame
import pytest

from jogo.cenas import cena_fase
from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.interface.pausa import MenuPausa, Pedido
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.nucleo.som import som
from jogo.personagens.angel import Angel

DT = 1 / 60


def tecla(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")
        self.pedidos = []

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe))

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo))

    def ir_para_titulo(self):
        self.pedidos.append(("titulo", None))


@pytest.fixture(autouse=True)
def volumes_de_volta():
    antes = (som.volume_musica, som.volume_efeitos)
    yield
    som.definir_volumes(*antes)


@pytest.fixture
def cena(monkeypatch):
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: Comandos(direita=True))
    c = CenaFase(JogoFalso(), Angel, "01_floresta")
    for _ in range(20):
        c.atualizar(DT, [])
    return c


@pytest.mark.parametrize("key", [pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN])
def test_esc_p_ou_enter_pausam_e_nada_se_mexe(cena, key):
    cena.atualizar(DT, [tecla(key)])
    assert cena.pausa is not None
    x, tempo = cena.personagem.x, cena.tempo
    inimigos = [i.rect.copy() for i in cena.inimigos]
    for _ in range(60):  # 1 s segurando "direita": com a pausa, nada anda
        cena.atualizar(DT, [])
    assert cena.personagem.x == x and cena.tempo == tempo
    assert [i.rect for i in cena.inimigos] == inimigos


def test_esc_de_novo_continua_e_o_jogo_volta_a_andar(cena):
    cena.atualizar(DT, [tecla(pygame.K_ESCAPE)])
    cena.atualizar(DT, [tecla(pygame.K_ESCAPE)])
    assert cena.pausa is None
    x = cena.personagem.x
    cena.atualizar(DT, [])
    assert cena.personagem.x > x


def test_enter_em_continuar_tambem_fecha(cena):
    cena.atualizar(DT, [tecla(pygame.K_p)])
    cena.atualizar(DT, [tecla(pygame.K_RETURN)])
    assert cena.pausa is None


def test_voltar_ao_titulo(cena):
    cena.atualizar(DT, [tecla(pygame.K_ESCAPE)])
    cena.atualizar(DT, [tecla(pygame.K_UP), tecla(pygame.K_RETURN)])  # a última opção
    assert cena.jogo.pedidos == [("titulo", None)]


def test_setas_mudam_os_volumes_de_10_em_10_e_param_nos_limites():
    menu = MenuPausa({k: tuple(v) for k, v in config.carregar("jogo")["cores"].items()})
    som.definir_volumes(0.5, 0.5)
    menu.atualizar([tecla(pygame.K_DOWN), tecla(pygame.K_RIGHT)])  # música +10%
    assert som.volume_musica == pytest.approx(0.6)
    menu.atualizar([tecla(pygame.K_DOWN)] + [tecla(pygame.K_LEFT)] * 8)  # efeitos até 0
    assert som.volume_efeitos == 0.0
    assert menu.atualizar([tecla(pygame.K_RETURN)]) is None  # Enter no volume não fecha


def test_nao_pausa_depois_da_fase_acabar(cena):
    cena.estado = EstadoFase.CONCLUIDA
    cena.atualizar(DT, [tecla(pygame.K_ESCAPE)])
    assert cena.pausa is None


def test_pausa_desenha_por_cima_da_fase(cena):
    tela = pygame.Surface((960, 540))
    cena.desenhar(tela)
    sem_pausa = tela.get_at((480, 270))
    cena.atualizar(DT, [tecla(pygame.K_ESCAPE)])
    cena.desenhar(tela)
    assert tela.get_at((480, 270)) != sem_pausa
    assert Pedido.CONTINUAR.value == "continuar"
