"""HUD: o que fica fixo na tela (corações, vidas, energia, orbes, secretos, nome da fase).

HUD vem de "heads-up display", o painel que o jogador vê por cima do jogo.
"""

from pathlib import Path

import pygame

RAIZ = Path(__file__).resolve().parents[2]


class Hud:
    def __init__(self, cfg: dict, cores: dict, imagem_orbe: pygame.Surface | None = None):
        """cfg vem de config/jogo.toml, bloco [hud]."""
        self.cores = cores
        folha = pygame.image.load(str(RAIZ / cfg["imagem"])).convert_alpha()
        t, esc = cfg["tamanho_bloco"], cfg["escala"]
        colunas = folha.get_width() // t

        def icone(indice: int) -> pygame.Surface:
            x, y = (indice % colunas) * t, (indice // colunas) * t
            return pygame.transform.scale(folha.subsurface((x, y, t, t)), (t * esc, t * esc))

        self.coracao_cheio = icone(cfg["coracao_cheio"])
        self.coracao_vazio = icone(cfg["coracao_vazio"])
        self.secreto_achado = icone(cfg["secreto"])
        # Secreto que falta: o mesmo desenho, cinza (como a bandeira apagada).
        self.secreto_faltando = pygame.transform.grayscale(self.secreto_achado)
        self.imagem_orbe = imagem_orbe
        self.fonte = pygame.font.Font(None, 30)
        self.fonte_pequena = pygame.font.Font(None, 22)

    def _texto(self, texto: str, fonte: pygame.font.Font, cor=None) -> pygame.Surface:
        return fonte.render(texto, True, cor or self.cores["texto_fase"], self.cores["caixa"])

    def desenhar(
        self,
        tela: pygame.Surface,
        vida,
        titulo: str,
        ajuda: str,
        placar=None,
        energia=None,
        cor_energia=(200, 200, 200),
        chefe=None,
    ) -> None:
        x, y = 12, 10
        lado = self.coracao_cheio.get_width()
        for i in range(vida.max_coracoes):
            icone = self.coracao_cheio if i < vida.coracoes else self.coracao_vazio
            tela.blit(icone, (x + i * (lado + 4), y))

        texto_vidas = self._texto(f"Vidas: {vida.vidas}", self.fonte)
        tela.blit(texto_vidas, (x + vida.max_coracoes * (lado + 4) + 12, y + 6))

        topo_texto = y + lado + 8
        if energia is not None:
            largura = vida.max_coracoes * (lado + 4) - 4
            self._desenhar_energia(
                tela, energia, cor_energia, pygame.Rect(x, y + lado + 6, largura, 10)
            )
            topo_texto += 16
        for i, linha in enumerate((titulo, *ajuda.split("\n"))):
            tela.blit(self._texto(linha, self.fonte_pequena), (x, topo_texto + i * 20))

        if placar is not None:
            self._desenhar_placar(tela, placar, lado)
        if chefe is not None:
            self._desenhar_chefe(tela, chefe)

    def _desenhar_energia(self, tela: pygame.Surface, energia, cor, caixa: pygame.Rect) -> None:
        """Barra de energia: moldura escura, cheia na cor do personagem.
        Tentou atacar sem energia: a moldura pisca vermelha."""
        aviso = energia.avisando and int(energia.tempo_aviso * 12) % 2 == 0
        pygame.draw.rect(tela, (220, 60, 60) if aviso else self.cores["caixa"], caixa.inflate(4, 4))
        pygame.draw.rect(tela, (60, 60, 72), caixa)
        cheia = caixa.copy()
        cheia.width = round(caixa.width * energia.fracao)
        if cheia.width:
            pygame.draw.rect(tela, cor, cheia)

    def _desenhar_chefe(self, tela: pygame.Surface, chefe) -> None:
        """Barra de vida do sub-chefe, no alto e no meio da tela, com a marca da 2ª etapa."""
        caixa = pygame.Rect(0, 0, 360, 14)
        caixa.midtop = (tela.get_width() // 2, 44)
        nome = self._texto(chefe.nome, self.fonte_pequena)
        tela.blit(nome, nome.get_rect(midbottom=(caixa.centerx, caixa.top - 4)))
        pygame.draw.rect(tela, self.cores["caixa"], caixa.inflate(4, 4))
        pygame.draw.rect(tela, (60, 60, 72), caixa)
        cheia = caixa.copy()
        cheia.width = round(caixa.width * chefe.vida / chefe.vida_max)
        if cheia.width:
            pygame.draw.rect(tela, (170, 60, 190), cheia)
        meio = caixa.centerx  # metade da vida: a árvore muda de padrão
        pygame.draw.line(tela, (255, 255, 255), (meio, caixa.top - 3), (meio, caixa.bottom + 2), 2)

    def _desenhar_placar(self, tela: pygame.Surface, placar, lado: int) -> None:
        """No canto direito: os secretos (achados coloridos, faltando em cinza) e as orbes."""
        direita, y = tela.get_width() - 12, 10
        for i in reversed(range(placar.total_secretos)):
            icone = self.secreto_achado if i < placar.secretos else self.secreto_faltando
            direita -= lado
            tela.blit(icone, (direita, y))
            direita -= 2

        direita -= 14
        texto = self._texto(f"{placar.orbes:>2}/{placar.por_vida}", self.fonte)
        direita -= texto.get_width()
        tela.blit(texto, (direita, y + 6))
        if self.imagem_orbe is not None:
            direita -= self.imagem_orbe.get_width() + 6
            tela.blit(
                self.imagem_orbe, (direita, y + lado // 2 - self.imagem_orbe.get_height() // 2)
            )
