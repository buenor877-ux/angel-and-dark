"""O mapa da Fase 2, Medieval (Parte 23): dá para chegar em tudo com os dois?

Usa a mesma busca de alcance dos testes da Floresta (test_fase.py). O que a busca
não sabe simular (a corrente de ar escondida e o vento a favor) é testado jogando
de verdade, sem janela.
"""

import pygame
import pytest
from test_fase import ESCALA, alcancaveis, corpo_toca, itens, ligacoes, trechos

from jogo.cenario.vento import EstadoVento
from jogo.cenas import cena_fase
from jogo.cenas.cena_fase import CenaFase
from jogo.fases import carregador_fases
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark

T = 18 * ESCALA  # um bloco no jogo
DT = 1 / 60


@pytest.fixture(scope="module")
def medieval():
    return carregador_fases.carregar("02_medieval", ESCALA)


def nicho(fase):
    """A tábua alta do secreto que só a corrente de ar escondida alcança."""
    return next(s for s in trechos(fase)[0] if s.top == 9 * T)


# ---------- o mapa ----------


def test_tamanho_nome_e_o_que_tem(medieval):
    assert medieval.tamanho == (190 * T, 30 * T)  # 7 telas, como a Floresta
    assert medieval.nome == "Medieval"
    assert len(medieval.orbes) == 100 and len(medieval.secretos) == 3
    assert len(medieval.checkpoints) == 2
    tipos = sorted(i.tipo for i in medieval.inimigos)
    assert tipos.count("cavaleiro") == 2 and tipos.count("arqueiro") == 3
    assert tipos.count("gargula") == 2
    assert config.carregar("fases")["02_medieval"]["nome"] == "Medieval"


def test_os_ventos_da_fase(medieval):
    direcoes = sorted(v.direcao for v in medieval.ventos)
    assert direcoes == ["cima", "direita", "direita", "esquerda", "esquerda", "esquerda"]
    assert any(v.troca for v in medieval.ventos)  # o da torre muda de lado
    (corrente,) = [v for v in medieval.ventos if v.direcao == "cima"]
    assert corrente.oculto  # só a inteligência da Angel mostra


# ---------- dá para chegar? ----------


@pytest.mark.parametrize("quem", ["angel", "dark"])
def test_toda_superficie_e_alcancavel_menos_o_nicho_da_corrente(medieval, quem):
    sup, _ = trechos(medieval)
    visitadas = alcancaveis(medieval, quem)
    faltando = [tuple(s) for i, s in enumerate(sup) if i not in visitadas]
    assert faltando == [tuple(nicho(medieval))], f"{quem}: {faltando}"


@pytest.mark.parametrize("quem", ["angel", "dark"])
def test_da_para_chegar_na_bandeira(medieval, quem):
    sup, _ = trechos(medieval)
    assert any(corpo_toca(sup[i], medieval.chegada) for i in alcancaveis(medieval, quem))


def test_toda_orbe_e_alcancavel(medieval):
    sup, _ = trechos(medieval)
    lugares = [sup[i] for i in alcancaveis(medieval, "angel") | alcancaveis(medieval, "dark")]
    orbes = itens(medieval)[: len(medieval.orbes)]
    faltando = [tuple(o) for o in orbes if not any(corpo_toca(s, o) for s in lugares)]
    assert not faltando


def test_nenhum_item_dentro_de_bloco(medieval):
    for item in itens(medieval):
        assert item.collidelist(medieval.plataformas) == -1, item


# ---------- os 3 secretos ----------


def test_sala_secreta_so_pela_fresta_do_dark(medieval):
    sup, frestas = trechos(medieval)
    sala = next(s for s in sup if s.left == 54 * T and s.top == 25 * T)
    indice = sup.index(sala)
    assert any(indice in par for par in frestas)  # a sombra passa
    # A parede tem 4 blocos: o teletransporte (4 blocos, menos o corpo) não atravessa.
    fora = next(s for s in sup if s.right == 50 * T and s.top == 25 * T)
    assert not ligacoes("angel", fora, sala, medieval)


def test_o_mastro_precisa_de_um_poder_ou_do_vento(medieval):
    sup, _ = trechos(medieval)
    mastro = next(s for s in sup if s.left == 115 * T and s.top == 17 * T)
    sem_poder = alcancaveis(medieval, "nenhum")
    assert sup.index(mastro) not in sem_poder
    assert sup.index(mastro) in alcancaveis(medieval, "angel") & alcancaveis(medieval, "dark")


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


def jogar(classe, pes):
    c = CenaFase(JogoFalso(), classe, "02_medieval")
    c._colocar_personagem(pes)
    for _ in range(10):
        c.atualizar(DT, [])
    return c


def test_a_corrente_escondida_leva_ao_nicho_e_ao_secreto(teclas):
    c = jogar(Angel, (154 * T + 30, 27 * T))
    p = c.personagem
    for _ in range(400):
        teclas["c"] = Comandos(direita=p.rect.top < 7 * T or p.no_chao and p.rect.bottom <= 9 * T)
        c.atualizar(DT, [])
        p.vida.tempo_invulneravel = 9
        if c.placar.secretos:
            break
    assert c.placar.secretos == 1


def test_com_o_vento_a_favor_o_pulo_chega_no_mastro(teclas):
    """Sem poder nenhum: espera a rajada para a direita e pula do alto da torre."""
    c = jogar(Angel, (107 * T + 4, 17 * T))
    p = c.personagem
    vento = next(v for v in c.ventos if v.area.left == 109 * T)
    while vento.estado != EstadoVento.SOPRANDO:
        c.atualizar(DT, [])
    teclas["c"] = Comandos(direita=True, pulo_apertado=True, pulo_segurado=True)
    c.atualizar(DT, [])
    for _ in range(120):
        teclas["c"] = Comandos(direita=True, pulo_segurado=True)
        c.atualizar(DT, [])
        p.vida.tempo_invulneravel = 9
        if p.no_chao:
            break
    assert p.rect.bottom == 17 * T and 115 * T - T < p.rect.centerx < 117 * T


# ---------- a fase roda ----------


def test_a_fase_desenha_do_comeco_ao_fim_com_o_fundo_de_castelo(teclas):
    tela = pygame.Surface((960, 540))
    c = jogar(Dark, (2 * T, 27 * T))
    assert c.fundo is not None and any(cam.nome == "castelos ao longe" for cam in c.fundo.camadas)
    for coluna in range(2, 190, 20):
        c._colocar_personagem((coluna * T, 5 * T))
        for _ in range(5):
            c.atualizar(DT, [])
            c.personagem.vida.tempo_invulneravel = 9
        c.desenhar(tela)


# ---------- a ponte com vento contra ----------


def atravessar_a_ponte(teclas, classe, esperar: bool) -> tuple[bool, int]:
    """Robô na ponte: segura para a frente e pula nas bordas.

    `esperar` = só pula com o vento parado por mais 0,8 s (e espera parado na borda).
    Devolve (atravessou?, vidas perdidas).
    """
    c = jogar(classe, (60 * T + 18, 25 * T))
    p = c.personagem
    vento = next(v for v in c.ventos if v.area.left == 61 * T)
    cfg = vento.cfg
    ciclo = cfg["parado"] + cfg["soprando"]
    bordas = [x * T for x in (61, 67, 73, 79)]
    vidas = p.vida.vidas
    for _ in range(60 * 15):
        t = vento.tempo % ciclo if vento.tempo >= 0 else 0
        calmo = t < cfg["parado"] and cfg["parado"] - t > 0.8
        perto = any(0 <= b - p.rect.right < 16 for b in bordas)
        pode = calmo or not esperar
        teclas["c"] = Comandos(
            direita=not perto or pode or not p.no_chao,
            pulo_apertado=p.no_chao and perto and pode,
            pulo_segurado=True,
        )
        c.atualizar(DT, [])
        p.vida.tempo_invulneravel = 9
        if p.vida.vidas < vidas or p.rect.left >= 82 * T:
            break
    return p.rect.left >= 82 * T, vidas - p.vida.vidas


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_a_ponte_se_atravessa_esperando_o_vento_parar(teclas, classe):
    atravessou, perdidas = atravessar_a_ponte(teclas, classe, esperar=True)
    assert atravessou and perdidas == 0


def test_pular_contra_a_rajada_derruba_no_abismo(teclas):
    """O desafio é de verdade: quem pula sem olhar as bandeiras cai."""
    atravessou, perdidas = atravessar_a_ponte(teclas, Angel, esperar=False)
    assert not atravessou and perdidas == 1
