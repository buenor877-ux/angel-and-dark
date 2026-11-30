"""Árvore Anciã, o sub-chefe da Floresta (Parte 13)."""

import pygame
import pytest

from jogo.cenas import cena_fase
from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.fases.fase import Fase
from jogo.inimigos.chefes import ArvoreAncia, EstadoChefe
from jogo.inimigos.chefes.arvore_ancia import chao_embaixo
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark

DT = 1 / 60
CFG = config.carregar("chefes")["arvore_ancia"]
CHAO = pygame.Rect(0, 1000, 4000, 80)


def arvore():
    return ArvoreAncia(pygame.Rect(1500, 784, 144, 216), CFG)


def jogador(x):
    return pygame.Rect(x, CHAO.top - 48, 32, 48)


def rodar(a, segundos, alvo, solidos=(CHAO,)):
    for _ in range(round(segundos * 60)):
        a.atualizar(DT, list(solidos), alvo)


# ---------- vida e etapas ----------


def test_dormindo_nao_ataca_nem_leva_golpe():
    a = arvore()
    a.levar_golpe(5)
    rodar(a, 5, jogador(1200))
    assert a.vida == CFG["vida"] and not a.raizes and not a.disparos and not a.vivo


def test_golpe_desconta_o_dano_e_ela_pisca_um_instante():
    a = arvore()
    a.acordar()
    a.levar_golpe(2)
    a.levar_golpe(2)  # no mesmo instante: ainda está piscando
    assert a.vida == CFG["vida"] - 2
    rodar(a, CFG["tempo_invulneravel"] + 0.02, jogador(600))
    a.levar_golpe(3)
    assert a.vida == CFG["vida"] - 5


def test_com_metade_da_vida_entra_na_etapa_2():
    a = arvore()
    a.acordar()
    assert a.etapa == 1
    a.vida = CFG["vida"] // 2
    assert a.etapa == 2


def test_vida_zero_purifica_e_depois_fica_purificada():
    a = arvore()
    a.acordar()
    a.vida = 1
    a.levar_golpe(3)
    assert a.estado == EstadoChefe.PURIFICANDO and a.vida == 0 and not a.vivo
    assert not a.machuca(a.tronco)  # purificando, não machuca mais
    rodar(a, CFG["tempo_purificacao"] + 0.05, jogador(600))
    assert a.purificada


# ---------- raízes ----------


def primeira_raiz(a, alvo):
    for _ in range(600):
        a.atualizar(DT, [CHAO], alvo)
        if a.raizes:
            return a.raizes[0]
    raise AssertionError("nenhuma raiz saiu")


def test_raiz_avisa_antes_e_sai_embaixo_do_jogador():
    a = arvore()
    a.acordar()
    alvo = jogador(600)
    raiz = primeira_raiz(a, alvo)
    assert raiz.x == alvo.centerx and raiz.base == CHAO.top
    assert not a.perigos() and a.tremor > 0  # aviso: o chão treme, ainda não machuca
    rodar(a, CFG["raiz"]["aviso"][0] + CFG["raiz"]["subida"] / 2, alvo)
    (perigo,) = a.perigos()
    assert perigo.colliderect(alvo)  # quem ficou parado leva
    rodar(a, CFG["raiz"]["subida"] + CFG["raiz"]["duracao"] + 0.2, alvo)
    assert not a.raizes  # voltou para o chão


def test_raiz_sai_do_chao_que_esta_embaixo_mesmo_num_degrau():
    degrau = pygame.Rect(500, 928, 108, 72)
    assert chao_embaixo(550, 928, [CHAO, degrau]) == 928
    assert chao_embaixo(700, 1000, [CHAO, degrau]) == 1000


def test_na_etapa_2_saem_2_raizes_a_segunda_para_longe_da_arvore():
    a = arvore()
    a.acordar()
    a.vida = CFG["vida"] // 2
    alvo = jogador(600)  # à esquerda da árvore
    primeira_raiz(a, alvo)
    xs = sorted(r.x for r in a.raizes)
    assert len(xs) == 2
    assert xs[0] == alvo.centerx - CFG["raiz"]["distancia_segunda"]  # do lado de fora


# ---------- frutos ----------


def frutos(a, alvo):
    for _ in range(900):
        a.atualizar(DT, [CHAO], alvo)
        if a.disparos:
            return list(a.disparos)
    raise AssertionError("nenhum fruto")


def onde_cai(fruto, chao_y):
    for _ in range(600):
        fruto.atualizar(DT, [])
        if fruto.rect.bottom >= chao_y and fruto.vel_y > 0:
            break
    return fruto.rect.centerx


def test_fruto_cai_em_arco_em_cima_do_jogador():
    a = arvore()
    a.acordar()
    alvo = jogador(700)
    (fruto,) = frutos(a, alvo)
    assert fruto.vel_y < 0 and fruto.gravidade > 0  # sobe e cai: arco
    assert abs(onde_cai(fruto, alvo.bottom) - alvo.centerx) < 30


def test_na_etapa_2_sao_3_frutos_em_leque():
    a = arvore()
    a.acordar()
    a.vida = CFG["vida"] // 2
    alvo = jogador(700)
    lista = frutos(a, alvo)
    assert len(lista) == 3
    quedas = sorted(onde_cai(f, alvo.bottom) for f in lista)
    assert quedas[0] < alvo.centerx < quedas[2]


def test_ela_alterna_raiz_e_fruto():
    a = arvore()
    a.acordar()
    alvo = jogador(700)
    ordem = []
    for _ in range(60 * 12):
        antes = (len(a.raizes) > 0, a.balanco is not None)
        a.atualizar(DT, [CHAO], alvo)
        if a.raizes and not antes[0]:
            ordem.append("raiz")
        if a.balanco is not None and not antes[1]:
            ordem.append("fruto")
        a.disparos.clear()
    assert ordem[:4] == ["raiz", "fruto", "raiz", "fruto"]


# ---------- na cena: arena, bandeira e perder a vida ----------


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")
        self.pedidos = []

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo))

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe))


def fase_com_arena():
    return Fase.de_dados(
        {
            "tamanho": [3000, 1080],
            "inicio": [100, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 3000, 80]],
            "checkpoints": [[1900, 964, 36, 36]],
            "chefe": ["arvore_ancia", [2700, 784, 144, 216], [2000, 0, 1000, 1080]],
        }
    )


def cena(classe=Angel, x=2100):
    c = CenaFase(JogoFalso(), classe, "teste", fase=fase_com_arena())
    c._colocar_personagem((x, 1000))
    return c


@pytest.fixture
def teclas(monkeypatch):
    atual = {"c": Comandos()}
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: atual["c"])
    return atual


def test_entrar_na_arena_acorda_a_arvore_e_fecha_a_saida(teclas):
    c = cena(x=1700)
    c.atualizar(DT, [])
    assert c.chefe.estado == EstadoChefe.DORMINDO and c.parede_da_arena is None
    c._colocar_personagem((2100, 1000))
    c.atualizar(DT, [])
    assert c.chefe.vivo and c.parede_da_arena is not None
    teclas["c"] = Comandos(esquerda=True)
    for _ in range(120):
        c.atualizar(DT, [])
        c.personagem.vida.tempo_invulneravel = 9  # aqui só importa a parede
    assert c.personagem.rect.left >= c.fase.chefe.arena.left - 2  # não sai da arena


def test_bandeira_so_vale_depois_de_purificar(teclas):
    c = cena()
    c.atualizar(DT, [])
    p = c.personagem
    p.x, p.y = float(c.fase.chegada.x), float(c.fase.chegada.y)
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert c.estado == EstadoFase.JOGANDO  # a árvore ainda está corrompida
    c.chefe.estado = EstadoChefe.PURIFICADA
    p.x, p.y = float(c.fase.chegada.x), float(c.fase.chegada.y)
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert c.estado == EstadoFase.CONCLUIDA


def test_perder_a_vida_na_luta_reinicia_a_arvore_e_abre_a_arena(teclas):
    c = cena()
    c.atualizar(DT, [])
    c.chefe.levar_golpe(5)
    p = c.personagem
    p.y = 2000.0  # caiu
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert p.vida.vidas == 2
    assert c.chefe.vida == CFG["vida"] and c.chefe.estado == EstadoChefe.DORMINDO
    assert c.parede_da_arena is None
    assert abs(p.rect.centerx - c.fase.checkpoints[0].pes[0]) < 40  # volta antes da arena


def test_encostar_no_tronco_e_nas_raizes_machuca(teclas):
    c = cena(x=2700 + 72)
    c.atualizar(DT, [])
    assert c.personagem.vida.coracoes < 3


def test_purificacao_mostra_a_mensagem_e_abre_a_arena(teclas):
    c = cena()
    c.atualizar(DT, [])
    c.chefe.vida = 1
    c.chefe.levar_golpe(1)
    tela = pygame.Surface((960, 540))
    c.desenhar(tela)
    assert c.parede_da_arena is None  # já abriu: a luta acabou
    for _ in range(round(CFG["tempo_purificacao"] * 60) + 5):
        c.atualizar(DT, [])
        c.desenhar(tela)
    assert c.chefe.purificada


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_da_para_vencer_com_os_dois_so_com_os_ataques(classe, teclas):
    """A regra do jogo: vencível com qualquer um. Parado a 250 px, sem tomar dano
    (aqui só se mede o ataque), virado para a árvore e atacando sempre que pode."""
    c = cena(classe, x=2450)
    c.atualizar(DT, [])
    p = c.personagem
    teclas["c"] = Comandos(direita=True)
    c.atualizar(DT, [])
    segundos = 0.0
    while not c.chefe.purificada and segundos < 120:
        p.vida.tempo_invulneravel = 9
        p.x = 2450.0 - 16
        p._sincronizar_rect()
        teclas["c"] = Comandos(ataque1=True, ataque2=True)
        c.atualizar(DT, [])
        segundos += DT
    assert c.chefe.purificada, f"{classe.nome}: a árvore ainda tem {c.chefe.vida} de vida"
    print(f"{classe.nome} purificou em {segundos:.0f} s")  # aparece com pytest -s


def test_desenha_em_todos_os_estados():
    tela = pygame.Surface((960, 1200))

    class Cam:
        x = y = 0

        @staticmethod
        def na_tela(r):
            return r.copy()

    a = arvore()
    a.desenhar(tela, Cam, 0)
    a.acordar()
    alvo = jogador(1300)
    for i in range(60 * 8):
        a.atualizar(DT, [CHAO], alvo)
        if i % 10 == 0:
            a.desenhar(tela, Cam, i * DT)
    a.vida = 1
    a.tempo_invulneravel = 0
    a.levar_golpe(1)
    for i in range(200):
        a.atualizar(DT, [CHAO], alvo)
        a.desenhar(tela, Cam, i * DT)
    assert a.purificada


def test_na_luta_a_camera_mostra_a_arena_inteira(teclas):
    c = cena(x=2100)
    for _ in range(120):
        c.atualizar(DT, [])
        c.personagem.vida.tempo_invulneravel = 9
    arena = c.fase.chefe.arena
    visivel = pygame.Rect(round(c.camera.x), 0, c.camera.largura, 1)
    centro_arena = pygame.Rect(arena.centerx - 300, 0, 600, 1)
    assert visivel.contains(centro_arena)
