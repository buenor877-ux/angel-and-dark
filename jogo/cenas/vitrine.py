"""Peças das telas de menu (Parte 18): o fundo andando sozinho e os personagens grandes.

- `FundoAndando`: o mesmo fundo em camadas da Floresta, com uma câmera que anda
  devagar sozinha. Escurecido, para o texto do menu aparecer bem.
- `Vitrine`: Angel ou Dark ampliados (3 vezes), parados ou correndo, com o sprite
  da Parte 14. Os quadros ampliados são feitos uma vez e guardados.
"""

import pygame

from jogo.fases.fundo import Fundo
from jogo.nucleo import config


class _CameraMenu:
    def __init__(self, y: float):
        self.x, self.y = 0.0, y


class FundoAndando:
    VELOCIDADE = 28  # px por segundo da câmera de mentira

    def __init__(self, jogo, escurecer: int = 150):
        janela = jogo.cfg["janela"]
        tela = (janela["largura"], janela["altura"])
        cfg = config.carregar("fases")[jogo.cfg["mapa"]["fase_inicial"]]["fundo"]
        cam_y_max = tela[1]  # o fundo como se a câmera estivesse no chão da fase
        self.fundo = Fundo(cfg, tela, cam_y_max)
        self.camera = _CameraMenu(cam_y_max)
        self.escuro = (escurecer, escurecer, escurecer)  # 255 = sem escurecer

    def atualizar(self, dt: float) -> None:
        self.fundo.atualizar(dt)
        self.camera.x += self.VELOCIDADE * dt

    def desenhar(self, tela: pygame.Surface) -> None:
        self.fundo.desenhar(tela, self.camera)
        # Multiplica as cores: escurece sem transparência por pixel (leve na web).
        tela.fill(self.escuro, special_flags=pygame.BLEND_RGB_MULT)


class Vitrine:
    """Um personagem grande para os menus."""

    def __init__(self, classe, escala: int = 3):
        self.amostra = classe.criar((0, 0))
        self.folha = self.amostra.folha
        self.escala = escala
        self._grandes: dict[tuple, pygame.Surface] = {}
        cfg = config.carregar("personagens")["animacao"]
        self.fps = {
            "parado": cfg["quadros_por_segundo_parado"],
            "correndo": cfg["quadros_por_segundo_correndo"],
        }

    def quadro(self, anim: str, tempo: float, olhando: int = 1) -> pygame.Surface | None:
        if self.folha is None:
            return None
        i = int(tempo * self.fps.get(anim, 4)) % self.folha.total(anim)
        chave = (anim, i, olhando)
        if chave not in self._grandes:
            pequeno = self.folha.quadro(anim, i, olhando)
            w, h = pequeno.get_size()
            grande = pygame.transform.scale(pequeno, (w * self.escala, h * self.escala))
            grande.set_colorkey(pequeno.get_colorkey(), pygame.RLEACCEL)
            self._grandes[chave] = grande
        return self._grandes[chave]

    def desenhar(self, tela, pes: tuple[int, int], anim: str, tempo: float, olhando: int = 1):
        """Desenha com os pés em `pes`. Sem sprite, um retângulo da cor do personagem."""
        quadro = self.quadro(anim, tempo, olhando)
        if quadro is None:
            corpo = pygame.Rect(0, 0, 64, 96)
            corpo.midbottom = pes
            pygame.draw.rect(tela, self.amostra.cor, corpo)
            return corpo
        lugar = quadro.get_rect(midbottom=pes)
        tela.blit(quadro, lugar)
        return lugar
