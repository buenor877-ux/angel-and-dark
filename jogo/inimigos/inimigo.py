"""O que todo inimigo tem em comum: corpo, gravidade, território, levar pisão e ser derrotado.

Cada inimigo (javali, planta, vespa...) herda desta classe e só escreve o próprio
comportamento em `pensar()`. É a mesma ideia de Angel e Dark herdando de Personagem.
"""

import math
import random

import pygame

from jogo.nucleo import config
from jogo.personagens.sprites import folha

COR_CHAVE = (255, 0, 255)
TEMPO_VOO = 0.9  # arremessado pelo soco: voa girando este tempo antes de sumir
TEMPO_SUGADO = 0.35  # sugado pelo buraco negro: encolhe girando este tempo


def carregar_config(chave: str) -> dict:
    """Junta o bloco [geral] com o bloco do inimigo; o do inimigo vence."""
    dados = config.carregar("inimigos")
    return {**dados["geral"], **dados[chave]}


class Inimigo:
    chave = ""  # nome do bloco em config/inimigos.toml
    nascido = False  # True: nasceu durante a fase (o pedaço de um golem), não veio do Tiled

    def __init__(self, cfg: dict, area: pygame.Rect, propriedades: dict | None = None):
        self.cfg = cfg
        self.area = pygame.Rect(area)  # território: não sai daqui
        self.folha = folha(self.chave, "inimigos")  # None: desenha o retângulo (sem sprite)
        # Propriedades do objeto no Tiled (ex.: olhando = "direita"). Opcional.
        self.propriedades = dict(propriedades or {})
        self.cor = tuple(cfg["cor"])
        self.rect = pygame.Rect(0, 0, cfg["largura"], cfg["altura"])
        self.reiniciar()

    @classmethod
    def criar(cls, area: pygame.Rect, propriedades: dict | None = None) -> "Inimigo":
        return cls(carregar_config(cls.chave), area, propriedades)

    def reiniciar(self) -> None:
        """Volta para o meio do território, vivo e olhando para a esquerda."""
        self.rect.midbottom = self.area.midbottom
        self.x, self.y = float(self.rect.x), float(self.rect.y)
        self.vel_x = 0.0
        self.vel_y = 0.0
        # 1 = direita, -1 = esquerda. O padrão é a esquerda, porque o jogador vem de lá;
        # no Tiled dá para trocar com a propriedade olhando = "direita".
        self.olhando = 1 if self.propriedades.get("olhando") == "direita" else -1
        self.no_chao = False
        self.bateu = False  # bateu em parede ou no fim do território neste quadro
        self.tempo_derrotado = 0.0
        self.derrotado = False
        # Projéteis que o inimigo acabou de atirar. A cena recolhe e cuida deles
        # (assim a semente continua voando mesmo depois que a planta é derrotada).
        self.disparos: list = []
        self.sons: list[str] = []  # a cena recolhe e toca (Parte 16)
        # Inimigos que acabaram de nascer deste (os pedaços do golem, Parte 29): a cena recolhe.
        self.nascidos: list = []
        # Como ele caiu (Parte 12): None = pisão; senão, voou longe ou foi sugado.
        self.voo = None  # [vel_x, vel_y] do arremesso
        self.sugado_para = None  # (x, y) do centro do buraco negro
        self.puxao = None  # (x, y, força 0 a 1): sendo puxado agora (só muda o desenho)
        self.tostado = False  # acertado pelo raio do Dark (Parte 14)
        self.tempo_animacao = 0.0  # relógio dos quadros do sprite (Parte 15)

    @property
    def vivo(self) -> bool:
        """Ainda participa da fase (machuca e pode ser pisado)."""
        return not self.derrotado

    @property
    def piscando_dano(self) -> bool:
        """Logo depois do pisão: o corpo inteiro fica branco antes de amassar."""
        if not self.derrotado:
            return False
        return self.cfg["tempo_derrotado"] - self.tempo_derrotado < self.cfg["tempo_piscar_dano"]

    @property
    def sumiu(self) -> bool:
        """Já acabou a animação de amassado: não precisa mais desenhar."""
        return self.derrotado and self.tempo_derrotado <= 0

    # ---------- atualização ----------

    def atualizar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.puxao = None  # o buraco negro marca de novo, se ainda estiver puxando
        self.tempo_animacao += dt
        if self.derrotado:
            self.tempo_derrotado = max(0.0, self.tempo_derrotado - dt)
            if self.voo is not None:  # voa em arco, atravessando tudo, até sumir
                self.voo[1] += self.cfg["gravidade"] * dt
                self.x += self.voo[0] * dt
                self.y += self.voo[1] * dt
                self.rect.topleft = (round(self.x), round(self.y))
            elif self.tostado:  # tostado no ar (a vespa): cai até o chão
                self._cair_tostado(dt, solidos)
            return
        self.pensar(dt, solidos, alvo)
        self._mover(dt, solidos)

    def _cair_tostado(self, dt: float, solidos: list[pygame.Rect]) -> None:
        self.vel_y = min(self.vel_y + self.cfg["gravidade"] * dt, self.cfg["velocidade_queda_max"])
        self.y += self.vel_y * dt
        self.rect.y = round(self.y)
        for chao in solidos:
            if self.rect.colliderect(chao):
                self.rect.bottom = chao.top
                self.y = float(self.rect.y)
                self.vel_y = 0.0

    def pensar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        """Decide `vel_x` e `olhando`. Cada inimigo escreve o seu."""

    def _mover(self, dt: float, solidos: list[pygame.Rect]) -> None:
        """Anda e cai como o personagem, mas guarda se bateu (`bateu`)."""
        self.bateu = False
        self.x += self.vel_x * dt
        self.rect.x = round(self.x)
        for p in solidos:
            if self.rect.colliderect(p):
                if self.vel_x > 0:
                    self.rect.right = p.left
                elif self.vel_x < 0:
                    self.rect.left = p.right
                self.bateu = True
        # O território também funciona como parede.
        if self.rect.left < self.area.left:
            self.rect.left = self.area.left
            self.bateu = True
        elif self.rect.right > self.area.right:
            self.rect.right = self.area.right
            self.bateu = True
        self.x = float(self.rect.x)

        self.vel_y = min(self.vel_y + self.cfg["gravidade"] * dt, self.cfg["velocidade_queda_max"])
        self.y += self.vel_y * dt
        self.rect.y = round(self.y)
        self.no_chao = False
        for p in solidos:
            if self.rect.colliderect(p) and self.vel_y > 0:
                self.rect.bottom = p.top
                self.no_chao = True
                self.vel_y = 0.0
        if not self.no_chao and self.rect.move(0, 1).collidelist(solidos) != -1:
            self.no_chao = True
            self.vel_y = 0.0
        self.y = float(self.rect.y)

    def tem_chao_a_frente(self, solidos: list[pygame.Rect]) -> bool:
        """Olha um pixel à frente do pé: se não tem chão ali, é borda (buraco ou água)."""
        x = self.rect.right if self.olhando > 0 else self.rect.left - 1
        return pygame.Rect(x, self.rect.bottom, 1, 2).collidelist(solidos) != -1

    def chega_na_borda(self, solidos: list[pygame.Rect]) -> bool:
        """Borda do chão, parede ou fim do território logo à frente."""
        if not self.tem_chao_a_frente(solidos):
            return True
        frente = self.rect.move(self.olhando * 2, -1)
        if frente.collidelist(solidos) != -1:
            return True
        return frente.left < self.area.left or frente.right > self.area.right

    # ---------- contato com o jogador ----------

    def foi_pisado(self, pes_antes: float, vel_y: float, rect: pygame.Rect) -> bool:
        """O jogador caiu em cima? Vindo de cima e descendo; de lado não vale."""
        if not self.vivo or not rect.colliderect(self.rect) or vel_y <= 0:
            return False
        return pes_antes <= self.rect.top + self.cfg["tolerancia_pisao"]

    def derrotar(self) -> None:
        self.derrotado = True
        self.tempo_derrotado = self.cfg["tempo_derrotado"]
        self.vel_x = 0.0

    def levar_golpe(
        self, dano: int, arremesso=None, sugar_para=None, tostar=False, direcao=None
    ) -> None:
        """Acertado por um ataque de Angel ou Dark. Os inimigos comuns caem com 1 golpe,
        como no pisão. Quem tem vida (o sub-chefe) desconta o `dano`.

        `arremesso` = (vel_x, vel_y): o soco da Angel joga longe.
        `sugar_para` = (x, y): o buraco negro do Dark suga para o centro.
        `tostar` = True: o raio do Dark deixa tostado (choque, preto, fumaça, cinza).
        `direcao` = para onde o golpe ia (1 ou -1): o escudo do cavaleiro usa (Parte 22).
        """
        self.derrotar()
        som = "inimigos/pisao"  # a luz da Angel: cai como no pisão
        if arremesso is not None:
            som = "inimigos/arremessado"
            self.voo = list(arremesso)
            self.tempo_derrotado = TEMPO_VOO
        elif sugar_para is not None:
            self.sugado_para = sugar_para
            self.tempo_derrotado = TEMPO_SUGADO
            som = "inimigos/sugado"
        elif tostar:
            som = "inimigos/tostado"
            self.tostado = True
            self.vel_y = 0.0  # se estava voando, começa a cair daqui
            self.tempo_derrotado = self.cfg["tempo_tostado"]
        self.sons.append(som)

    def machuca(self, rect: pygame.Rect) -> bool:
        return self.vivo and rect.colliderect(self.rect)

    # ---------- desenho ----------

    def cor_atual(self) -> tuple:
        return self.cor

    def deslocamento_desenho(self) -> int:
        """Tremida do desenho (o corpo não se mexe)."""
        return 0

    # ---------- sprite (Parte 15) ----------

    def animacao(self) -> tuple[str, int] | None:
        """Qual quadro do sprite mostrar: (animação, número). Cada inimigo escolhe o seu."""
        return None

    def quadro_sprite(self) -> pygame.Surface | None:
        anim = self.animacao() if self.folha is not None else None
        if anim is None:
            return None
        return self.folha.quadro(anim[0], anim[1], self.olhando)

    def onde_desenhar(self, quadro: pygame.Surface, rect: pygame.Rect) -> pygame.Rect:
        """Os pés do sprite nos pés do corpo (quem voa centraliza)."""
        return quadro.get_rect(midbottom=rect.midbottom)

    @property
    def avisando(self) -> bool:
        """Vai atacar agora: o sprite pisca vermelho (vermelho = "vou atacar")."""
        return False

    def _desenhar_sprite(self, tela: pygame.Surface, rect: pygame.Rect, quadro) -> None:
        lugar = self.onde_desenhar(quadro, rect)
        if self.avisando and int(self.tempo_animacao * 16) % 2 == 0:
            anim, i = self.animacao()
            sil = self.folha.silhueta(anim, i, self.olhando, tuple(self.cfg["cor_aviso"]))
            tela.blit(quadro, lugar)
            sil.set_alpha(110)
            tela.blit(sil, lugar)
            sil.set_alpha(None)
            return
        tela.blit(quadro, lugar)

    def _imagem_corpo(self) -> pygame.Surface:
        """O corpo desenhado numa imagem à parte, para poder girar e esticar."""
        quadro = self.quadro_sprite()
        if quadro is not None:
            return quadro
        imagem = pygame.Surface(self.rect.size)
        imagem.fill(COR_CHAVE)
        imagem.set_colorkey(COR_CHAVE)
        r = imagem.get_rect()
        pygame.draw.rect(imagem, self.cor_atual(), r)
        self.desenhar_detalhes(imagem, r)
        return imagem

    def _desenhar_transformado(self, tela, centro, angulo: float, esc_x: float, esc_y: float):
        imagem = self._imagem_corpo()
        w = max(1, round(imagem.get_width() * esc_x))
        h = max(1, round(imagem.get_height() * esc_y))
        imagem = pygame.transform.rotate(pygame.transform.scale(imagem, (w, h)), angulo)
        tela.blit(imagem, imagem.get_rect(center=centro))

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        if self.sumiu:
            return
        rect = camera.na_tela(self.rect)
        if self.voo is not None:  # arremessado: gira enquanto voa
            angulo = (TEMPO_VOO - self.tempo_derrotado) * 720 * (1 if self.voo[0] < 0 else -1)
            self._desenhar_transformado(tela, rect.center, angulo, 1, 1)
            return
        if self.sugado_para is not None:  # sugado: encolhe girando e vai para o centro
            p = 1 - self.tempo_derrotado / TEMPO_SUGADO
            cx, cy = self.sugado_para
            alvo = (cx - round(camera.x), cy - round(camera.y))
            centro = (
                round(rect.centerx + (alvo[0] - rect.centerx) * p),
                round(rect.centery + (alvo[1] - rect.centery) * p),
            )
            self._desenhar_transformado(tela, centro, p * 540, (1 - p) * 1.6, (1 - p) * 0.5)
            return
        if self.tostado:
            self._desenhar_tostado(tela, rect)
            return
        if self.puxao is not None and not self.derrotado:  # sendo puxado: estica e treme
            cx, cy, forca = self.puxao
            dx, dy = cx - self.rect.centerx, cy - self.rect.centery
            angulo = -math.degrees(math.atan2(dy, dx)) * forca * 0.5
            tremida = round(math.sin(self.tempo_derrotado + forca * 40) * 3 * forca)
            centro = (rect.centerx + tremida, rect.centery)
            self._desenhar_transformado(tela, centro, angulo, 1 + 0.6 * forca, 1 - 0.45 * forca)
            return
        quadro = self.quadro_sprite()
        if quadro is not None:
            self._desenhar_com_sprite(tela, rect, quadro)
            return
        if self.piscando_dano:  # branco = levou dano (vermelho é só para "vou atacar")
            # Pisca branco/marrom 20 vezes por segundo: assim não se confunde com a Angel,
            # que também é branca por enquanto.
            branco = int(self.tempo_derrotado * 40) % 2 == 0
            pygame.draw.rect(tela, tuple(self.cfg["cor_dano"]) if branco else self.cor, rect)
            return
        if self.derrotado:  # amassado: um terço da altura, grudado no chão
            rect = pygame.Rect(rect.x, rect.bottom - rect.height // 3, rect.width, rect.height // 3)
            pygame.draw.rect(tela, self.cor, rect)
            return
        rect = self.forma_desenho(rect)
        pygame.draw.rect(tela, self.cor_atual(), rect)
        self.desenhar_detalhes(tela, rect)

    def _desenhar_com_sprite(self, tela, rect: pygame.Rect, quadro: pygame.Surface) -> None:
        """Os mesmos estados do desenho por código, agora com o sprite."""
        if self.piscando_dano:  # pisado: pisca branco
            if int(self.tempo_derrotado * 40) % 2 == 0:
                anim, i = self.animacao()
                quadro = self.folha.silhueta(anim, i, self.olhando, tuple(self.cfg["cor_dano"]))
            tela.blit(quadro, self.onde_desenhar(quadro, rect))
            return
        if self.derrotado:  # amassado: um terço da altura, grudado no chão
            w, h = quadro.get_size()
            amassado = pygame.transform.scale(quadro, (w + 6, max(1, h // 3)))
            tela.blit(amassado, amassado.get_rect(midbottom=rect.midbottom))
            return
        self._desenhar_sprite(tela, self.forma_desenho(rect), quadro)

    def _desenhar_tostado(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """Tostado pelo raio: choque roxo, o corpo fica preto e fumegando, e vira cinza.

        p vai de 0 (acabou de levar o raio) a 1 (sumiu):
        - até 0,3: o choque (o corpo treme e pisca com faíscas roxas);
        - o corpo escurece até a cor de tostado e a fumaça sobe o tempo todo;
        - depois de 0,6: desmancha em cinza, de cima para baixo.
        """
        p = 1 - self.tempo_derrotado / self.cfg["tempo_tostado"]
        sorteio = random.Random(int(p * 40))  # mesmo instante = mesmo desenho
        corpo = self._imagem_corpo().copy()
        forma = pygame.mask.from_surface(corpo)  # antes de escurecer: onde há corpo
        escuro = min(1.0, p / 0.3)
        tom = [round(255 + (c - 255) * escuro) for c in self.cfg["cor_tostado"]]
        corpo.fill(tom, special_flags=pygame.BLEND_MULT)  # escurece a cor de cada pixel
        imagem = pygame.Surface(corpo.get_size())
        imagem.fill(COR_CHAVE)
        imagem.set_colorkey(COR_CHAVE)
        forma.to_surface(imagem, setsurface=corpo, unsetcolor=None)
        sobra = 1.0 if p < 0.6 else max(0.0, 1 - (p - 0.6) / 0.4)  # o que resta do corpo
        w, h = imagem.get_size()
        altura = max(1, round(h * sobra))
        corte = pygame.Rect(0, h - altura, w, altura)
        tremida = sorteio.randint(-2, 2) if p < 0.3 else 0
        tela.blit(imagem, (rect.centerx - w // 2 + tremida, rect.bottom - altura), corte)
        if p < 0.3:  # faíscas do choque, no roxo do raio
            for _ in range(3):
                x = rect.x + sorteio.randint(0, rect.width)
                y = rect.y + sorteio.randint(0, rect.height)
                pontos = [(x, y)]
                for _ in range(3):
                    x += sorteio.randint(-8, 8)
                    y += sorteio.randint(-8, 8)
                    pontos.append((x, y))
                pygame.draw.lines(tela, (190, 120, 255), False, pontos, 2)
        if p >= 0.6:  # pilha de cinza no chão
            cinza = pygame.Rect(0, 0, rect.width + 6, 4)
            cinza.midbottom = rect.midbottom
            pygame.draw.ellipse(tela, self.cfg["cor_fumaca"], cinza)
        for i in range(3):  # fumaça: bolinhas cinza subindo e crescendo
            subida = (p * 1.4 + i * 0.33) % 1.0
            raio = round(3 + subida * 6)
            x = rect.centerx + (i - 1) * 8 + round(math.sin((p + i) * 9) * 3)
            y = rect.bottom - altura - round(subida * 34)
            pygame.draw.circle(tela, self.cfg["cor_fumaca"], (x, y), raio)

    def forma_desenho(self, rect: pygame.Rect) -> pygame.Rect:
        """Onde e de que tamanho desenhar (tremida, inchaço). O corpo de verdade não muda."""
        return rect.move(self.deslocamento_desenho(), 0)

    def desenhar_detalhes(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """O que vai por cima do retângulo: olho, presa, listras... Cada inimigo faz o seu."""
        olho = rect.right - 14 if self.olhando > 0 else rect.left + 10
        pygame.draw.rect(tela, (20, 20, 20), (olho, rect.top + 6, 4, 4))
