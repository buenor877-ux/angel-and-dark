"""Menu de pausa (Parte 19): Esc, P ou Enter durante a fase.

O jogo para (nada se mexe) e aparece um menu por cima da fase escurecida:
- Continuar
- Música: volume, de 10 em 10% (setas para os lados)
- Efeitos: volume, de 10 em 10%
- Trocar de personagem (volta à escolha)
- Voltar ao título

Setas para cima e para baixo escolhem a linha; Enter confirma; Esc ou P continua.
O menu não sabe de cena nenhuma: ele só devolve o que o jogador pediu, e a cena faz.
"""

from enum import Enum

import pygame

from jogo.nucleo.som import som

PASSO_VOLUME = 0.1


class Pedido(Enum):
    """O que o jogador pediu no menu (a cena decide o que fazer)."""

    CONTINUAR = "continuar"
    TROCAR = "trocar"
    TITULO = "titulo"


OPCOES = ["Continuar", "Música", "Efeitos", "Trocar de personagem", "Voltar ao título"]
TECLAS_CIMA = (pygame.K_UP, pygame.K_w)
TECLAS_BAIXO = (pygame.K_DOWN, pygame.K_s)
TECLAS_MENOS = (pygame.K_LEFT, pygame.K_a)
TECLAS_MAIS = (pygame.K_RIGHT, pygame.K_d)
TECLAS_CONFIRMAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
TECLAS_FECHAR = (pygame.K_ESCAPE, pygame.K_p)


class MenuPausa:
    def __init__(self, cores: dict):
        self.cores = cores
        self.selecionado = 0
        self.fonte_titulo = pygame.font.Font(None, 56)
        self.fonte = pygame.font.Font(None, 34)

    def atualizar(self, eventos: list[pygame.event.Event]) -> Pedido | None:
        for e in eventos:
            if e.type != pygame.KEYDOWN:
                continue
            if e.key in TECLAS_FECHAR:
                return Pedido.CONTINUAR
            if e.key in TECLAS_CIMA:
                self.selecionado = (self.selecionado - 1) % len(OPCOES)
                som.tocar("interface/mover")
            elif e.key in TECLAS_BAIXO:
                self.selecionado = (self.selecionado + 1) % len(OPCOES)
                som.tocar("interface/mover")
            elif e.key in TECLAS_MENOS + TECLAS_MAIS:
                self._mudar_volume(-1 if e.key in TECLAS_MENOS else 1)
            elif e.key in TECLAS_CONFIRMAR:
                pedido = {0: Pedido.CONTINUAR, 3: Pedido.TROCAR, 4: Pedido.TITULO}.get(
                    self.selecionado
                )
                if pedido is not None:
                    som.tocar("interface/confirmar")
                    return pedido
        return None

    def _mudar_volume(self, sinal: int) -> None:
        if self.selecionado not in (1, 2):
            return
        musica, efeitos = som.volume_musica, som.volume_efeitos
        if self.selecionado == 1:
            musica += sinal * PASSO_VOLUME
        else:
            efeitos += sinal * PASSO_VOLUME
        som.definir_volumes(musica, efeitos)
        som.tocar("interface/mover")  # dá para ouvir o volume novo dos efeitos

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface) -> None:
        tela.fill((90, 90, 100), special_flags=pygame.BLEND_RGB_MULT)  # a fase escurecida
        largura, altura = tela.get_size()
        caixa = pygame.Rect(0, 0, 420, 330)
        caixa.center = (largura // 2, altura // 2)
        pygame.draw.rect(tela, self.cores["caixa"], caixa)
        pygame.draw.rect(tela, self.cores["destaque"], caixa, width=3)
        titulo = self.fonte_titulo.render("Pausa", True, self.cores["destaque"])
        tela.blit(titulo, titulo.get_rect(center=(caixa.centerx, caixa.top + 42)))
        for i, texto in enumerate(OPCOES):
            if i == 1:
                texto = f"Música:  < {round(som.volume_musica * 100)}% >"
            elif i == 2:
                texto = f"Efeitos:  < {round(som.volume_efeitos * 100)}% >"
            escolhida = i == self.selecionado
            cor = self.cores["destaque"] if escolhida else self.cores["texto"]
            imagem = self.fonte.render(("> " if escolhida else "") + texto, True, cor)
            tela.blit(imagem, imagem.get_rect(center=(caixa.centerx, caixa.top + 100 + i * 42)))
