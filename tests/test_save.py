"""Save: recordes por fase e personagem, e as opções de som (Parte 20)."""

import json

import pygame
import pytest

from jogo.cenas import cena_fase
from jogo.cenas.cena_escolha import CenaEscolha
from jogo.cenas.cena_fase import CenaFase, EstadoFase
from jogo.fases.fase import Fase
from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.nucleo.save import Save, formatar_tempo
from jogo.nucleo.som import som
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark

DT = 1 / 60
RESULTADO = {"orbes": 40, "secretos": 1, "tempo": 95.0, "mortes": 2, "total_orbes": 100}


@pytest.fixture
def save(tmp_path):
    return Save(tmp_path / "save.json")


def test_comeca_vazio_e_guarda_no_arquivo(save):
    assert save.recorde("01_floresta", "angel") is None
    save.registrar("01_floresta", "angel", RESULTADO)
    dados = json.loads(save.arquivo.read_text(encoding="utf-8"))
    assert dados["recordes"]["01_floresta"]["angel"]["orbes"] == 40
    de_novo = Save(save.arquivo)  # abriu o jogo de novo
    assert de_novo.recorde("01_floresta", "angel")["tempo"] == 95.0


def test_cada_recorde_e_o_melhor_separado(save):
    save.registrar("01_floresta", "angel", RESULTADO)
    pior_tempo_mais_orbes = {**RESULTADO, "orbes": 70, "tempo": 120.0, "mortes": 0}
    novos = save.registrar("01_floresta", "angel", pior_tempo_mais_orbes)
    r = save.recorde("01_floresta", "angel")
    assert r["orbes"] == 70 and r["tempo"] == 95.0 and r["mortes"] == 0 and r["vezes"] == 2
    assert sorted(novos) == ["mortes", "orbes"]


def test_angel_e_dark_tem_recordes_separados(save):
    save.registrar("01_floresta", "angel", RESULTADO)
    assert save.recorde("01_floresta", "dark") is None


def test_save_estragado_comeca_do_zero(tmp_path):
    arquivo = tmp_path / "save.json"
    arquivo.write_text("isto não é json {", encoding="utf-8")
    assert Save(arquivo).dados["recordes"] == {}
    arquivo.write_text('{"versao": 99}', encoding="utf-8")  # de uma versão que não conhece
    assert Save(arquivo).dados["recordes"] == {}


def test_opcoes_so_gravam_quando_mudam(save):
    save.guardar_opcoes(volume_musica=0.3)
    assert Save(save.arquivo).opcoes["volume_musica"] == 0.3
    save.arquivo.unlink()
    save.guardar_opcoes(volume_musica=0.3)  # igual: não escreve
    assert not save.arquivo.exists()


def test_formatar_tempo():
    assert formatar_tempo(125.4) == "2:05" and formatar_tempo(9) == "0:09"


# ---------- no jogo ----------


class JogoComSave:
    def __init__(self, save):
        self.cfg = config.carregar("jogo")
        self.save = save
        self.pedidos = []

    def iniciar_fase(self, classe, fase=None):
        self.pedidos.append(("fase", classe))

    def ir_para_escolha(self, ultimo=None, fase=None):
        self.pedidos.append(("escolha", ultimo))

    def ir_para_titulo(self):
        self.pedidos.append(("titulo", None))


def fase_curta():
    return Fase.de_dados(
        {
            "tamanho": [2000, 1080],
            "inicio": [100, 1000],
            "chegada": [1900, 900, 30, 100],
            "plataformas": [[0, 1000, 2000, 80]],
            "orbes": [[300, 980], [400, 980]],
        }
    )


def test_concluir_a_fase_guarda_o_recorde_e_mostra_na_escolha(save, monkeypatch):
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: Comandos())
    jogo = JogoComSave(save)
    c = CenaFase(jogo, Dark, "01_floresta", fase=fase_curta())
    c._colocar_personagem((300, 1000))
    for _ in range(90):
        c.atualizar(DT, [])
    c.personagem.y = 3000.0  # caiu: 1 morte
    c.personagem._sincronizar_rect()
    c.atualizar(DT, [])
    p = c.personagem
    p.x, p.y = float(c.fase.chegada.x), float(c.fase.chegada.y)
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert c.estado == EstadoFase.CONCLUIDA
    r = save.recorde("01_floresta", "dark")
    assert r["orbes"] == 1 and r["mortes"] == 1 and r["total_orbes"] == 2 and r["tempo"] > 1
    c.desenhar(pygame.Surface((960, 540)))  # o resumo com tempo e mortes
    assert "Mortes 1" in c._linha_tempo()
    escolha = CenaEscolha(jogo, fase="01_floresta")  # sem isso, abre na Medieval (liberada)
    assert "1/2 orbes" in escolha.texto_recorde(Dark)
    assert "ainda não concluída" in escolha.texto_recorde(Angel)


def test_bater_o_recorde_aparece_no_resumo(save, monkeypatch):
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: Comandos())
    save.registrar("01_floresta", "angel", {**RESULTADO, "tempo": 999.0})
    c = CenaFase(JogoComSave(save), Angel, "01_floresta", fase=fase_curta())
    c.atualizar(DT, [])
    p = c.personagem
    p.x, p.y = float(c.fase.chegada.x), float(c.fase.chegada.y)
    p._sincronizar_rect()
    c.atualizar(DT, [])
    assert "tempo" in c.recordes_novos and "(recorde!)" in c._linha_tempo()


def test_volumes_da_pausa_ficam_guardados(save, monkeypatch):
    monkeypatch.setattr(cena_fase, "ler_comandos", lambda e: Comandos())
    antes = (som.volume_musica, som.volume_efeitos)
    try:
        som.definir_volumes(0.5, 0.5)
        c = CenaFase(JogoComSave(save), Angel, "01_floresta", fase=fase_curta())
        tecla = lambda k: pygame.event.Event(pygame.KEYDOWN, key=k)  # noqa: E731
        c.atualizar(DT, [tecla(pygame.K_ESCAPE)])
        c.atualizar(DT, [tecla(pygame.K_DOWN), tecla(pygame.K_LEFT)])
        c.atualizar(DT, [tecla(pygame.K_ESCAPE)])
        assert Save(save.arquivo).opcoes["volume_musica"] == pytest.approx(0.4)
    finally:
        som.definir_volumes(*antes)
