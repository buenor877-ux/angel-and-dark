"""Som e música (Parte 16): os arquivos existem e cada evento do jogo toca o seu som."""

import re
from pathlib import Path

import pygame
import pytest

from jogo import inimigos
from jogo.cenas import cena_fase
from jogo.cenas.cena_fase import CenaFase, EstadoFase, texto_ajuda
from jogo.fases.fase import Fase
from jogo.inimigos.chefes import ArvoreAncia, EstadoChefe
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.nucleo.som import RAIZ, som
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.golpes import EsferaNegra, RaioNegro, Soco

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 4000, 80)
NOME_DE_SOM = re.compile(r'"((?:personagens|inimigos|cenario|interface)/[a-z_]+)"')


@pytest.fixture(autouse=True)
def tocador_limpo():
    som.tocados.clear()
    som.ligado = True
    yield
    som.ligado = True


# ---------- os arquivos ----------


def test_todo_som_pedido_no_codigo_existe():
    """Nenhum nome de som escrito no código ou na config fica sem arquivo."""
    fontes = list((RAIZ / "jogo").rglob("*.py")) + [RAIZ / "config" / "poderes.toml"]
    nomes = {n for f in fontes for n in NOME_DE_SOM.findall(f.read_text(encoding="utf-8"))}
    assert len(nomes) >= 30
    faltando = [n for n in nomes if not (RAIZ / "assets" / "sons" / f"{n}.ogg").exists()]
    assert not faltando


def test_musicas_existem_e_sao_leves():
    cfg = config.carregar("som")
    for caminho in cfg["musicas"].values():
        arquivo = RAIZ / caminho
        assert arquivo.suffix == ".ogg" and arquivo.stat().st_size < 250_000


def test_sons_em_ogg_minusculas_e_sem_acento():
    """O navegador pede OGG e diferencia maiúsculas (docs/08)."""
    for arquivo in Path(RAIZ / "assets").rglob("*.ogg"):
        assert re.fullmatch(r"[a-z0-9_]+\.ogg", arquivo.name), arquivo


def test_som_desligado_nao_toca_mas_o_jogo_segue():
    som.alternar()
    assert not som.ligado
    som.tocar("personagens/pulo")  # não quebra
    som.alternar()
    assert som.ligado


def test_som_que_nao_existe_nao_quebra():
    som.tocar("personagens/nao_existe")
    assert som.tocados[-1] == "personagens/nao_existe"


def test_ajuda_mostra_a_tecla_do_som():
    assert "M: som" in texto_ajuda(Angel.criar((0, 0)))


# ---------- personagens ----------


def rodar(p, n, **teclas):
    for _ in range(n):
        p.atualizar(DT, Comandos(**teclas), [CHAO])


def parado(classe):
    p = classe.criar((500, CHAO.top - 48))
    rodar(p, 5)
    p.sons.clear()
    return p


def test_pulo_dano_e_ataques_anotam_o_som():
    p = parado(Angel)
    rodar(p, 1, pulo_apertado=True, pulo_segurado=True)
    assert p.sons == ["personagens/pulo"]
    p.sons.clear()
    p.levar_dano(p.rect.centerx + 10)
    assert p.sons == ["personagens/dano"]


@pytest.mark.parametrize(
    "classe, teclas, esperado",
    [
        (Angel, {"ataque1": True}, "personagens/luz"),
        (Angel, {"ataque2": True}, "personagens/soco"),
        (Angel, {"poder1_apertado": True}, "personagens/teletransporte"),
        (Angel, {"poder2_apertado": True}, "personagens/inteligencia"),
        (Dark, {"ataque1": True}, "personagens/raio"),
        (Dark, {"ataque2": True}, "personagens/esfera"),
        (Dark, {"poder1_segurado": True, "direita": True}, "personagens/velocidade"),
        (Dark, {"poder2_segurado": True}, "personagens/sombra"),
    ],
)
def test_cada_ataque_e_poder_tem_o_seu_som(classe, teclas, esperado):
    p = parado(classe)
    rodar(p, 1, **teclas)
    assert esperado in p.sons


def test_poder_de_segurar_toca_so_quando_liga():
    p = parado(Dark)
    rodar(p, 20, poder1_segurado=True, direita=True)
    assert p.sons.count("personagens/velocidade") == 1


# ---------- golpes e inimigos ----------


def javali_em(x):
    return inimigos.criar("javali", pygame.Rect(x - 100, CHAO.top - 30, 200, 30))


@pytest.mark.parametrize(
    "classe_golpe, chave, esperado",
    [
        (Soco, ("angel", "ataque2"), "inimigos/arremessado"),
        (RaioNegro, ("dark", "ataque1"), "inimigos/tostado"),
        (EsferaNegra, ("dark", "ataque2"), "inimigos/sugado"),
    ],
)
def test_cada_golpe_derruba_com_o_seu_som(classe_golpe, chave, esperado):
    cfg = config.carregar("poderes")[chave[0]][chave[1]]
    p = parado(Angel)
    alvo = javali_em(p.rect.right + 40)
    golpe = classe_golpe(cfg, p.rect, 1)
    for _ in range(120):
        if not golpe.ativo:
            break
        golpe.atualizar(DT, [CHAO], [alvo], [])
    assert alvo.sons == [esperado]


def test_estrondo_do_soco_e_buraco_negro_abrindo():
    poderes = config.carregar("poderes")
    p = parado(Angel)
    soco = Soco(poderes["angel"]["ataque2"], p.rect, 1)
    soco.atualizar(DT, [CHAO], [javali_em(p.rect.right + 30)], [])
    assert soco.sons == ["personagens/estrondo"]
    esfera = EsferaNegra(poderes["dark"]["ataque2"], p.rect, 1)
    for _ in range(60):
        esfera.atualizar(DT, [CHAO], [], [])
    assert esfera.sons == ["personagens/buraco_negro"]


def test_javali_bufa_no_aviso_e_planta_cospe():
    j = javali_em(800)
    alvo = pygame.Rect(j.rect.left - 120, CHAO.top - 48, 32, 48)
    for _ in range(round((j.cfg["tempo_aviso"] + 0.1) * 60)):
        j.atualizar(DT, [CHAO], alvo)
    assert j.sons[:2] == ["inimigos/bufar", "inimigos/investida"]
    planta = inimigos.criar("planta", pygame.Rect(700, CHAO.top - 40, 30, 40))
    perto = pygame.Rect(600, CHAO.top - 48, 32, 48)
    for _ in range(60 * 5):
        planta.atualizar(DT, [CHAO], perto)
    assert "inimigos/cuspe" in planta.sons


def test_arvore_avisa_as_raizes_joga_frutos_e_purifica_com_som():
    a = ArvoreAncia(pygame.Rect(1500, 784, 144, 216), config.carregar("chefes")["arvore_ancia"])
    a.acordar()
    alvo = pygame.Rect(700, CHAO.top - 48, 32, 48)
    for _ in range(60 * 6):
        a.atualizar(DT, [CHAO], alvo)
    for esperado in (
        "inimigos/acordou",
        "inimigos/raiz_aviso",
        "inimigos/raiz_sai",
        "inimigos/frutos",
    ):
        assert esperado in a.sons
    a.vida, a.tempo_invulneravel = 1, 0
    a.levar_golpe(1)
    assert a.sons[-2:] == ["inimigos/chefe_golpe", "inimigos/purificacao"]


# ---------- na cena: o tocador recebe tudo ----------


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


def fase_teste(**extra):
    dados = {
        "tamanho": [3000, 1080],
        "inicio": [100, 1000],
        "chegada": [2900, 900, 30, 100],
        "plataformas": [[0, 1000, 3000, 80]],
        "orbes": [[300, 980]],
        "checkpoints": [[600, 964, 36, 36]],
        "chefe": ["arvore_ancia", [2700, 784, 144, 216], [2000, 0, 1000, 1080]],
    }
    dados.update(extra)
    if dados["chefe"] is None:  # fase sem chefe
        del dados["chefe"]
    return Fase.de_dados(dados)


def test_cena_toca_orbe_checkpoint_e_pulo(teclas):
    c = CenaFase(JogoFalso(), Angel, "01_floresta", fase=fase_teste())
    c._colocar_personagem((300, 1000))
    c.atualizar(DT, [])  # pega a orbe e encosta no chão
    teclas["c"] = Comandos(pulo_apertado=True, pulo_segurado=True)
    c.atualizar(DT, [])
    assert {"cenario/orbe", "personagens/pulo"} <= set(som.tocados)
    teclas["c"] = Comandos()
    c._colocar_personagem((640, 1000))
    c.atualizar(DT, [])
    assert "cenario/checkpoint" in som.tocados
    assert not c.personagem.sons  # a cena esvaziou a lista


def test_na_arena_a_musica_troca_e_volta_depois_da_purificacao(teclas):
    c = CenaFase(JogoFalso(), Angel, "01_floresta", fase=fase_teste())
    c.atualizar(DT, [])
    assert som.musica_atual == "01_floresta"
    c._colocar_personagem((2200, 1000))
    c.atualizar(DT, [])
    assert som.musica_atual == "01_floresta_chefe" and "inimigos/acordou" in som.tocados
    c.chefe.estado = EstadoChefe.PURIFICADA
    c.atualizar(DT, [])
    assert som.musica_atual == "01_floresta"


def test_fase_concluida_e_fim_de_jogo_param_a_musica_e_tocam_o_jingle(teclas):
    c = CenaFase(JogoFalso(), Dark, "01_floresta", fase=fase_teste(chefe=None))
    p = c.personagem
    p.x, p.y = float(c.fase.chegada.x), float(c.fase.chegada.y)
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert c.estado == EstadoFase.CONCLUIDA
    assert som.musica_atual is None and "interface/fase_concluida" in som.tocados
    c = CenaFase(JogoFalso(), Dark, "01_floresta", fase=fase_teste(chefe=None))
    c.personagem.vida.vidas = 1
    c.personagem.y = 3000.0
    c.personagem._sincronizar_rect()
    c.atualizar(DT, [])
    assert c.estado == EstadoFase.FIM_DE_JOGO and "interface/fim_de_jogo" in som.tocados
