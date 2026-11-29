"""Galho podre: aguenta um instante. Pisou, ele treme, cai e, depois de um tempo, volta.

Como o galho comum, ele é "de mão única": dá para subir nele atravessando por baixo.
O tremor é o aviso (regra do jogo: todo perigo avisa antes).
"""

from enum import Enum

import pygame


class EstadoGalho(Enum):
    FIRME = "firme"
    TREMENDO = "tremendo"  # já foi pisado: vai cair
    CAIDO = "caido"  # caindo ou fora do lugar; volta depois de `tempo_volta`


def escurecer(imagem: pygame.Surface, cor) -> pygame.Surface:
    """Cópia mais escura da imagem (o galho comum, com cara de podre).

    Escurecer tudo mudaria também a cor-chave (o rosa do "vazio"), e o vazio
    apareceria. Por isso a máscara: só os pixels do desenho recebem a cor escura.
    """
    chave = imagem.get_colorkey()
    mascara = pygame.mask.from_surface(imagem)  # respeita a cor-chave
    escura = imagem.copy()
    escura.set_colorkey(None)
    escura.fill(cor, special_flags=pygame.BLEND_MULT)
    if chave is None:
        return escura
    resultado = pygame.Surface(imagem.get_size())
    mascara.to_surface(resultado, setsurface=escura, unsetcolor=chave)
    resultado.set_colorkey(chave, pygame.RLEACCEL)
    return resultado


class GalhoPodre:
    def __init__(self, rect: pygame.Rect, cfg: dict, imagem: pygame.Surface | None = None):
        self.rect = rect
        self.cfg = cfg
        # O desenho vem do Tiled (blocos de galho comum) e fica mais escuro aqui.
        self.imagem = escurecer(imagem, cfg["escurecer"]) if imagem is not None else None
        self.reiniciar()

    def reiniciar(self) -> None:
        self.estado = EstadoGalho.FIRME
        self.tempo = 0.0
        self.queda = 0.0  # px que já desceu caindo (só para o desenho)
        self.vel_queda = 0.0

    @property
    def firme(self) -> bool:
        """Dá para pisar? (Tremendo ainda aguenta.)"""
        return self.estado != EstadoGalho.CAIDO

    def atualizar(self, dt: float, pisado: bool) -> None:
        if self.estado == EstadoGalho.FIRME:
            if pisado:
                self.estado = EstadoGalho.TREMENDO
                self.tempo = 0.0
        elif self.estado == EstadoGalho.TREMENDO:
            self.tempo += dt
            if self.tempo >= self.cfg["tempo_tremendo"]:
                self.estado = EstadoGalho.CAIDO
                self.tempo = 0.0
        else:
            self.tempo += dt
            self.vel_queda += self.cfg["gravidade_queda"] * dt
            self.queda += self.vel_queda * dt
            if self.tempo >= self.cfg["tempo_volta"]:
                self.reiniciar()

    def desenhar(self, tela: pygame.Surface, camera, cor_teste=(150, 110, 80)) -> None:
        na_tela = camera.na_tela(self.rect)
        if self.estado == EstadoGalho.TREMENDO:
            lado = 1 if int(self.tempo * 30) % 2 else -1  # sacode 15 vezes por segundo
            na_tela.x += lado * self.cfg["tremor"]
        elif self.estado == EstadoGalho.CAIDO:
            if self.queda > tela.get_height():  # já saiu da tela: nem desenha
                return
            na_tela.y += round(self.queda)
        if self.imagem is not None:
            tela.blit(self.imagem, na_tela)
        else:  # fases de teste, sem arte
            pygame.draw.rect(tela, cor_teste, na_tela)
