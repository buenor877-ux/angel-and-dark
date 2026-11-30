"""Tela de escolha de personagem: Angel ou Dark (Parte 18: com os sprites).

Cada um num cartão: o sprite grande (o escolhido corre, o outro respira), o nome,
uma frase sobre ele e os 4 poderes com as teclas. Esc volta para o título.

Parte 21: em cima, a fase. Setas para cima e para baixo trocam entre as fases já
liberadas (uma fase libera quando a anterior foi concluída, com qualquer um).
"""

import pygame

from jogo.cenas.cena import Cena
from jogo.cenas.cena_titulo import COR_ANGEL, COR_DARK, texto_com_contorno
from jogo.cenas.vitrine import FundoAndando, Vitrine
from jogo.fases.carregador_fases import PASTA_MAPAS
from jogo.nucleo import config
from jogo.nucleo.save import formatar_tempo
from jogo.nucleo.som import som
from jogo.personagens.angel import Angel
from jogo.personagens.dark import Dark
from jogo.personagens.habilidades.efeitos import brilho

OPCOES = [Angel, Dark]
CORES = {Angel: COR_ANGEL, Dark: COR_DARK}

AJUDA = "Setas: escolher   Enter/Espaço: jogar   Esc: voltar"
TECLAS_PODERES = ("J/Z", "K/X", "L/Shift", "S/Baixo")

TECLAS_ESQUERDA = (pygame.K_LEFT, pygame.K_a)
TECLAS_DIREITA = (pygame.K_RIGHT, pygame.K_d)
TECLAS_FASE = {pygame.K_UP: -1, pygame.K_w: -1, pygame.K_DOWN: 1, pygame.K_s: 1}
TECLAS_CONFIRMAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

LARGURA_CARTAO, ALTURA_CARTAO = 380, 420


class CenaEscolha(Cena):
    def __init__(self, jogo, selecionado: int = 0, fase: str | None = None):
        super().__init__(jogo)
        self.selecionado = selecionado
        self.cores = {k: tuple(v) for k, v in jogo.cfg["cores"].items()}
        self.fundo = FundoAndando(jogo)
        self.vitrines = [Vitrine(classe) for classe in OPCOES]
        self.amostras = [v.amostra for v in self.vitrines]
        self.fonte_titulo = pygame.font.Font(None, 48)
        self.fonte_nome = pygame.font.Font(None, 44)
        self.fonte = pygame.font.Font(None, 24)
        cfg = config.carregar("personagens")
        self.descricoes = [cfg[classe.chave].get("descricao", "") for classe in OPCOES]
        self.titulo = texto_com_contorno(
            self.fonte_titulo, "Escolha seu personagem", (255, 255, 255)
        )
        self.ajuda = texto_com_contorno(self.fonte, AJUDA, (220, 220, 230), borda=2)
        self.tempo = 0.0
        self.nomes_fases = {k: v.get("nome", k) for k, v in config.carregar("fases").items()}
        self.fases = self.fases_liberadas()
        self.fase = fase if fase in self.fases else self.fases[-1]  # a mais nova liberada
        som.musica(jogo.cfg["mapa"]["fase_inicial"])  # a música da Floresta já no menu

    @property
    def nome_fase(self) -> str:
        return self.nomes_fases.get(self.fase, self.fase)

    def fases_liberadas(self) -> list[str]:
        """As fases que já dá para jogar: a 1ª sempre; cada outra, se a anterior foi concluída."""
        mapa = self.jogo.cfg["mapa"]
        todas = [
            f
            for f in mapa.get("fases", [mapa["fase_inicial"]])
            if (PASTA_MAPAS / f"{f}.tmx").exists()
        ]
        save = getattr(self.jogo, "save", None)
        liberadas = todas[:1]
        for anterior, fase in zip(todas, todas[1:], strict=False):
            concluida = save is not None and any(
                save.recorde(anterior, c.chave) is not None for c in OPCOES
            )
            if not concluida:
                break
            liberadas.append(fase)
        return liberadas

    @property
    def personagem_escolhido(self):
        return OPCOES[self.selecionado]

    def atualizar(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        self.tempo += dt
        self.fundo.atualizar(dt)
        for e in eventos:
            if e.type != pygame.KEYDOWN:
                continue
            if e.key in TECLAS_ESQUERDA:
                self.selecionado = (self.selecionado - 1) % len(OPCOES)
                som.tocar("interface/mover")
            elif e.key in TECLAS_DIREITA:
                self.selecionado = (self.selecionado + 1) % len(OPCOES)
                som.tocar("interface/mover")
            elif e.key in TECLAS_FASE and len(self.fases) > 1:
                i = (self.fases.index(self.fase) + TECLAS_FASE[e.key]) % len(self.fases)
                self.fase = self.fases[i]
                som.tocar("interface/mover")
            elif e.key in TECLAS_CONFIRMAR:
                som.tocar("interface/confirmar")
                self.jogo.iniciar_fase(self.personagem_escolhido, fase=self.fase)
                return
            elif e.key == pygame.K_ESCAPE:
                self.jogo.ir_para_titulo()
                return

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface) -> None:
        self.fundo.desenhar(tela)
        largura, altura = tela.get_size()
        tela.blit(self.titulo, self.titulo.get_rect(center=(largura // 2, 32)))
        seta = "< {} >" if len(self.fases) > 1 else "{}"
        fase = texto_com_contorno(
            self.fonte, seta.format(f"Fase: {self.nome_fase}"), (255, 230, 150), borda=2
        )
        tela.blit(fase, fase.get_rect(center=(largura // 2, 64)))
        for i in range(len(OPCOES)):
            centro_x = largura // 2 + (i * 2 - 1) * (LARGURA_CARTAO // 2 + 20)
            self._desenhar_cartao(tela, i, centro_x)
        tela.blit(self.ajuda, self.ajuda.get_rect(center=(largura // 2, altura - 24)))

    def _desenhar_cartao(self, tela: pygame.Surface, i: int, centro_x: int) -> None:
        escolhido = i == self.selecionado
        classe = OPCOES[i]
        cor = CORES[classe]
        cartao = pygame.Rect(0, 0, LARGURA_CARTAO, ALTURA_CARTAO)
        cartao.midtop = (centro_x, 80)
        pygame.draw.rect(tela, (20, 16, 30), cartao)
        borda = self.cores["destaque"] if escolhido else (70, 66, 86)
        pygame.draw.rect(tela, borda, cartao, width=4 if escolhido else 2)

        # O personagem: o escolhido corre (com a luz dele atrás); o outro respira.
        pes = (cartao.centerx, cartao.top + 200)
        if escolhido:
            brilho(tela, (pes[0], pes[1] - 80), 110, cor, 0.5)
        anim = "correndo" if escolhido else "parado"
        olhando = 1 if i == 0 else -1  # os dois olham para o meio
        self.vitrines[i].desenhar(tela, pes, anim, self.tempo, olhando)

        nome = self.fonte_nome.render(self.amostras[i].nome, True, cor)
        tela.blit(nome, nome.get_rect(center=(cartao.centerx, cartao.top + 228)))
        frase = self.fonte.render(self.descricoes[i], True, (210, 210, 220))
        tela.blit(frase, frase.get_rect(center=(cartao.centerx, cartao.top + 260)))

        # Os 4 poderes, com a tecla de cada um.
        p = self.amostras[i]
        nomes = [cfg["nome"] for cfg in (*p.ataques, *p.poderes)]
        for k, (tecla, nome_poder) in enumerate(zip(TECLAS_PODERES, nomes, strict=False)):
            y = cartao.top + 292 + k * 26
            tecla_img = self.fonte.render(tecla, True, cor if escolhido else (150, 146, 166))
            tela.blit(tecla_img, tecla_img.get_rect(midright=(cartao.centerx - 10, y)))
            nome_img = self.fonte.render(nome_poder, True, (235, 235, 240))
            tela.blit(nome_img, nome_img.get_rect(midleft=(cartao.centerx + 4, y)))

        # O recorde dele na fase (Parte 20).
        linha = self.fonte.render(self.texto_recorde(classe), True, (190, 186, 206))
        tela.blit(linha, linha.get_rect(center=(cartao.centerx, cartao.bottom - 22)))

    def texto_recorde(self, classe) -> str:
        save = getattr(self.jogo, "save", None)
        r = save.recorde(self.fase, classe.chave) if save is not None else None
        if r is None:
            return f"{self.nome_fase}: ainda não concluída"
        return (
            f"{self.nome_fase}: {formatar_tempo(r['tempo'])}   "
            f"{r['orbes']}/{r.get('total_orbes', '?')} orbes   "
            f"{r['secretos']}/{r.get('total_secretos', '?')} secretos"
        )
