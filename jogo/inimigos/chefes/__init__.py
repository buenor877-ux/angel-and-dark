"""Sub-chefes das fases. Cada tipo do Tiled (nome do objeto) aponta para a sua classe."""

from jogo.inimigos.chefes.arvore_ancia import ArvoreAncia, EstadoChefe
from jogo.nucleo import config

TIPOS = {"arvore_ancia": ArvoreAncia}

__all__ = ["ArvoreAncia", "EstadoChefe", "TIPOS", "criar"]


def criar(tipo: str, area):
    return TIPOS[tipo](area, config.carregar("chefes")[tipo])
