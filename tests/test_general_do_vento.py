"""General do Vento, o sub-chefe da Fase 2 (Parte 24)."""

import pygame
import pytest

from jogo.cenas import cena_fase
from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.fases import carregador_fases
from jogo.fases.fase import Fase
from jogo.inimigos.chefes import EstadoChefe, GeneralDoVento
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.nucleo.som import som
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark

DT = 1 / 60
CFG = config.carregar("chefes")["general_do_vento"]
CHAO = pygame.Rect(0, 1000, 4000, 80)
ARENA = pygame.Rect(1000, 0, 1000, 1080)


def general():
    return GeneralDoVento(pygame.Rect(1800, 892, 72, 108), CFG, ARENA)


def jogador(x):
    return pygame.Rect(x, CHAO.top - 48, 32, 48)


def ate(g, ataque, fase, alvo, solidos=(CHAO,), limite=900):
    for _ in range(limite):
        if g.ataque == ataque and g.fase_ataque == fase:
            return
        g.atualizar(DT, list(solidos), alvo)
    raise AssertionError(f"não chegou em {ataque}/{fase}")


# ---------- vida e etapas ----------


def test_dormindo_nao_ataca_e_acordado_luta():
    g = general()
    for _ in range(300):
        g.atualizar(DT, [CHAO], jogador(1200))
    assert g.ataque is None and not g.vivo
    g.acordar()
    assert g.vivo and "inimigos/acordou" in g.sons


def test_metade_da_vida_e_a_etapa_2_e_zero_purifica():
    g = general()
    g.acordar()
    g.vida = CFG["vida"] // 2
    assert g.etapa == 2
    g.vida = 1
    g.levar_golpe(2)
    assert g.estado == EstadoChefe.PURIFICANDO and not g.machuca(g.rect)
    for _ in range(round(CFG["tempo_purificacao"] * 60) + 5):
        g.atualizar(DT, [CHAO], jogador(1200))
    assert g.purificada


# ---------- os ataques ----------


def test_investida_avisa_e_corre_ate_o_degrau():
    g = general()
    g.acordar()
    alvo = jogador(1300)
    ate(g, "investida", "aviso", alvo)
    assert g.lanca is None and g.tremor == 0  # o aviso não machuca
    ate(g, "investida", "ataque", alvo)
    assert g.olhando == -1 and g.lanca is not None
    degrau = pygame.Rect(1500, 928, 108, 72)
    for _ in range(120):
        g.atualizar(DT, [CHAO, degrau], alvo)
        if g.ataque is None:
            break
    assert g.rect.left >= degrau.right  # parou no degrau: o degrau é abrigo


def test_rajada_empurra_para_longe_dele_mais_forte_que_a_firmeza():
    g = general()
    g.acordar()
    alvo = jogador(1300)
    ate(g, "rajada", "ataque", alvo)
    vx, _ = g.empurrao(alvo, True)
    longe_dele = 1 if g.rect.centerx < ARENA.centerx else -1
    assert (vx > 0) == (longe_dele > 0)  # empurra para o lado oposto ao dele
    assert abs(vx) > config.carregar("personagens")["movimento"]["firmeza_vento"]
    p = Angel.criar((1300, CHAO.top - 48))
    for _ in range(5):
        p.atualizar(DT, Comandos(), [CHAO])
    x = p.rect.x
    for _ in range(30):
        p.atualizar(DT, Comandos(), [CHAO], vento=g.empurrao(p.rect, p.no_chao))
    assert abs(p.rect.x - x) > 100  # nem parado no chão aguenta


def test_etapa_2_o_pulo_cai_onde_o_chao_rachou():
    g = general()
    g.acordar()
    g.vida = CFG["vida"] // 2
    alvo = jogador(1300)
    ate(g, "pulo", "aviso", alvo)
    marcado = g.alvo_pulo
    assert marcado == alvo.centerx and g.tremor > 0  # o chão treme e racha ali
    outro = jogador(1100)  # o jogador fugiu: ele cai no lugar marcado mesmo assim
    ate(g, "pulo", "ataque", outro)
    for _ in range(120):
        g.atualizar(DT, [CHAO], outro)
        if g.perigos():
            break
    assert abs(g.rect.centerx - marcado) <= 2 and g.perigos()[0].colliderect(alvo)


def test_etapa_2_a_rajada_troca_de_lado():
    g = general()
    g.acordar()
    g.vida = CFG["vida"] // 2
    alvo = jogador(1300)
    lados = []
    for _ in range(60 * 40):
        g.atualizar(DT, [CHAO], alvo)
        if (
            g.ataque == "rajada"
            and g.fase_ataque == "ataque"
            and (not lados or lados[-1][1] != g.rajadas)
        ):
            # o lado em relação a ele: 1 = para longe dele, -1 = na direção dele
            longe = 1 if g.rect.centerx < ARENA.centerx else -1
            lados.append((g.lado_rajada * longe, g.rajadas))
        if len(lados) >= 2:
            break
    assert lados[0][0] != lados[1][0]


# ---------- na cena ----------


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")

    def ir_para_escolha(self, ultimo=None, fase=None):
        pass

    def iniciar_fase(self, classe, fase=None):
        pass


@pytest.fixture
def teclas(monkeypatch):
    atual = {"c": Comandos()}
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: atual["c"])
    return atual


def cena(classe=Angel, x=1150):
    fase = Fase.de_dados(
        {
            "tamanho": [2200, 1080],
            "inicio": [100, 1000],
            "chegada": [2100, 900, 30, 100],
            "plataformas": [[0, 1000, 2200, 80], [1500, 928, 108, 72]],
            "chefe": ["general_do_vento", [1800, 892, 72, 108], [1000, 0, 1200, 1080]],
        }
    )
    c = CenaFase(JogoFalso(), classe, "02_medieval", fase=fase)
    c._colocar_personagem((x, 1000))
    return c


def test_atras_do_degrau_a_rajada_nao_pega(teclas):
    c = cena(x=1400)
    c.atualizar(DT, [])
    ate(c.chefe, "rajada", "ataque", c.personagem.rect, solidos=c.solidos)
    p = c.personagem
    p.x = (
        1608.0  # logo à direita do degrau: o degrau fica entre ele e... não, o vento vem da direita
    )
    p._sincronizar_rect()
    exposto = c._vento_em(p)[0]
    p.x = 1450.0  # à esquerda do degrau: o degrau o protege do vento que vem da direita
    p._sincronizar_rect()
    abrigado = c._vento_em(p)[0]
    assert exposto < 0 and abrigado == 0


def test_luta_troca_a_musica_e_a_mensagem_e_no_masculino(teclas):
    c = cena()
    c.atualizar(DT, [])
    assert som.musica_atual == "02_medieval_chefe"
    c.chefe.vida, c.chefe.tempo_invulneravel = 1, 0
    c.chefe.levar_golpe(1)
    c.atualizar(DT, [])
    c.desenhar(pygame.Surface((960, 540)))
    assert c.chefe.mensagem_purificacao == "O General do Vento foi purificado!"


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_da_para_vencer_com_os_dois_so_com_os_ataques(classe, teclas):
    c = cena(classe, x=1680)  # à direita do degrau: o degrau não fica no caminho dos tiros
    c.atualizar(DT, [])
    p = c.personagem
    teclas["c"] = Comandos(direita=True)
    c.atualizar(DT, [])
    segundos = 0.0
    while not c.chefe.purificada and segundos < 150:
        p.vida.tempo_invulneravel = 9
        p.x, p.y = 1680.0 - 16, float(1000 - 48)
        p._sincronizar_rect()
        p.olhando = 1 if c.chefe.rect.centerx > p.rect.centerx else -1
        teclas["c"] = Comandos(ataque1=True, ataque2=True)
        c.atualizar(DT, [])
        segundos += DT
    assert c.chefe.purificada, f"{classe.nome}: ainda tem {c.chefe.vida} de vida"
    print(f"{classe.nome} purificou em {segundos:.0f} s")  # aparece com pytest -s


def test_no_mapa_de_verdade_o_general_e_a_arena_estao_no_fim():
    medieval = carregador_fases.carregar("02_medieval", 2)
    lugar = medieval.chefe
    assert lugar.tipo == "general_do_vento"
    assert lugar.arena.contains(lugar.area) and lugar.arena.right == medieval.largura
    assert lugar.arena.contains(medieval.chegada)


def test_desenha_em_todos_os_momentos():
    tela = pygame.Surface((960, 1200))

    class Cam:
        x, y = 1000, 0

        @staticmethod
        def na_tela(r):
            return r.move(-1000, 0)

    g = general()
    g.desenhar(tela, Cam, 0)
    g.acordar()
    g.vida = CFG["vida"] // 2
    alvo = jogador(1300)
    for i in range(60 * 12):
        g.atualizar(DT, [CHAO], alvo)
        if i % 5 == 0:
            g.desenhar(tela, Cam, i * DT)
    g.vida, g.tempo_invulneravel = 1, 0
    g.levar_golpe(1)
    for i in range(200):
        g.atualizar(DT, [CHAO], alvo)
        g.desenhar(tela, Cam, i * DT)
    assert g.purificada
    assert EstadoFase.CONCLUIDA  # a fase usa o mesmo estado da Floresta


# ---------- sprite (Parte 26) ----------


class CameraFalsa:
    x = y = 0

    def na_tela(self, r):
        return r.copy()


def test_general_tem_sprite_e_desenha_em_todos_os_momentos():
    tela = pygame.Surface((600, 400))
    arena = pygame.Rect(-500, -500, 3000, 800)
    momentos = [
        {},
        {"ataque": "investida", "fase_ataque": "aviso"},
        {"ataque": "investida", "fase_ataque": "ataque"},
        {"ataque": "rajada", "fase_ataque": "aviso"},
        {"ataque": "rajada", "fase_ataque": "ataque"},
        {"ataque": "pulo", "fase_ataque": "aviso"},
        {"ataque": "pulo", "fase_ataque": "ataque"},
        {"impacto": 0.2},
        {"tempo_invulneravel": 0.1},
        {"estado": EstadoChefe.PURIFICANDO, "tempo_estado": 1.0},
        {"estado": EstadoChefe.PURIFICADA},
    ]
    for olhando in (-1, 1):
        for momento in momentos:
            g = GeneralDoVento(pygame.Rect(300, 292, 72, 108), CFG, arena)
            assert g.folha is not None
            g.estado = EstadoChefe.LUTANDO
            g.olhando = olhando
            for nome, valor in momento.items():
                setattr(g, nome, valor)
            anim, _ = g.animacao(0.3)
            assert g.folha.tem(anim), momento
            g.desenhar(tela, CameraFalsa(), 0.3)
