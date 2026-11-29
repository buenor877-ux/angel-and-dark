"""Os sprites de Angel e Dark (Parte 14), dos inimigos e da Árvore Anciã (Parte 15).

A folha de cada um sai de scripts/recortar_sprites.py: um PNG com os quadros lado
a lado (fundo magenta = vazio) e um TOML dizendo onde está cada quadro.

Aqui a folha é lida uma vez só e guardada (o jogo cria um personagem novo a cada
fase, e ler o PNG toda vez seria desperdício). Os quadros virados para a esquerda e
as silhuetas coloridas (aura, rastro) também são feitos uma vez e guardados.
"""

import tomllib
from functools import cache
from pathlib import Path

import pygame

RAIZ = Path(__file__).resolve().parents[2]
IMAGENS = RAIZ / "assets" / "imagens"
PASTA = IMAGENS / "personagens"
COR_CHAVE = (255, 0, 255)


def _preparar(imagem: pygame.Surface) -> pygame.Surface:
    imagem.set_colorkey(COR_CHAVE, pygame.RLEACCEL)  # sem alfa por pixel: rápido na web
    return imagem


class Folha:
    """Os quadros de um personagem, por animação: parado, correndo, pulo..."""

    def __init__(self, nome: str, pasta: str = "personagens"):
        dados = tomllib.loads((IMAGENS / pasta / f"{nome}.toml").read_text(encoding="utf-8"))
        imagem = pygame.image.load(str(RAIZ / dados["imagem"])).convert()
        self.lado = dados.get("olhando", 1)  # para onde a folha olha (inimigos: esquerda)
        self.quadros: dict[str, list[pygame.Surface]] = {
            anim: [_preparar(imagem.subsurface(pygame.Rect(r)).copy()) for r in rects]
            for anim, rects in dados["quadros"].items()
        }
        self._virados: dict[tuple[str, int], pygame.Surface] = {}
        self._silhuetas: dict[tuple, pygame.Surface] = {}

    def tem(self, anim: str) -> bool:
        return anim in self.quadros

    def total(self, anim: str) -> int:
        return len(self.quadros[anim])

    def quadro(self, anim: str, i: int, olhando: int = 1) -> pygame.Surface:
        """O quadro `i` da animação (dá a volta no fim), virado para `olhando`."""
        lista = self.quadros[anim]
        i %= len(lista)
        if olhando == self.lado or olhando == 0:
            return lista[i]
        chave = (anim, i)
        if chave not in self._virados:
            self._virados[chave] = _preparar(pygame.transform.flip(lista[i], True, False))
        return self._virados[chave]

    def silhueta(self, anim: str, i: int, olhando: int, cor: tuple) -> pygame.Surface:
        """O mesmo quadro todo de uma cor só: a aura violeta e o rastro do Dark."""
        chave = (anim, i % self.total(anim), olhando, tuple(cor))
        if chave not in self._silhuetas:
            quadro = self.quadro(anim, i, olhando)
            mascara = pygame.mask.from_surface(quadro)
            sil = mascara.to_surface(setcolor=cor, unsetcolor=COR_CHAVE).convert()
            self._silhuetas[chave] = _preparar(sil)
        return self._silhuetas[chave]


@cache
def folha(nome: str, pasta: str = "personagens") -> Folha | None:
    """A folha de `nome` (em assets/imagens/<pasta>/), ou None se ainda não tem sprite."""
    if not nome or not (IMAGENS / pasta / f"{nome}.toml").exists():
        return None
    return Folha(nome, pasta)
