"""Árvore Anciã: o sub-chefe da Floresta (Parte 13, docs/04).

A guardiã da Floresta, corrompida pelo vilão. Ela não anda: fica no fim da arena
e ataca em ritmo, sempre com aviso antes (a regra do jogo):
- **Raízes:** o chão treme embaixo do jogador; um instante depois, uma raiz sai dali.
- **Frutos:** ela balança a copa e joga frutos em arco no jogador.
Ela alterna os dois. Com metade da vida, entra na **2ª etapa**: avisa mais rápido,
solta 2 raízes e 3 frutos de cada vez.

Quando a vida acaba, ela é **purificada**: para de atacar, volta a ficar verde e a
arena abre. Ninguém "mata" a guardiã: o jogador a liberta da corrupção.

Ela aceita os golpes de Angel e Dark pela mesma porta dos inimigos (`levar_golpe`),
mas desconta o dano da vida em vez de cair com 1 golpe.
"""

import math
from enum import Enum

import pygame

from jogo.personagens.sprites import folha
from jogo.projeteis import Projetil


class EstadoChefe(Enum):
    DORMINDO = "dormindo"  # esperando o jogador entrar na arena
    LUTANDO = "lutando"
    PURIFICANDO = "purificando"  # a cena da árvore voltando a ser verde
    PURIFICADA = "purificada"  # acabou: a arena abre


def _misturar(a, b, p: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b, strict=True))


def chao_embaixo(x: float, pes: float, solidos: list[pygame.Rect]) -> float:
    """O topo do primeiro chão embaixo do ponto (x, pes). Sem chão, devolve `pes`."""
    topos = [r.top for r in solidos if r.left <= x < r.right and r.top >= pes - 2]
    return min(topos, default=pes)


class Raiz:
    """Uma raiz: aviso (o chão treme) → sobe → fica em cima (machuca) → volta para o chão."""

    def __init__(self, x: float, base: float, cfg: dict, aviso: float, imagem=None):
        self.x, self.base = x, base
        self.cfg = cfg
        self.aviso = aviso
        self.tempo = 0.0
        self.imagem = imagem  # sprite da raiz (Parte 15); sem ele, um triângulo

    @property
    def ativa(self) -> bool:
        """Já saiu do chão (e machuca)."""
        fim = self.aviso + self.cfg["subida"] + self.cfg["duracao"]
        return self.aviso <= self.tempo < fim

    @property
    def acabou(self) -> bool:
        return self.tempo >= self.aviso + self.cfg["subida"] + self.cfg["duracao"] + 0.15

    @property
    def altura(self) -> int:
        """Altura de agora: 0 no aviso, cresce na subida, e encolhe de volta no fim."""
        cfg = self.cfg
        t = self.tempo - self.aviso
        if t < 0:
            return 0
        if t < cfg["subida"]:
            return round(cfg["altura"] * t / cfg["subida"])
        if t < cfg["subida"] + cfg["duracao"]:
            return cfg["altura"]
        return round(cfg["altura"] * max(0.0, 1 - (t - cfg["subida"] - cfg["duracao"]) / 0.15))

    @property
    def rect(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, self.cfg["largura"], max(1, self.altura))
        r.midbottom = (round(self.x), round(self.base))
        return r

    def atualizar(self, dt: float) -> None:
        self.tempo += dt

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        cx, cy = round(camera.x), round(camera.y)
        x, base = round(self.x) - cx, round(self.base) - cy
        meia = self.cfg["largura"] // 2
        if self.tempo < self.aviso:
            # Aviso: rachaduras no chão e pedrinhas pulando, cada vez mais fortes.
            p = self.tempo / self.aviso
            for i, dx in enumerate((-meia, -meia // 2, 0, meia // 2, meia)):
                salto = round(abs(math.sin(self.tempo * 30 + i)) * 10 * p)
                pygame.draw.rect(tela, (90, 60, 40), (x + dx - 3, base - 4 - salto, 6, 4))
            pygame.draw.line(tela, (40, 24, 16), (x - meia, base - 2), (x + meia, base - 2), 3)
            return
        if self.imagem is not None:  # sai do chão: aparece só a parte de cima, crescendo
            w, h = self.imagem.get_size()
            altura = min(h, round(h * self.altura / self.cfg["altura"]))
            if altura > 0:
                tela.blit(self.imagem, (x - w // 2, base - altura), (0, 0, w, altura))
            return
        r = self.rect
        r = r.move(-cx, -cy)
        # Raiz pontuda: um triângulo largo com a ponta clara.
        ponta = (r.centerx, r.top)
        corpo = [(r.left, r.bottom), ponta, (r.right, r.bottom)]
        pygame.draw.polygon(tela, self.cfg["cor"], corpo)
        pygame.draw.polygon(tela, (40, 24, 16), corpo, 2)
        if r.height > 20:
            pygame.draw.polygon(
                tela,
                self.cfg["cor_ponta"],
                [(r.centerx - 6, r.top + 18), ponta, (r.centerx + 6, r.top + 18)],
            )


class ArvoreAncia:
    nome = "Árvore Anciã"

    def __init__(self, area: pygame.Rect, cfg: dict, arena: pygame.Rect | None = None):
        self.cfg = cfg
        self.area = pygame.Rect(area)  # o corpo (tronco + copa); a árvore não usa a arena
        self.rect = self.area.copy()
        self.x = float(self.rect.x)  # os golpes (buraco negro) esperam um x, como nos inimigos
        self.vida_max = cfg["vida"]
        self.folha = folha("arvore_ancia", "inimigos")  # None: desenhada por código
        self.reiniciar()

    def reiniciar(self) -> None:
        """Volta ao começo da luta (o jogador perdeu uma vida)."""
        self.vida = self.vida_max
        self.estado = EstadoChefe.DORMINDO
        self.tempo_invulneravel = 0.0
        self.tempo_estado = 0.0  # tempo no estado de agora (usado na purificação)
        self.cronometro = 0.0  # tempo até o próximo ataque
        self.proximo = "raiz"
        self.balanco = None  # tempo que falta do aviso dos frutos (copa balançando)
        self.raizes: list[Raiz] = []
        self.disparos: list[Projetil] = []  # a cena recolhe, como as sementes da planta
        self.sons: list[str] = []  # a cena recolhe e toca (Parte 16)
        self.puxao = None  # o buraco negro marca; a árvore é grande demais para esticar

    # ---------- estado ----------

    @property
    def vivo(self) -> bool:
        """Recebe golpes (só durante a luta)."""
        return self.estado == EstadoChefe.LUTANDO

    @property
    def etapa(self) -> int:
        return 2 if self.vida <= self.vida_max / 2 else 1

    @property
    def purificada(self) -> bool:
        return self.estado == EstadoChefe.PURIFICADA

    def acordar(self) -> None:
        if self.estado == EstadoChefe.DORMINDO:
            self.sons.append("inimigos/acordou")
            self.estado = EstadoChefe.LUTANDO
            self.cronometro = self.cfg["pausa"][0]

    def levar_golpe(self, dano: int, **efeito) -> None:
        """Desconta o dano da vida. Logo depois de um golpe, fica um instante sem levar outro."""
        if not self.vivo or self.tempo_invulneravel > 0:
            return
        self.vida = max(0, self.vida - dano)
        self.tempo_invulneravel = self.cfg["tempo_invulneravel"]
        self.sons.append("inimigos/chefe_golpe")
        if self.vida == 0:
            self.sons.append("inimigos/purificacao")
            self.estado = EstadoChefe.PURIFICANDO
            self.tempo_estado = 0.0
            self.raizes.clear()
            self.balanco = None

    def machuca(self, rect: pygame.Rect) -> bool:
        """Encostar no tronco machuca (só durante a luta)."""
        return self.vivo and rect.colliderect(self.tronco)

    @property
    def tronco(self) -> pygame.Rect:
        """A parte de baixo do corpo, a que encosta no chão (a copa fica no alto)."""
        t = pygame.Rect(0, 0, round(self.area.width * 0.6), round(self.area.height * 0.55))
        t.midbottom = self.area.midbottom
        return t

    def perigos(self) -> list[pygame.Rect]:
        """As raízes que estão fora do chão agora."""
        return [r.rect for r in self.raizes if r.ativa]

    @property
    def tremor(self) -> float:
        """O chão treme durante o aviso das raízes."""
        if any(r.tempo < r.aviso for r in self.raizes):
            return self.cfg["raiz"]["tremor"]
        return 0.0

    # ---------- a luta ----------

    def atualizar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.tempo_invulneravel = max(0.0, self.tempo_invulneravel - dt)
        self.tempo_estado += dt
        if self.estado == EstadoChefe.PURIFICANDO:
            if self.tempo_estado >= self.cfg["tempo_purificacao"]:
                self.estado = EstadoChefe.PURIFICADA
            return
        if self.estado != EstadoChefe.LUTANDO:
            return
        for raiz in self.raizes:
            saindo = not raiz.ativa and raiz.tempo < raiz.aviso
            raiz.atualizar(dt)
            if saindo and raiz.ativa:
                self.sons.append("inimigos/raiz_sai")
        self.raizes = [r for r in self.raizes if not r.acabou]

        if self.balanco is not None:  # copa balançando: os frutos vêm aí
            self.balanco -= dt
            if self.balanco <= 0:
                self.balanco = None
                self._jogar_frutos(alvo)
            return
        self.cronometro -= dt
        if self.cronometro > 0:
            return
        i = self.etapa - 1
        if self.proximo == "raiz":
            cfg = self.cfg["raiz"]
            self._soltar_raizes(alvo, solidos)
            duracao = cfg["aviso"][i] + cfg["subida"] + cfg["duracao"]
            self.proximo = "fruto"
        else:
            self.balanco = self.cfg["fruto"]["aviso"][i]
            duracao = self.balanco
            self.proximo = "raiz"
        self.cronometro = duracao + self.cfg["pausa"][i]

    def _soltar_raizes(self, alvo: pygame.Rect, solidos: list[pygame.Rect]) -> None:
        """A 1ª raiz sai embaixo do jogador; a 2ª (etapa 2) sai do lado oposto ao da árvore,
        para onde ele tenderia a fugir."""
        cfg = self.cfg["raiz"]
        i = self.etapa - 1
        self.sons.append("inimigos/raiz_aviso")
        lado = -1 if alvo.centerx < self.area.centerx else 1
        for n in range(cfg["quantidade"][i]):
            x = alvo.centerx + n * lado * cfg["distancia_segunda"]
            base = chao_embaixo(x, alvo.bottom, solidos)
            imagem = self.folha.quadro("raiz", 0) if self.folha else None
            self.raizes.append(Raiz(x, base, cfg, cfg["aviso"][i], imagem))

    def boca(self) -> tuple[float, float]:
        """De onde os frutos saem: o alto da copa."""
        return float(self.area.centerx), float(self.area.top + 20)

    def _jogar_frutos(self, alvo: pygame.Rect) -> None:
        """Frutos em arco que caem no jogador (na etapa 2, em leque: perto, nele e longe)."""
        cfg = self.cfg["fruto"]
        x0, y0 = self.boca()
        vy, g = cfg["velocidade_y"], cfg["gravidade"]
        queda = max(1.0, alvo.bottom - y0)
        tempo = (-vy + math.sqrt(vy * vy + 2 * g * queda)) / g  # tempo até chegar nos pés dele
        vx = (alvo.centerx - x0) / tempo
        n = cfg["quantidade"][self.etapa - 1]
        self.sons.append("inimigos/frutos")
        fatores = [1.0] if n == 1 else [1 - cfg["leque"], 1.0, 1 + cfg["leque"]][:n]
        for fator in fatores:
            fruto = Projetil(
                (x0, y0),
                (vx * fator, vy),
                (cfg["largura"], cfg["altura"]),
                tuple(cfg["cor"]),
                gravidade=g,
                alcance=cfg["alcance"],
            )
            if self.folha is not None:
                fruto.imagem = self.folha.quadro("fruto", 0)
            self.disparos.append(fruto)

    # ---------- desenho ----------

    def _purificacao(self) -> float:
        """0 = corrompida, 1 = purificada."""
        if self.estado == EstadoChefe.PURIFICADA:
            return 1.0
        if self.estado == EstadoChefe.PURIFICANDO:
            return min(1.0, self.tempo_estado / self.cfg["tempo_purificacao"])
        return 0.0

    @property
    def _avisando(self) -> bool:
        return self.balanco is not None or any(r.tempo < r.aviso for r in self.raizes)

    def _desenhar_sprite(self, tela: pygame.Surface, camera, tempo: float) -> None:
        """A árvore com o sprite: parada, sacudindo a copa, olhos acesos e purificada."""
        f = self.folha
        p = self._purificacao()
        area = camera.na_tela(self.area)
        if p >= 1:
            quadro = f.quadro("purificada", 0)
        elif self.balanco is not None:  # aviso dos frutos: a copa sacode
            quadro = f.quadro("sacudindo" if int(tempo * 16) % 2 else "corrompida", 0)
        elif self._avisando and int(tempo * 12) % 2 == 0:  # aviso das raízes: olhos piscam
            quadro = f.quadro("olhos_acesos", 0)
        else:
            quadro = f.quadro("corrompida", 0)
        lugar = quadro.get_rect(midbottom=area.midbottom)
        if self.balanco is not None:
            lugar.x += round(math.sin(tempo * 40) * 3)
        tela.blit(quadro, lugar)
        if 0 < p < 1:  # purificando: a árvore verde vai aparecendo por cima da roxa
            verde = f.quadro("purificada", 0)
            verde.set_alpha(round(255 * p))
            tela.blit(verde, verde.get_rect(midbottom=area.midbottom))
            verde.set_alpha(None)
        if self.tempo_invulneravel > 0 and int(self.tempo_invulneravel * 30) % 2 == 0:
            branca = f.silhueta("corrompida", 0, 1, (255, 255, 255))  # piscou: levou o golpe
            branca.set_alpha(150)
            tela.blit(branca, lugar)
            branca.set_alpha(None)
        if self.estado == EstadoChefe.PURIFICANDO:  # brilhos subindo
            copa = pygame.Rect(lugar.x, lugar.y, lugar.width, lugar.height // 2)
            for i in range(8):
                y = copa.bottom - round((tempo * 120 + i * 40) % (copa.height + 120))
                x = copa.left + 20 + i * (copa.width - 40) // 7
                pygame.draw.rect(tela, (255, 246, 196), (x, y, 4, 4))

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        for raiz in self.raizes:
            raiz.desenhar(tela, camera)
        if self.folha is not None:
            self._desenhar_sprite(tela, camera, tempo)
            return
        cfg = self.cfg
        p = self._purificacao()
        cor_tronco = _misturar(cfg["cor_corrompida"], cfg["cor_purificada"], p)
        cor_copa = _misturar(cfg["cor_copa_corrompida"], cfg["cor_copa_purificada"], p)
        area = camera.na_tela(self.area)
        balanco = 0
        if self.balanco is not None:  # aviso dos frutos: a copa sacode
            balanco = round(math.sin(tempo * 40) * 4)

        tronco = camera.na_tela(self.tronco)
        pygame.draw.rect(tela, (30, 18, 24), tronco.inflate(6, 0))
        pygame.draw.rect(tela, cor_tronco, tronco)
        for dx in (-tronco.width // 2 - 14, tronco.width // 2 + 2):  # raízes na base
            pygame.draw.rect(tela, cor_tronco, (tronco.centerx + dx, tronco.bottom - 12, 14, 12))

        copa = pygame.Rect(0, 0, area.width + 90, round(area.height * 0.55))
        copa.midtop = (area.centerx + balanco, area.top)
        pygame.draw.ellipse(tela, (20, 12, 20), copa.inflate(6, 6))
        pygame.draw.ellipse(tela, cor_copa, copa)
        for i in range(5):  # tufos da copa
            tufo = pygame.Rect(0, 0, 50, 40)
            tufo.center = (
                copa.left + 20 + i * (copa.width - 40) // 4,
                copa.top + 18 + (i % 2) * 14,
            )
            pygame.draw.ellipse(tela, _misturar(cor_copa, (255, 255, 255), 0.12), tufo)

        self._desenhar_rosto(tela, tronco, p, tempo)
        if self.tempo_invulneravel > 0 and int(self.tempo_invulneravel * 30) % 2 == 0:
            pygame.draw.rect(tela, (255, 255, 255), tronco, 3)  # piscou: levou o golpe
        if 0 < p:
            self._desenhar_flores(tela, copa, p, tempo)

    def _desenhar_rosto(self, tela, tronco: pygame.Rect, p: float, tempo: float) -> None:
        y = tronco.top + 26
        if p >= 1:  # purificada: olhos fechados e um sorriso
            for dx in (-18, 10):
                pygame.draw.line(
                    tela, (40, 24, 16), (tronco.centerx + dx, y), (tronco.centerx + dx + 8, y), 3
                )
            pygame.draw.arc(
                tela, (40, 24, 16), (tronco.centerx - 12, y + 12, 24, 14), math.pi, 2 * math.pi, 3
            )
            return
        # Corrompida: olhos vermelhos que brilham mais na hora do aviso.
        avisando = self.balanco is not None or any(r.tempo < r.aviso for r in self.raizes)
        cor = (
            (255, 230, 120)
            if avisando and int(tempo * 12) % 2 == 0
            else tuple(self.cfg["cor_olho"])
        )
        for dx in (-20, 8):
            pygame.draw.rect(tela, cor, (tronco.centerx + dx, y, 12, 8))
        pygame.draw.rect(tela, (24, 10, 18), (tronco.centerx - 14, y + 20, 28, 10))  # boca

    def _desenhar_flores(self, tela, copa: pygame.Rect, p: float, tempo: float) -> None:
        """Na purificação, flores brancas e rosas vão aparecendo na copa."""
        for i in range(int(12 * p)):
            x = copa.left + 18 + (i * 37) % (copa.width - 36)
            y = copa.top + 14 + (i * 23) % (copa.height - 28)
            cor = (255, 255, 255) if i % 2 else (255, 170, 200)
            pygame.draw.rect(tela, cor, (x, y, 6, 6))
        if self.estado == EstadoChefe.PURIFICANDO:  # brilhos subindo
            for i in range(6):
                y = copa.bottom - round((tempo * 120 + i * 40) % (copa.height + 120))
                x = copa.left + 20 + i * (copa.width - 40) // 5
                pygame.draw.rect(tela, (255, 246, 196), (x, y, 4, 4))
