"""Sub-chefes das fases. Cada tipo do Tiled (nome do objeto) aponta para a sua classe."""

from jogo.inimigos.chefes.arvore_ancia import ArvoreAncia, EstadoChefe
from jogo.inimigos.chefes.fenix_corrompida import FenixCorrompida
from jogo.inimigos.chefes.general_do_vento import GeneralDoVento
from jogo.nucleo import config

TIPOS = {
    "arvore_ancia": ArvoreAncia,
    "general_do_vento": GeneralDoVento,
    "fenix_corrompida": FenixCorrompida,
}

__all__ = ["ArvoreAncia", "EstadoChefe", "FenixCorrompida", "GeneralDoVento", "TIPOS", "criar"]


def criar(tipo: str, area, arena=None):
    """O sub-chefe `tipo`, com o corpo em `area` e a luta dentro de `arena`."""
    return TIPOS[tipo](area, config.carregar("chefes")[tipo], arena)
