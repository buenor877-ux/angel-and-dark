"""Inimigos das fases. Cada tipo do Tiled (nome do objeto) aponta para a sua classe."""

from jogo.inimigos.arqueiro import Arqueiro
from jogo.inimigos.cavaleiro import Cavaleiro
from jogo.inimigos.gargula import Gargula
from jogo.inimigos.golem_magma import GolemMagma, GolemPequeno
from jogo.inimigos.inimigo import Inimigo
from jogo.inimigos.javali import Javali
from jogo.inimigos.morcego_brasa import MorcegoBrasa
from jogo.inimigos.planta import Planta
from jogo.inimigos.salamandra import Salamandra
from jogo.inimigos.vespa import Vespa

TIPOS: dict[str, type[Inimigo]] = {
    "javali": Javali,
    "planta": Planta,
    "vespa": Vespa,
    # Fase 2, Medieval (Parte 22)
    "cavaleiro": Cavaleiro,
    "arqueiro": Arqueiro,
    "gargula": Gargula,
    # Fase 3, Vulcão (Parte 29)
    "salamandra": Salamandra,
    "golem_magma": GolemMagma,
    "golem_pequeno": GolemPequeno,  # nasce da divisão do grande (não vai no Tiled)
    "morcego_brasa": MorcegoBrasa,
}


def criar(tipo: str, area, propriedades: dict | None = None) -> Inimigo:
    return TIPOS[tipo].criar(area, propriedades)
