"""Rajadas de vento e a escolha de fase (Parte 21)."""

import pygame
import pytest

from jogo.cenario.vento import EstadoVento, Vento
from jogo.cenas import cena_escolha, cena_fase
from jogo.cenas.cena_escolha import CenaEscolha
from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.nucleo.save import Save
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.golpes import DisparoLuz
from jogo.projeteis import Projetil

DT = 1 / 60
CFG = config.carregar("cenario")["vento"]
CHAO = pygame.Rect(0, 1000, 4000, 80)
FAIXA = pygame.Rect(400, 700, 800, 300)


def rodar(vento, segundos):
    for _ in range(round(segundos * 60)):
        vento.atualizar(DT)


# ---------- o ritmo ----------


def test_parado_aviso_e_soprando_em_ritmo():
    v = Vento(FAIXA, "direita", CFG)
    assert v.estado == EstadoVento.PARADO
    rodar(v, CFG["parado"] - CFG["aviso"] + 0.05)
    assert v.estado == EstadoVento.AVISO  # as bandeiras já avisam
    rodar(v, CFG["aviso"])
    assert v.estado == EstadoVento.SOPRANDO
    rodar(v, CFG["soprando"])
    assert v.estado == EstadoVento.PARADO  # e recomeça


def test_atraso_espera_antes_da_primeira_rajada():
    v = Vento(FAIXA, "direita", CFG, atraso=1.0)
    rodar(v, CFG["parado"] + 0.1)
    assert v.estado != EstadoVento.SOPRANDO  # sem o atraso, já estaria soprando
    rodar(v, 1.0)
    assert v.estado == EstadoVento.SOPRANDO


def test_troca_muda_o_lado_a_cada_rajada():
    v = Vento(FAIXA, "direita", CFG, troca=True)
    assert v.lado == 1
    rodar(v, CFG["parado"] + CFG["soprando"] + 0.05)  # 2ª rajada
    assert v.lado == -1
    rodar(v, CFG["parado"] + CFG["soprando"])
    assert v.lado == 1


def test_direcao_errada_avisa():
    with pytest.raises(ValueError):
        Vento(FAIXA, "norte", CFG)


# ---------- o empurrão no personagem ----------


def soprando(direcao="direita"):
    v = Vento(FAIXA, direcao, CFG)
    rodar(v, CFG["parado"] + 0.05)
    assert v.estado == EstadoVento.SOPRANDO
    return v


def andar(p, v, segundos, **teclas):
    for _ in range(round(segundos * 60)):
        p.atualizar(DT, Comandos(**teclas), [CHAO], vento=v.empurrao(p.rect, p.no_chao))


def personagem(classe=Angel, x=600):
    p = classe.criar((x, CHAO.top - 48))
    for _ in range(5):
        p.atualizar(DT, Comandos(), [CHAO])
    return p


def test_parado_no_chao_firma_os_pes_e_no_ar_e_levado():
    """Parte 23: no chão, o vento só atrapalha quem anda (dá para esperar a rajada
    numa tábua estreita). No ar, ele leva."""
    v, p = soprando(), personagem()
    x = p.rect.x
    andar(p, v, 0.5)
    assert p.rect.x == x
    andar(p, v, 0.3, pulo_apertado=True, pulo_segurado=True)
    assert p.rect.x - x > CFG["forca_ar"] * 0.2


def test_contra_o_vento_anda_devagar_e_a_favor_rapido():
    contra, favor = personagem(), personagem()
    v = soprando("esquerda")
    x0, x1 = contra.rect.x, favor.rect.x
    andar(contra, v, 0.5, direita=True)
    andar(favor, v, 0.5, esquerda=True)
    assert 0 < contra.rect.x - x0 < (x1 - favor.rect.x) / 3


def test_no_ar_empurra_mais():
    v = soprando()
    assert v.empurrao(FAIXA, no_chao=False)[0] > v.empurrao(FAIXA, no_chao=True)[0]


def test_fora_da_faixa_ou_sem_soprar_nao_empurra():
    v = Vento(FAIXA, "direita", CFG)
    assert v.empurrao(FAIXA, True) == (0.0, 0.0)  # parado
    rodar(v, CFG["parado"] + 0.05)
    assert v.empurrao(pygame.Rect(0, 0, 10, 10), True) == (0.0, 0.0)  # fora


def test_sombra_do_dark_nao_e_levada_e_a_velocidade_quase_nao():
    v = soprando("esquerda")
    sombra = personagem(Dark)
    andar(sombra, v, 0.1, poder2_segurado=True)
    x = sombra.rect.x
    andar(sombra, v, 0.5, poder2_segurado=True)
    assert sombra.sombra and sombra.rect.x == x
    rapido, normal = personagem(Dark), personagem(Dark)
    x0, x1 = rapido.rect.x, normal.rect.x
    andar(rapido, v, 0.5, direita=True, poder1_segurado=True)
    andar(normal, v, 0.5, direita=True)
    assert rapido.rect.x - x0 > 3 * (normal.rect.x - x1)  # vence o vento


def test_corrente_de_ar_leva_para_cima():
    v = Vento(pygame.Rect(500, 400, 120, 600), "cima", CFG)
    p = personagem(x=540)
    y = p.rect.y
    andar(p, v, 0.5)
    assert p.rect.y < y - 60 and not p.no_chao


# ---------- projéteis e a luz da Angel ----------


def test_projetil_e_luz_sao_levados(monkeypatch):
    c = cena_com_vento(monkeypatch)
    for vento in c.ventos:
        rodar(vento, CFG["parado"] + 0.05)
    semente = Projetil((700, 900), (0, 0), (10, 10), (0, 0, 0))
    x = semente.rect.x
    c._soprar(semente, 0.5)
    assert semente.rect.x > x
    luz = DisparoLuz(
        config.carregar("poderes")["angel"]["ataque1"], pygame.Rect(600, 900, 32, 48), 1
    )
    x = luz.rect.x
    c._soprar(luz, 0.5)
    assert luz.rect.x > x


# ---------- na cena ----------


class JogoFalso:
    def __init__(self, save=None):
        self.cfg = config.carregar("jogo")
        self.save = save
        self.pedidos = []

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe, fase))

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo, fase))

    def ir_para_titulo(self):
        self.pedidos.append(("titulo",))


def cena_com_vento(monkeypatch, comandos=None):
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: comandos or Comandos())
    fase = Fase.de_dados(
        {
            "tamanho": [3000, 1080],
            "inicio": [600, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 3000, 80]],
            "ventos": [
                [400, 700, 800, 300, "direita"],
                [1500, 200, 100, 800, "cima", False, 0.0, True],
            ],
        }
    )
    return CenaFase(JogoFalso(), Angel, "01_floresta", fase=fase)


def test_na_cena_o_vento_empurra_volta_ao_perder_vida_e_desenha(monkeypatch):
    c = cena_com_vento(monkeypatch, Comandos(pulo_apertado=True, pulo_segurado=True))
    for _ in range(round((CFG["parado"] + 0.5) * 60)):
        c.atualizar(DT, [])
    assert c.personagem.rect.centerx > 620  # foi levado para a direita
    tela = pygame.Surface((960, 540))
    c.desenhar(tela)
    c.personagem.y = 3000.0  # caiu
    c.personagem._sincronizar_rect()
    c.atualizar(DT, [])
    assert all(v.tempo <= DT for v in c.ventos)  # o vento recomeça o ritmo


def test_fase_concluida_vai_para_a_escolha_ja_na_proxima_fase(monkeypatch):
    c = cena_com_vento(monkeypatch)
    c.estado = EstadoFase.CONCLUIDA
    for _ in range(130):
        c.atualizar(DT, [])
    assert c.jogo.pedidos[0] == ("escolha", Angel, "02_medieval")


# ---------- a escolha de fase ----------


@pytest.fixture
def mapas(tmp_path, monkeypatch):
    for nome in ("01_floresta", "02_medieval"):
        (tmp_path / f"{nome}.tmx").write_text("", encoding="utf-8")
    monkeypatch.setattr(cena_escolha, "PASTA_MAPAS", tmp_path)


def tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_medieval_so_libera_depois_da_floresta(mapas, tmp_path):
    save = Save(tmp_path / "save.json")
    assert CenaEscolha(JogoFalso(save)).fases == ["01_floresta"]
    save.registrar("01_floresta", "dark", {"orbes": 1, "secretos": 0, "tempo": 60, "mortes": 0})
    cena = CenaEscolha(JogoFalso(save))
    assert cena.fases == ["01_floresta", "02_medieval"]
    assert cena.fase == "02_medieval"  # abre na mais nova
    cena.atualizar(0, [tecla(pygame.K_UP), tecla(pygame.K_RETURN)])
    assert cena.jogo.pedidos == [("fase", Angel, "01_floresta")]


def test_escolha_desenha_o_nome_da_fase(mapas, tmp_path):
    cena = CenaEscolha(JogoFalso(Save(tmp_path / "s.json")))
    cena.desenhar(pygame.Surface((960, 540)))
    assert cena.nome_fase == "Floresta"
