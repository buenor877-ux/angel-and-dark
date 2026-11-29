"""Testes do fundo em camadas: a config, a ordem da profundidade, o desempenho e o desenho."""

import pygame
import pytest

from jogo.fases.fundo import COR_CHAVE, TIPOS, Fundo, misturar
from jogo.nucleo import config

TELA = (960, 540)
CAM_Y_MAX = 540  # a Floresta tem 2 telas de altura


class Cam:
    """Câmera de mentira: o fundo só olha para x e y."""

    def __init__(self, x=0.0, y=CAM_Y_MAX):
        self.x, self.y = x, y


@pytest.fixture(scope="module")
def cfg():
    return config.carregar("fases")["01_floresta"]["fundo"]


@pytest.fixture(scope="module")
def fundo(cfg):
    return Fundo(cfg, TELA, CAM_Y_MAX)


def camadas_de_paisagem(fundo):
    """As que têm imagem pronta (as partículas não têm)."""
    return [c for c in fundo.camadas if hasattr(c, "imagem")]


# ---------- a config ----------


def test_config_tem_lista_de_camadas(cfg):
    camadas = cfg["camadas"]
    assert 3 <= len(camadas) <= 10
    nomes = [c["nome"] for c in camadas]
    assert len(nomes) == len(set(nomes)), "cada camada precisa de um nome diferente"
    for c in camadas:
        assert c["tipo"] in TIPOS, f"tipo desconhecido em {c['nome']}"
        assert 0 <= c["fator_x"] < 1, "fator 1 ou mais andaria junto (ou na frente) da fase"
        assert 0 <= c.get("nevoa", 0) <= 1


def test_fatores_em_ordem_do_fundo_para_a_frente(cfg):
    """Quem é desenhado antes está mais longe, então anda mais devagar."""
    fatores = [c["fator_x"] for c in cfg["camadas"]]
    assert fatores == sorted(fatores)
    assert len(set(fatores)) == len(fatores), "duas camadas no mesmo fator parecem uma só"
    verticais = [c.get("fator_y", 0) for c in cfg["camadas"]]
    assert all(fy <= fx for fy, fx in zip(verticais, fatores, strict=True))


def test_nevoa_diminui_para_a_frente(cfg):
    """Perspectiva atmosférica: o que está longe some mais na névoa."""
    nevoas = [c["nevoa"] for c in cfg["camadas"] if "nevoa" in c]
    assert len(nevoas) >= 3
    assert nevoas == sorted(nevoas, reverse=True)


def test_misturar_cores():
    assert misturar((0, 0, 0), (200, 100, 50), 0) == (0, 0, 0)
    assert misturar((0, 0, 0), (200, 100, 50), 1) == (200, 100, 50)
    assert misturar((0, 0, 0), (200, 100, 50), 0.5) == (100, 50, 25)


# ---------- o desempenho ----------


def test_camadas_sem_transparencia_por_pixel(fundo):
    """A lição da versão web: cor-chave + RLE, nunca alfa por pixel."""
    for camada in camadas_de_paisagem(fundo):
        imagem = camada.imagem
        assert not imagem.get_flags() & pygame.SRCALPHA, camada.nome
        assert imagem.get_colorkey()[:3] == COR_CHAVE, camada.nome
        assert imagem.get_flags() & pygame.RLEACCELOK, camada.nome


def test_faixas_cobrem_a_tela(fundo):
    """Cada faixa é pelo menos da largura da tela: no máximo 2 blits por camada."""
    for camada in camadas_de_paisagem(fundo):
        assert camada.imagem.get_width() >= TELA[0], camada.nome


def test_mesma_semente_mesmo_desenho(cfg):
    """O sorteio usa semente fixa: o fundo é sempre igual, em qualquer computador."""
    a, b = Fundo(cfg, TELA, CAM_Y_MAX), Fundo(cfg, TELA, CAM_Y_MAX)
    for ca, cb in zip(camadas_de_paisagem(a), camadas_de_paisagem(b), strict=True):
        assert pygame.image.tobytes(ca.imagem, "RGB") == pygame.image.tobytes(cb.imagem, "RGB")


# ---------- o desenho ----------


@pytest.mark.parametrize("x, y", [(0, CAM_Y_MAX), (2400, CAM_Y_MAX), (4800, 0), (123.4, 271.9)])
def test_desenha_sem_buracos(fundo, x, y):
    """Em qualquer lugar da fase, nenhum pixel da tela fica sem pintar."""
    tela = pygame.Surface(TELA)
    tela.fill(COR_CHAVE)
    fundo.atualizar(1.7)
    fundo.desenhar(tela, Cam(x, y))
    mascara = pygame.mask.from_threshold(tela, COR_CHAVE, (1, 1, 1, 255))
    assert mascara.count() == 0


def _desenhar_so(camada, cam, tempo=0.0):
    tela = pygame.Surface(TELA)
    tela.fill((0, 0, 0))
    camada.desenhar(tela, cam, CAM_Y_MAX, tempo)
    return tela


def _mesma_regiao(a, ra, b, rb) -> bool:
    return pygame.image.tobytes(a.subsurface(ra), "RGB") == pygame.image.tobytes(
        b.subsurface(rb), "RGB"
    )


def test_parallax_anda_no_fator_da_camada(fundo):
    """A câmera anda 1000 px; uma camada de fator 0.06 anda 60 px."""
    for camada in camadas_de_paisagem(fundo):
        if camada.vento:
            continue  # as nuvens também andam sozinhas
        passo = round(1000 * camada.fator_x)
        a = _desenhar_so(camada, Cam(0))
        b = _desenhar_so(camada, Cam(1000))
        largura = TELA[0] - passo
        assert _mesma_regiao(a, (passo, 0, largura, TELA[1]), b, (0, 0, largura, TELA[1])), (
            camada.nome
        )


def test_camada_desce_quando_a_camera_sobe(fundo):
    camada = next(c for c in fundo.camadas if c.nome == "montanhas")
    a = _desenhar_so(camada, Cam(0, CAM_Y_MAX))
    b = _desenhar_so(camada, Cam(0, 0))
    desce = round(CAM_Y_MAX * camada.fator_y)
    assert desce > 0
    altura = TELA[1] - desce
    assert _mesma_regiao(a, (0, 0, TELA[0], altura), b, (0, desce, TELA[0], altura))


def test_nuvens_andam_sozinhas(fundo):
    nuvens = next(c for c in fundo.camadas if c.vento)
    a = _desenhar_so(nuvens, Cam(0), tempo=0)
    b = _desenhar_so(nuvens, Cam(0), tempo=10)
    assert pygame.image.tobytes(a, "RGB") != pygame.image.tobytes(b, "RGB")


def test_polen_pisca_e_fica_pequeno(fundo):
    """Pontinhos de 3 px: não podem parecer sementes nem itens para pegar."""
    polen = next(c for c in fundo.camadas if c.cfg["tipo"] == "particulas")
    semente = config.carregar("inimigos")["planta"]["semente"]
    assert polen.tamanho * 2 <= min(semente["largura"], semente["altura"])
    acesos = []
    for quadro in range(120):
        tela = _desenhar_so(polen, Cam(0), tempo=quadro / 60)
        acesos.append(pygame.mask.from_threshold(tela, polen.cor, (1, 1, 1, 255)).count())
    assert max(acesos) > min(acesos), "o pólen deveria piscar"


def test_cena_da_floresta_usa_o_fundo_novo():
    from jogo.cenas.cena_fase import CenaFase
    from jogo.personagens.angel import Angel

    class JogoFalso:
        cfg = config.carregar("jogo")

    cena = CenaFase(JogoFalso(), Angel, "01_floresta")
    assert len(cena.fundo.camadas) >= 3
    tempo = cena.fundo.tempo
    cena.atualizar(1 / 60, [])
    assert cena.fundo.tempo > tempo  # a cena passa o tempo para o fundo
    cena.desenhar(pygame.Surface(TELA))
