"""Orbe e item secreto: onde estão, se já foram pegos e como aparecem.

A fase só guarda os LUGARES (vindos do Tiled). Quem cria os itens é a cena,
igual aos inimigos. Pegar um item não o apaga da lista: ele só fica `coletado`
e para de ser desenhado. Por isso morrer e voltar ao checkpoint não traz o item
de volta: a lista é a mesma até a cena acabar (Game Over cria uma cena nova).
"""

import math

import pygame

COR_CHAVE = (255, 0, 255)  # "vazio" das imagens desenhadas aqui (sem alfa por pixel)


def desenhar_orbe(cfg: dict) -> pygame.Surface:
    """Desenha a orbe UMA vez: contorno escuro, corpo dourado e um reflexo claro."""
    r = cfg["raio"]
    lado = 2 * r + 3
    imagem = pygame.Surface((lado, lado))
    imagem.fill(COR_CHAVE)
    centro = (lado // 2, lado // 2)
    pygame.draw.circle(imagem, cfg["cor_borda"], centro, r + 1)
    pygame.draw.circle(imagem, cfg["cor"], centro, r - 1)
    pygame.draw.circle(imagem, cfg["cor_brilho"], (centro[0] - r // 3, centro[1] - r // 3), r // 3)
    imagem.set_colorkey(COR_CHAVE, pygame.RLEACCEL)
    return imagem


def _balanco(tempo: float, fase: float, cfg: dict) -> int:
    return round(math.sin(tempo * cfg["velocidade_balanco"] + fase) * cfg["balanco"])


class Orbe:
    def __init__(self, centro: tuple[int, int], cfg: dict, imagem: pygame.Surface):
        self.cfg = cfg
        self.rect = pygame.Rect(0, 0, cfg["area"], cfg["area"])
        self.rect.center = centro
        self.imagem = imagem
        self.coletado = False
        # Vizinhas balançam um pouco defasadas: a fileira parece uma onda.
        self.fase = centro[0] * 0.02

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        if self.coletado:
            return
        pos = camera.na_tela(self.rect).center
        tela.blit(
            self.imagem,
            self.imagem.get_rect(center=(pos[0], pos[1] + _balanco(tempo, self.fase, self.cfg))),
        )


class Secreto:
    def __init__(self, numero: int, rect: pygame.Rect, cfg: dict, imagem: pygame.Surface | None):
        self.numero = numero  # 1, 2 ou 3, da esquerda para a direita
        self.cfg = cfg
        self.rect = rect
        self.imagem = imagem
        self.coletado = False

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        if self.coletado:
            return
        na_tela = camera.na_tela(self.rect).move(0, _balanco(tempo, self.numero, self.cfg))
        if self.imagem is not None:
            tela.blit(self.imagem, self.imagem.get_rect(center=na_tela.center))
        else:  # fases de teste, sem arte
            pygame.draw.rect(tela, (120, 200, 255), na_tela)

    def desenhar_brilho(self, tela: pygame.Surface, camera, tempo: float) -> None:
        """Faísca que pisca de vez em quando. É desenhada POR CIMA da folhagem:
        é a pista de que tem algo escondido ali."""
        if self.coletado or (tempo % self.cfg["brilho_a_cada"]) > 0.18:
            return
        x, y = camera.na_tela(self.rect).topright
        x, y = x - 6, y + 6
        cor = (255, 255, 255)
        pygame.draw.line(tela, cor, (x - 5, y), (x + 5, y), 2)
        pygame.draw.line(tela, cor, (x, y - 5), (x, y + 5), 2)
