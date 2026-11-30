"""Ataques de Angel e Dark e a barra de energia (Parte 11)."""

import pygame
import pytest

from jogo import inimigos
from jogo.cenas.cena_fase import CenaFase, texto_ajuda
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.energia import Energia
from jogo.personagens.habilidades.golpes import DisparoLuz, EsferaNegra, RaioNegro, Soco
from jogo.projeteis import Projetil

DT = 1 / 60
CHAO = pygame.Rect(0, 1000, 3000, 80)


@pytest.fixture(scope="module")
def poderes():
    return config.carregar("poderes")


# ---------- energia ----------


def test_energia_gasta_e_nao_deixa_passar_do_que_tem(poderes):
    e = Energia(poderes["energia"])
    assert e.valor == 100
    assert e.gastar(35) and e.valor == 65
    assert not e.gastar(70)  # não tem: não gasta nada e avisa
    assert e.valor == 65 and e.avisando


def test_energia_so_volta_depois_de_uma_pausa(poderes):
    cfg = poderes["energia"]
    e = Energia(cfg)
    e.gastar(50)
    for _ in range(round(cfg["espera"] * 60) - 2):
        e.atualizar(DT)
    assert e.valor == 50  # ainda na pausa
    for _ in range(60):
        e.atualizar(DT)
    assert e.valor == pytest.approx(50 + cfg["recarga"], abs=1.5)
    for _ in range(60 * 10):
        e.atualizar(DT)
    assert e.valor == 100  # não passa do máximo


def test_orbe_da_energia(poderes):
    e = Energia(poderes["energia"])
    e.gastar(50)
    e.ganhar(poderes["energia"]["por_orbe"])
    assert e.valor == 50 + poderes["energia"]["por_orbe"]


# ---------- o personagem ataca ----------


def parado(classe):
    p = classe.criar((500, CHAO.top - 48))
    for _ in range(5):
        p.atualizar(DT, Comandos(), [CHAO])
    return p


@pytest.mark.parametrize(
    "classe, tipos", [(Angel, (DisparoLuz, Soco)), (Dark, (RaioNegro, EsferaNegra))]
)
def test_cada_personagem_tem_os_2_ataques_dele(classe, tipos):
    p = parado(classe)
    p.atualizar(DT, Comandos(ataque1=True), [CHAO])
    p.atualizar(DT, Comandos(ataque2=True), [CHAO])
    assert [type(g) for g in p.golpes_novos] == list(tipos)
    assert p.tempo_poder > 0  # asas / sombra aparecendo
    gasto = sum(a["custo"] for a in p.ataques)
    assert p.energia.valor == pytest.approx(100 - gasto)


def test_um_aperto_e_um_ataque_e_a_recarga_segura_o_proximo():
    p = parado(Angel)
    p.atualizar(DT, Comandos(ataque1=True), [CHAO])
    p.atualizar(DT, Comandos(ataque1=True), [CHAO])  # apertou de novo logo em seguida
    assert len(p.golpes_novos) == 1
    for _ in range(round(p.ataques[0]["recarga"] * 60) + 1):
        p.atualizar(DT, Comandos(), [CHAO])
    p.atualizar(DT, Comandos(ataque1=True), [CHAO])
    assert len(p.golpes_novos) == 2


def test_sem_energia_nao_ataca_e_a_barra_avisa():
    p = parado(Dark)
    p.energia.valor = 10
    p.atualizar(DT, Comandos(ataque2=True), [CHAO])
    assert not p.golpes_novos and p.energia.avisando


def test_ataque_sai_para_o_lado_em_que_ele_olha():
    p = parado(Angel)
    for _ in range(3):
        p.atualizar(DT, Comandos(esquerda=True), [CHAO])
    p.atualizar(DT, Comandos(ataque1=True), [CHAO])
    (disparo,) = p.golpes_novos
    assert disparo.direcao == -1 and disparo.rect.centerx < p.rect.centerx


def test_sendo_empurrado_nao_ataca():
    p = parado(Angel)
    p.levar_dano(400)
    p.atualizar(DT, Comandos(ataque1=True), [CHAO])
    assert not p.golpes_novos


def test_pendurado_no_cipo_tambem_ataca():
    from jogo.cenario.cipo import Cipo

    cipo = Cipo((500, 500), 200, config.carregar("cenario")["cipo"])
    p = Angel.criar((484, 640))
    p.atualizar(DT, Comandos(), [], cipos=[cipo])
    assert p.cipo is cipo
    p.atualizar(DT, Comandos(ataque1=True), [], cipos=[cipo])
    assert p.golpes_novos and p.cipo is cipo


# ---------- cada golpe ----------


def javali_em(x):
    j = inimigos.criar("javali", pygame.Rect(x - 100, CHAO.top - 30, 200, 30))
    for _ in range(3):
        j.atualizar(DT, [CHAO], pygame.Rect(-999, -999, 1, 1))
    return j


def rodar_golpe(golpe, alvos, projeteis=(), solidos=(), quadros=120):
    projeteis = list(projeteis)
    for _ in range(quadros):
        if not golpe.ativo:
            break
        golpe.atualizar(DT, [CHAO, *solidos], alvos, projeteis)
    return projeteis


def test_disparo_de_luz_derrota_o_primeiro_e_some(poderes):
    p = parado(Angel)
    perto, longe = javali_em(700), javali_em(950)
    golpe = DisparoLuz(poderes["angel"]["ataque1"], p.rect, 1)
    rodar_golpe(golpe, [perto, longe])
    assert not perto.vivo and longe.vivo  # para no primeiro
    assert not golpe.ativo


def test_disparo_de_luz_para_na_parede_e_tem_alcance(poderes):
    cfg = poderes["angel"]["ataque1"]
    p = parado(Angel)
    parede = pygame.Rect(600, 0, 50, 2000)
    atras = javali_em(800)
    rodar_golpe(DisparoLuz(cfg, p.rect, 1), [atras], solidos=[parede])
    assert atras.vivo
    longe = javali_em(p.rect.right + cfg["alcance"] + 200)
    rodar_golpe(DisparoLuz(cfg, p.rect, 1), [longe])
    assert longe.vivo


def test_soco_acerta_perto_rebate_semente_e_nao_alcanca_longe(poderes):
    cfg = poderes["angel"]["ataque2"]
    p = parado(Angel)
    perto = javali_em(p.rect.right + 30)
    longe = javali_em(p.rect.right + 200)
    semente = Projetil((p.rect.right + 20, p.rect.centery), (-200, 0), (12, 8), (0, 0, 0))
    sobra = rodar_golpe(Soco(cfg, p.rect, 1), [perto, longe], [semente])
    assert not perto.vivo and longe.vivo
    assert not semente.ativo and sobra == [semente]


def test_raio_negro_avisa_antes_e_atravessa_todos_da_linha(poderes):
    cfg = poderes["dark"]["ataque1"]
    p = parado(Dark)
    a, b = javali_em(p.rect.right + 80), javali_em(p.rect.right + 220)
    raio = RaioNegro(cfg, p.rect, 1)
    for _ in range(round(cfg["preparo"] * 60) - 1):
        raio.atualizar(DT, [CHAO], [a, b], [])
    assert a.vivo and b.vivo and raio.tremor == 0  # ainda é só o aviso
    rodar_golpe(raio, [a, b])
    assert not a.vivo and not b.vivo


def test_raio_negro_para_na_parede(poderes):
    p = parado(Dark)
    parede = pygame.Rect(p.rect.right + 100, 0, 40, 2000)
    atras = javali_em(p.rect.right + 220)
    raio = RaioNegro(poderes["dark"]["ataque1"], p.rect, 1)
    raio.atualizar(DT, [CHAO, parede], [atras], [])
    assert raio.rect.right <= parede.left
    rodar_golpe(raio, [atras], solidos=[parede])
    assert atras.vivo


def test_esfera_vira_buraco_negro_e_suga_inimigo_e_semente(poderes):
    cfg = poderes["dark"]["ataque2"]
    p = parado(Dark)
    esfera = EsferaNegra(cfg, p.rect, 1)
    for _ in range(round(cfg["voo"] * 60) + 1):
        esfera.atualizar(DT, [CHAO], [], [])
    assert esfera.aberto
    cx = esfera.centro[0]
    perto = javali_em(cx + 90)  # dentro do raio de puxão
    longe = javali_em(cx + cfg["raio_puxao"] + 120)
    x_antes = perto.rect.centerx
    semente = Projetil((cx - 60, esfera.centro[1]), (0, 0), (12, 8), (0, 0, 0))
    esfera.atualizar(DT, [CHAO], [perto, longe], [semente])
    assert perto.rect.centerx < x_antes  # puxado para o centro
    assert not semente.ativo
    rodar_golpe(esfera, [perto, longe])
    assert not perto.vivo and longe.vivo
    assert not esfera.ativo


def test_golpe_acerta_cada_inimigo_uma_vez_so(poderes):
    class ComVida:
        """Alvo com vida, como o sub-chefe vai ser."""

        def __init__(self, rect):
            self.rect, self.vida, self.vivo = rect, 10, True

        def levar_golpe(self, dano, **efeito):
            self.vida -= dano

    p = parado(Dark)
    alvo = ComVida(pygame.Rect(p.rect.right + 60, p.rect.top, 40, 48))
    rodar_golpe(RaioNegro(poderes["dark"]["ataque1"], p.rect, 1), [alvo])
    assert alvo.vida == 10 - poderes["dark"]["ataque1"]["dano"]


# ---------- na cena ----------


class JogoFalso:
    def __init__(self):
        self.cfg = config.carregar("jogo")

    def ir_para_escolha(self, ultimo=None, fase=None):
        pass

    def iniciar_fase(self, classe, fase=None):
        pass


def fase_com_javali():
    return Fase.de_dados(
        {
            "tamanho": [3000, 1080],
            "inicio": [100, 1000],
            "chegada": [2900, 900, 30, 100],
            "plataformas": [[0, 1000, 3000, 80]],
            "inimigos": [["javali", 400, 970, 200, 30]],
            "orbes": [[160, 976]],
        }
    )


@pytest.mark.parametrize("classe", [Angel, Dark])
def test_na_cena_o_ataque_derrota_o_javali_e_a_tela_treme_no_dark(classe, monkeypatch):
    from jogo.cenas import cena_fase

    c = CenaFase(JogoFalso(), classe, "teste", fase=fase_com_javali())
    comandos = {"atual": Comandos()}
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: comandos["atual"])
    for _ in range(10):
        c.atualizar(DT, [])
    comandos["atual"] = Comandos(direita=True)
    for _ in range(20):  # vira para a direita
        c.atualizar(DT, [])
    comandos["atual"] = Comandos(ataque1=True)
    c.atualizar(DT, [])
    comandos["atual"] = Comandos()
    tremeu = False
    for _ in range(90):
        c.atualizar(DT, [])
        tremeu |= c.tremor > 0
        c.desenhar(pygame.Surface((960, 540)))
    assert not c.inimigos[0].vivo
    assert tremeu == (classe is Dark)  # o raio do Dark treme a tela; a luz da Angel, não
    assert not c.golpes  # o golpe acabou e saiu da lista


def test_orbe_na_cena_da_energia_e_perder_vida_enche(monkeypatch):
    c = CenaFase(JogoFalso(), Angel, "teste", fase=fase_com_javali())
    c.inimigos.clear()
    p = c.personagem
    p.energia.valor = 20
    p.x = 160 - 16.0
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert p.energia.valor >= 20 + c.personagem.energia.cfg["por_orbe"]
    p.energia.valor = 5
    p.y = 2000.0
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert p.vida.vidas == 2 and p.energia.valor == 100


def test_ajuda_mostra_os_ataques_de_cada_um():
    assert "J/Z: Luz" in texto_ajuda(Angel.criar((0, 0)))
    assert "K/X: Escuridão" in texto_ajuda(Dark.criar((0, 0)))


def test_golpes_nao_usam_transparencia_e_desenham(poderes):
    """Todos os golpes desenham numa tela comum (sem SRCALPHA), em todas as etapas."""
    tela = pygame.Surface((960, 540))

    class Cam:
        x = y = 0

        @staticmethod
        def na_tela(r):
            return r

    corpo = pygame.Rect(400, 300, 32, 48)
    for cfg in (poderes[q][a] for q in ("angel", "dark") for a in ("ataque1", "ataque2")):
        from jogo.personagens.habilidades.golpes import TIPOS

        golpe = TIPOS[cfg["tipo"]](cfg, corpo, 1)
        for _ in range(100):
            if not golpe.ativo:
                break
            golpe.atualizar(DT, [], [], [])
            golpe.desenhar(tela, Cam)
    assert not tela.get_flags() & pygame.SRCALPHA
