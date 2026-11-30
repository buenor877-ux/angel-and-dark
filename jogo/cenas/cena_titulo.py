"""Tela de título (Parte 18): o nome do jogo, Angel e Dark, e "aperte Enter".

É a primeira tela. Enter ou Espaço vai para a escolha de personagem.
"""

import math
import sys

import pygame

from jogo.cenas.cena import Cena
from jogo.cenas.vitrine import FundoAndando, Vitrine
from jogo.nucleo.som import som
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.efeitos import brilho

TECLAS_COMECAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
COR_ANGEL = (255, 214, 92)  # o dourado da Angel
COR_DARK = (170, 90, 255)  # o violeta do Dark
COR_CONTORNO = (24, 14, 30)


def texto_com_contorno(fonte, texto: str, cor, contorno=COR_CONTORNO, borda: int = 3):
    """O texto com uma borda escura em volta (lê bem em cima de qualquer fundo)."""
    miolo = fonte.render(texto, True, cor)
    sombra = fonte.render(texto, False, contorno)  # sem suavizar: a borda não fica rosada
    w, h = miolo.get_size()
    imagem = pygame.Surface((w + borda * 2, h + borda * 2))
    imagem.fill((255, 0, 255))
    imagem.set_colorkey((255, 0, 255))
    for dx in (-borda, 0, borda):
        for dy in (-borda, 0, borda):
            imagem.blit(sombra, (borda + dx, borda + dy))
    imagem.blit(miolo, (borda, borda))
    return imagem


class CenaTitulo(Cena):
    def __init__(self, jogo):
        super().__init__(jogo)
        self.cores = {k: tuple(v) for k, v in jogo.cfg["cores"].items()}
        self.fundo = FundoAndando(jogo)
        self.angel, self.dark = Vitrine(Angel), Vitrine(Dark)
        fonte_nome = pygame.font.Font(None, 120)
        fonte_e = pygame.font.Font(None, 64)
        self.nome = [
            texto_com_contorno(fonte_nome, "Angel", COR_ANGEL),
            texto_com_contorno(fonte_e, "and", (240, 240, 240)),
            texto_com_contorno(fonte_nome, "Dark", COR_DARK),
        ]
        fonte = pygame.font.Font(None, 34)
        self.aperte = texto_com_contorno(
            fonte, "Aperte Enter para começar", (255, 255, 255), borda=2
        )
        dica = "M: som" if sys.platform == "emscripten" else "M: som   Esc: sair"
        self.dica = texto_com_contorno(pygame.font.Font(None, 24), dica, (220, 220, 230), borda=2)
        self.tempo = 0.0
        som.musica(jogo.cfg["mapa"]["fase_inicial"])

    def atualizar(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        self.tempo += dt
        self.fundo.atualizar(dt)
        for e in eventos:
            if e.type != pygame.KEYDOWN:
                continue
            if e.key in TECLAS_COMECAR:
                som.tocar("interface/confirmar")
                self.jogo.ir_para_escolha()
                return
            if e.key == pygame.K_ESCAPE:
                self.jogo.sair()
                return

    def desenhar(self, tela: pygame.Surface) -> None:
        self.fundo.desenhar(tela)
        largura, altura = tela.get_size()

        # O nome: "Angel and Dark" numa linha, balançando de leve.
        y = 130 + round(math.sin(self.tempo * 1.5) * 4)
        total = sum(p.get_width() for p in self.nome) + 24
        x = (largura - total) // 2
        for parte in self.nome:
            base = y + (14 if parte is self.nome[1] else 0)  # o "and" menor, mais abaixo
            tela.blit(parte, parte.get_rect(midleft=(x, base)))
            x += parte.get_width() + 12

        # Angel e Dark, um de cada lado, com a luz e a sombra de cada um.
        chao = altura - 120
        for vitrine, x_pes, olhando, cor in (
            (self.angel, largura // 2 - 170, 1, COR_ANGEL),
            (self.dark, largura // 2 + 170, -1, COR_DARK),
        ):
            brilho(tela, (x_pes, chao - 80), 90, cor, 0.35)
            vitrine.desenhar(tela, (x_pes, chao), "parado", self.tempo, olhando)

        if int(self.tempo * 2) % 2 == 0:  # pisca 1 vez por segundo
            tela.blit(self.aperte, self.aperte.get_rect(center=(largura // 2, altura - 70)))
        tela.blit(self.dica, self.dica.get_rect(bottomright=(largura - 12, altura - 8)))
