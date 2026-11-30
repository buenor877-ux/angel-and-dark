"""Troca de telas: escolha de personagem e volta com Esc."""

import pygame

from jogo.cenas.cena_escolha import CenaEscolha
from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.inimigos.chefes import EstadoChefe
from jogo.nucleo import config
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark


class JogoFalso:
    """Faz o papel do Jogo e anota o que as cenas pediram."""

    def __init__(self):
        self.cfg = config.carregar("jogo")
        self.pedidos = []

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe))

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo))

    def sair(self):
        self.pedidos.append(("sair", None))

    def ir_para_titulo(self):
        self.pedidos.append(("titulo", None))


def tecla(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def test_escolha_comeca_na_angel_e_troca_com_as_setas():
    cena = CenaEscolha(JogoFalso())
    assert cena.personagem_escolhido is Angel
    cena.atualizar(0, [tecla(pygame.K_RIGHT)])
    assert cena.personagem_escolhido is Dark
    cena.atualizar(0, [tecla(pygame.K_RIGHT)])  # dá a volta
    assert cena.personagem_escolhido is Angel
    cena.atualizar(0, [tecla(pygame.K_a)])
    assert cena.personagem_escolhido is Dark


def test_enter_inicia_a_fase_com_o_escolhido():
    jogo = JogoFalso()
    cena = CenaEscolha(jogo)
    cena.atualizar(0, [tecla(pygame.K_d), tecla(pygame.K_RETURN)])
    assert jogo.pedidos == [("fase", Dark)]


def test_esc_na_escolha_volta_para_o_titulo():
    """Parte 18: a escolha não é mais a primeira tela; Esc volta ao título."""
    jogo = JogoFalso()
    CenaEscolha(jogo).atualizar(0, [tecla(pygame.K_ESCAPE)])
    assert jogo.pedidos == [("titulo", None)]


def test_esc_na_fase_pausa_e_trocar_volta_para_a_escolha():
    """Parte 19: Esc abre a pausa (antes voltava direto); lá dá para trocar de personagem."""
    jogo = JogoFalso()
    cena = CenaFase(jogo, Dark, "01_floresta")
    assert cena.personagem.nome == "Dark"
    cena.atualizar(1 / 60, [tecla(pygame.K_ESCAPE)])
    assert cena.pausa is not None and jogo.pedidos == []
    baixo = [tecla(pygame.K_DOWN)] * 3
    cena.atualizar(1 / 60, [*baixo, tecla(pygame.K_RETURN)])  # "Trocar de personagem"
    assert jogo.pedidos == [("escolha", Dark)]


def test_chegar_na_bandeira_conclui_e_volta_depois_de_2_segundos():
    jogo = JogoFalso()
    cena = CenaFase(jogo, Angel, "01_floresta")
    cena.chefe.estado = EstadoChefe.PURIFICADA  # a bandeira fica depois da Árvore Anciã
    cena.personagem.rect = cena.fase.chegada.copy()
    cena.personagem.x, cena.personagem.y = float(cena.fase.chegada.x), float(cena.fase.chegada.y)
    cena.atualizar(1 / 60, [])
    assert cena.estado == EstadoFase.CONCLUIDA
    assert jogo.pedidos == []
    for _ in range(130):  # pouco mais de 2 segundos
        cena.atualizar(1 / 60, [])
    assert jogo.pedidos[0] == ("escolha", Angel)


def test_fase_desenha_sem_erro():
    tela = pygame.Surface((960, 540))
    cena = CenaFase(JogoFalso(), Dark, "01_floresta")
    cena.desenhar(tela)
    cena.estado = EstadoFase.CONCLUIDA
    cena.desenhar(tela)


def test_personagem_comeca_de_pe_no_inicio_da_fase():
    cena = CenaFase(JogoFalso(), Angel, "01_floresta")
    for _ in range(30):
        cena.atualizar(1 / 60, [])
    assert cena.personagem.no_chao
    assert abs(cena.personagem.rect.bottom - cena.fase.inicio[1]) <= 4  # pousou logo abaixo
    assert cena.personagem.vida.vidas == 3


def test_escolha_desenha_sem_erro():
    tela = pygame.Surface((960, 540))
    CenaEscolha(JogoFalso()).desenhar(tela)


# ---------- Parte 18: título e escolha com os sprites ----------


def test_titulo_enter_vai_para_a_escolha_e_esc_sai():
    from jogo.cenas.cena_titulo import CenaTitulo

    jogo = JogoFalso()
    CenaTitulo(jogo).atualizar(0, [tecla(pygame.K_RETURN)])
    assert jogo.pedidos == [("escolha", None)]
    jogo = JogoFalso()
    CenaTitulo(jogo).atualizar(0, [tecla(pygame.K_ESCAPE)])
    assert jogo.pedidos == [("sair", None)]


def test_titulo_e_escolha_desenham_com_os_sprites_andando():
    from jogo.cenas.cena_titulo import CenaTitulo

    tela = pygame.Surface((960, 540))
    for cena in (CenaTitulo(JogoFalso()), CenaEscolha(JogoFalso())):
        x0 = cena.fundo.camera.x
        for _ in range(30):
            cena.atualizar(1 / 60, [])
            cena.desenhar(tela)
        assert cena.fundo.camera.x > x0  # o fundo anda sozinho


def test_na_escolha_o_escolhido_corre_e_o_outro_respira():
    cena = CenaEscolha(JogoFalso())
    angel, dark = cena.vitrines
    assert angel.quadro("correndo", 0.0) is not None
    assert (
        angel.quadro("correndo", 0.0).get_height()
        == 3 * angel.folha.quadro("correndo", 0).get_height()
    )
    assert dark.quadro("parado", 0.0, -1) is dark.quadro("parado", 0.01, -1)  # guardado


def test_o_jogo_abre_no_titulo():
    from jogo.cenas.cena_titulo import CenaTitulo
    from jogo.nucleo.jogo import Jogo

    assert isinstance(Jogo().cena, CenaTitulo)
