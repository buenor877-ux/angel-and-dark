"""Fênix corrompida: o sub-chefe da Fase 3, Vulcão (Parte 30, docs/10).

Um pássaro de fogo imenso, corrompido pelo vilão, sobre a boca da cratera. Todo ataque
tem aviso visível:
- **Mergulho:** sobe, brilha e mostra uma **linha no chão até onde você estava**; depois
  cai em linha reta até lá, fica cansada um instante e volta ao poleiro.
- **Chuva de penas:** abre as asas (o aviso) e solta penas de fogo em leque.

Com metade da vida, a **2ª etapa**: avisa mais rápido, e antes de tudo **a arena enche de
lava** (o chão racha, treme e some; só sobram as plataformas). Entram as **explosões**:
três marcas brilham no chão e, depois do aviso, sobem colunas de fogo.

Purificada: vira dourada, a lava abaixa e o chão volta (a bandeira fica ao alcance).

O chão da arena é dela (`piso`): não se desenha no Tiled. A cena pergunta a ela quais
sólidos somar (`solidos_extra`) e onde está a lava (`lava`).
"""

import math

import pygame

from jogo.inimigos.chefes.arvore_ancia import EstadoChefe, chao_embaixo
from jogo.projeteis import Projetil


def _misturar(a, b, p: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b, strict=True))


class FenixCorrompida:
    nome = "Fênix corrompida"
    mensagem_purificacao = "A Fênix foi purificada!"

    def __init__(self, area: pygame.Rect, cfg: dict, arena: pygame.Rect | None = None):
        self.cfg = cfg
        self.area = pygame.Rect(area)  # o corpo, onde ela começa (o poleiro)
        self.arena = pygame.Rect(arena) if arena is not None else self.area.inflate(800, 400)
        self.vida_max = cfg["vida"]
        self.rect = self.area.copy()
        self.reiniciar()

    def reiniciar(self) -> None:
        self.rect = self.area.copy()
        self.cx, self.cy = float(self.rect.centerx), float(self.rect.centery)  # centro, em float
        self.vida = self.vida_max
        self.estado = EstadoChefe.DORMINDO
        self.tempo_invulneravel = 0.0
        self.tempo_estado = 0.0
        self.olhando = -1
        self.ataque = None  # "mergulho", "penas", "explosoes" ou "enchente"
        self.fase_ataque = None  # "aviso", "ataque", "cansada" ou "volta"
        self.cronometro = 0.0
        self.pausa = self.cfg["pausa"][0]
        self.proximo = 0
        self.alvo = (0.0, 0.0)  # onde o mergulho termina
        self.proxima_pena = 0.0
        self.penas = 0  # quantas já soltou (muda o ângulo de cada uma)
        self.marcas: list[float] = []  # x das explosões
        self.base_marcas = 0.0
        self.fogo = 0.0  # > 0: as colunas das explosões estão acesas
        self.enchente = 0.0  # 0 = sem lava; 1 = arena cheia
        self.enchente_iniciada = False
        self.disparos: list[Projetil] = []
        self.sons: list[str] = []
        self.puxao = None

    # ---------- estado ----------

    @property
    def vivo(self) -> bool:
        return self.estado == EstadoChefe.LUTANDO

    @property
    def etapa(self) -> int:
        return 2 if self.vida <= self.vida_max / 2 else 1

    @property
    def purificada(self) -> bool:
        return self.estado == EstadoChefe.PURIFICADA

    def acordar(self) -> None:
        if self.estado == EstadoChefe.DORMINDO:
            self.estado = EstadoChefe.LUTANDO
            self.pausa = self.cfg["pausa"][0]
            self.sons.append("inimigos/acordou")

    def levar_golpe(self, dano: int, **efeito) -> None:
        if not self.vivo or self.tempo_invulneravel > 0:
            return
        self.vida = max(0, self.vida - dano)
        self.tempo_invulneravel = self.cfg["tempo_invulneravel"]
        self.sons.append("inimigos/chefe_golpe")
        if self.vida == 0:
            self.estado = EstadoChefe.PURIFICANDO
            self.tempo_estado = 0.0
            self.ataque = None
            self.sons.append("inimigos/purificacao")

    @property
    def tronco(self) -> pygame.Rect:
        return self.rect

    def machuca(self, rect: pygame.Rect) -> bool:
        return self.vivo and rect.colliderect(self.rect)

    # ---------- o chão e a lava da arena ----------

    @property
    def altura_lava(self) -> int:
        """Altura da lava agora, em px a partir do fundo da arena (0 = sem lava)."""
        if self.enchente <= 0:
            return 0
        fina = self.cfg["lava_fina"]
        return round(fina + (self.cfg["lava_alta"] - fina) * self.enchente)

    @property
    def lava(self) -> pygame.Rect | None:
        h = self.altura_lava
        if h <= 0:
            return None
        return pygame.Rect(self.arena.left, self.arena.bottom - h, self.arena.width, h)

    @property
    def piso(self) -> pygame.Rect:
        return pygame.Rect(
            self.arena.left,
            self.arena.bottom - self.cfg["altura_piso"],
            self.arena.width,
            self.cfg["altura_piso"],
        )

    def solidos_extra(self) -> list[pygame.Rect]:
        """O chão da arena: existe até a lava cobri-lo, e volta com a purificação."""
        if self.altura_lava >= self.cfg["altura_piso"]:
            return []
        return [self.piso]

    def lava_queima(self, rect: pygame.Rect) -> bool:
        lava = self.lava
        if lava is None:
            return False
        topo = lava.top + self.cfg["margem_lava"]  # raspar a superfície não machuca
        return rect.bottom > topo and rect.colliderect(lava)

    def ponto_seguro(self, rect: pygame.Rect, solidos: list[pygame.Rect]) -> tuple[int, int]:
        """Onde largar quem caiu na lava: o topo da plataforma mais perto, dentro da arena."""
        piso_topo = self.piso.top
        opcoes = [
            s
            for s in solidos
            if s.width >= 60 and s.top < piso_topo - 20 and self.arena.colliderect(s)
        ]
        if not opcoes:
            return rect.centerx, self.arena.top
        melhor = min(opcoes, key=lambda s: abs(s.centerx - rect.centerx) + abs(s.top - rect.bottom))
        return melhor.centerx, melhor.top

    # ---------- perigos ----------

    def perigos(self) -> list[pygame.Rect]:
        """As colunas de fogo das explosões, enquanto acesas."""
        if self.fogo <= 0:
            return []
        c = self.cfg["explosoes"]
        return [
            pygame.Rect(
                round(x - c["largura"] / 2),
                round(self.base_marcas - c["altura"]),
                c["largura"],
                c["altura"],
            )
            for x in self.marcas
        ]

    @property
    def tremor(self) -> float:
        if self.fogo > 0:
            return self.cfg["explosoes"]["tremor"]
        if self.ataque == "enchente":
            return 2.0 if self.fase_ataque == "aviso" else 4.0
        if self.ataque == "mergulho" and self.fase_ataque == "cansada":
            return 3.0
        return 0.0

    # ---------- a luta ----------

    def atualizar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.tempo_invulneravel = max(0.0, self.tempo_invulneravel - dt)
        self.tempo_estado += dt
        self.fogo = max(0.0, self.fogo - dt)
        if self.estado == EstadoChefe.PURIFICANDO:
            p = min(1.0, self.tempo_estado / self.cfg["tempo_purificacao"])
            self.enchente = min(self.enchente, 1 - p)  # a lava abaixa
            self._voar_ate(self.area.center, 300, dt)  # volta ao poleiro, dourada
            if p >= 1:
                self.enchente = 0.0
                self.estado = EstadoChefe.PURIFICADA
            return
        if not self.vivo:
            return
        if self.ataque is None:
            self.olhando = 1 if alvo.centerx > self.rect.centerx else -1
            self.pausa -= dt
            if self.pausa <= 0:
                self._comecar_ataque(alvo, solidos)
            return
        self.cronometro -= dt
        getattr(self, f"_{self.ataque}")(dt, alvo)

    def _comecar_ataque(self, alvo: pygame.Rect, solidos: list[pygame.Rect]) -> None:
        if self.etapa == 2 and not self.enchente_iniciada:
            self.enchente_iniciada = True
            self.ataque = "enchente"
        else:
            ciclo = self.cfg["ciclo"][self.etapa - 1]
            self.ataque = ciclo[self.proximo % len(ciclo)]
            self.proximo += 1
        self.fase_ataque = "aviso"
        i = self.etapa - 1
        self.cronometro = self.cfg[self.ataque]["aviso"][i]
        if self.ataque == "mergulho":
            self.alvo = (float(alvo.centerx), float(alvo.centery))  # a linha mostra isto
            self.sons.append("inimigos/gargula")
        elif self.ataque == "explosoes":
            espaco = self.cfg["explosoes"]["espaco"]
            self.marcas = [float(alvo.centerx + d * espaco) for d in (-1, 0, 1)]
            self.base_marcas = float(chao_embaixo(alvo.centerx, alvo.bottom, solidos))
            self.sons.append("inimigos/raiz_aviso")
        elif self.ataque == "enchente":
            self.sons.append("inimigos/raiz_aviso")
        else:
            self.sons.append("inimigos/gargula")

    def _terminar(self) -> None:
        self.ataque = None
        self.fase_ataque = None
        self.pausa = self.cfg["pausa"][self.etapa - 1]

    def _voar_ate(self, ponto: tuple[float, float], velocidade: float, dt: float) -> bool:
        dx, dy = ponto[0] - self.cx, ponto[1] - self.cy
        distancia = math.hypot(dx, dy)
        passo = velocidade * dt
        chegou = distancia <= passo
        if chegou:
            self.cx, self.cy = float(ponto[0]), float(ponto[1])
        else:
            self.cx += dx / distancia * passo
            self.cy += dy / distancia * passo
        self.rect.center = (round(self.cx), round(self.cy))
        return chegou

    # cada ataque é um método: _mergulho, _penas, _explosoes, _enchente

    def _mergulho(self, dt: float, alvo: pygame.Rect) -> None:
        cfg = self.cfg["mergulho"]
        if self.fase_ataque == "aviso":
            # Sobe para o poleiro, acima de onde marcou o alvo, e brilha.
            poleiro = (self.alvo[0], self.area.centery)
            self._voar_ate(poleiro, cfg["velocidade_subida"], dt)
            if self.cronometro <= 0:
                self.fase_ataque = "ataque"
                self.sons.append("inimigos/mergulho")
        elif self.fase_ataque == "ataque":
            self.olhando = 1 if self.alvo[0] > self.rect.centerx else -1
            if self._voar_ate(self.alvo, cfg["velocidade"][self.etapa - 1], dt):
                self.fase_ataque = "cansada"
                self.cronometro = cfg["cansada"]
                self.sons.append("personagens/estrondo")
        elif self.fase_ataque == "cansada":
            if self.cronometro <= 0:
                self.fase_ataque = "volta"
        elif self._voar_ate(self.area.center, cfg["velocidade_volta"], dt):
            self._terminar()

    def _penas(self, dt: float, alvo: pygame.Rect) -> None:
        cfg = self.cfg["penas"]
        if self.fase_ataque == "aviso":  # abre as asas, parada no poleiro
            self._voar_ate(self.area.center, cfg["velocidade_subida"], dt)
            if self.cronometro <= 0:
                self.fase_ataque = "ataque"
                self.cronometro = cfg["duracao"][self.etapa - 1]
                self.proxima_pena = 0.0
        else:
            self.proxima_pena -= dt
            if self.proxima_pena <= 0:
                self.proxima_pena = cfg["intervalo"][self.etapa - 1]
                self._soltar_pena(cfg)
            if self.cronometro <= 0:
                self._terminar()

    def _soltar_pena(self, cfg: dict) -> None:
        leque = cfg["leque"]
        passos = cfg["por_rajada"]
        angulo = math.radians(-leque + 2 * leque * ((self.penas % passos) / max(1, passos - 1)))
        v = cfg["velocidade"]
        self.penas += 1
        pena = Projetil(
            self.rect.midbottom,
            (math.sin(angulo) * v, math.cos(angulo) * v * 0.6),
            (cfg["largura"], cfg["altura"]),
            tuple(cfg["cor"]),
            gravidade=cfg["gravidade"],
            alcance=cfg["alcance"],
        )
        self.disparos.append(pena)
        self.sons.append("inimigos/flecha")

    def _explosoes(self, dt: float, alvo: pygame.Rect) -> None:
        cfg = self.cfg["explosoes"]
        if self.fase_ataque == "aviso":
            self._voar_ate(self.area.center, 300, dt)
            if self.cronometro <= 0:
                self.fase_ataque = "ataque"
                self.fogo = cfg["duracao"]
                self.cronometro = cfg["duracao"]
                self.sons.append("personagens/estrondo")
        elif self.cronometro <= 0:
            self._terminar()

    def _enchente(self, dt: float, alvo: pygame.Rect) -> None:
        cfg = self.cfg["enchente"]
        if self.fase_ataque == "aviso":  # a arena treme e borbulha: corra para as plataformas
            self._voar_ate(self.area.center, 300, dt)
            self.enchente = max(self.enchente, 0.0)
            if self.cronometro <= 0:
                self.fase_ataque = "ataque"
                self.cronometro = cfg["subida"]
                self.sons.append("personagens/estrondo")
        else:
            self.enchente = min(1.0, self.enchente + dt / cfg["subida"])
            if self.cronometro <= 0:
                self.enchente = 1.0
                self._terminar()

    # ---------- desenho (por código, até a arte chegar) ----------

    def _purificacao(self) -> float:
        if self.estado == EstadoChefe.PURIFICADA:
            return 1.0
        if self.estado == EstadoChefe.PURIFICANDO:
            return min(1.0, self.tempo_estado / self.cfg["tempo_purificacao"])
        return 0.0

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        self._desenhar_piso(tela, camera, tempo)
        self._desenhar_lava(tela, camera, tempo)
        self._desenhar_avisos(tela, camera, tempo)
        self._desenhar_ave(tela, camera, tempo)
        for coluna in self.perigos():
            r = camera.na_tela(coluna)
            pygame.draw.rect(tela, tuple(self.cfg["cor_fogo"]), r)
            pygame.draw.rect(tela, tuple(self.cfg["cor_brilho"]), r.inflate(-r.width // 2, 0))

    def _desenhar_piso(self, tela, camera, tempo: float) -> None:
        """O chão da arena (pedra escura com rachaduras): racha e brilha na enchente."""
        if not self.solidos_extra():
            return
        r = camera.na_tela(self.piso)
        pygame.draw.rect(tela, tuple(self.cfg["cor_pedra"]), r)
        pygame.draw.rect(tela, tuple(self.cfg["cor_pedra_topo"]), (r.left, r.top, r.width, 6))
        brilha = self.ataque == "enchente" or self.altura_lava > 0
        cor = tuple(self.cfg["cor_aviso"] if brilha else self.cfg["cor_fogo"])
        for x in range(r.left + 40, r.right, 90):
            y = r.top + 10 + (x // 90) % 3 * 6
            pygame.draw.line(tela, cor, (x, y), (x + 10, y + 14), 2 if brilha else 1)

    def _desenhar_lava(self, tela, camera, tempo: float) -> None:
        lava = self.lava
        if lava is None:
            return
        r = camera.na_tela(lava)
        ondas = [
            (x, r.top + round(math.sin(tempo * 2.4 + x * 0.05) * 3))
            for x in range(r.left, r.right + 8, 8)
        ]
        pygame.draw.polygon(
            tela, tuple(self.cfg["cor_lava"]), [(r.left, r.bottom), *ondas, (r.right, r.bottom)]
        )
        pygame.draw.lines(tela, tuple(self.cfg["cor_brilho"]), False, ondas, 3)

    def _desenhar_avisos(self, tela, camera, tempo: float) -> None:
        pisca = int(tempo * 12) % 2 == 0
        aviso = tuple(self.cfg["cor_aviso"])
        if self.ataque == "mergulho" and self.fase_ataque == "aviso":
            a = camera.na_tela(self.rect).center
            b = (round(self.alvo[0] - camera.x), round(self.alvo[1] - camera.y))
            if pisca:
                pygame.draw.line(tela, aviso, a, b, 3)
            pygame.draw.circle(tela, aviso, b, 18, 3)
        if self.ataque == "explosoes" and self.fase_ataque == "aviso":
            for x in self.marcas:
                px = round(x - camera.x)
                py = round(self.base_marcas - camera.y)
                pygame.draw.ellipse(tela, aviso, (px - 30, py - 8, 60, 14), 0 if pisca else 3)
        if self.ataque == "enchente" and self.fase_ataque == "aviso":
            a = camera.na_tela(self.piso)
            for i in range(10):
                x = a.left + (i * 137) % max(1, a.width)
                y = a.top - round(((tempo * 1.8 + i * 0.13) % 1.0) * 30)
                pygame.draw.rect(tela, aviso, (x, y, 5, 5))

    def _desenhar_ave(self, tela, camera, tempo: float) -> None:
        cfg = self.cfg
        p = self._purificacao()
        r = camera.na_tela(self.rect)
        corpo = _misturar(cfg["cor_corpo"], cfg["cor_corpo_purificada"], p)
        asa = _misturar(cfg["cor_asa"], cfg["cor_asa_purificada"], p)
        avisando = self.fase_ataque == "aviso" and int(tempo * 14) % 2 == 0
        if avisando:
            corpo = tuple(cfg["cor_aviso"])
        if self.tempo_invulneravel > 0 and int(self.tempo_invulneravel * 30) % 2 == 0:
            corpo = asa = (255, 255, 255)
        frente = self.olhando
        abertas = self.ataque == "penas" or (
            self.ataque == "mergulho" and self.fase_ataque in ("aviso", "volta")
        )
        batida = math.sin(tempo * (6 if self.vivo else 3)) * 14
        subida = 26 + batida if abertas or self.ataque is None else -8
        for lado in (-1, 1):  # asas
            base = (r.centerx + lado * 8, r.centery)
            ponta = (r.centerx + lado * (r.width // 2 + 38), r.centery - subida)
            baixo = (r.centerx + lado * (r.width // 2 + 10), r.centery + 24)
            pygame.draw.polygon(tela, asa, [base, ponta, baixo])
        pygame.draw.ellipse(tela, corpo, r)
        cabeca = pygame.Rect(0, 0, r.height // 2 + 6, r.height // 2 + 6)
        cabeca.center = (r.centerx + frente * (r.width // 2 - 6), r.centery - r.height // 4)
        pygame.draw.ellipse(tela, corpo, cabeca)
        bico = [
            (cabeca.centerx + frente * 8, cabeca.centery - 3),
            (cabeca.centerx + frente * 26, cabeca.centery + 2),
            (cabeca.centerx + frente * 8, cabeca.centery + 7),
        ]
        pygame.draw.polygon(tela, (240, 190, 70), bico)
        olho = (200, 230, 255) if p >= 1 else tuple(cfg["cor_olho"])
        pygame.draw.rect(tela, olho, (cabeca.centerx + frente * 2 - 2, cabeca.centery - 4, 5, 4))
        cauda = [
            (r.centerx - frente * (r.width // 2 - 4), r.centery),
            (r.centerx - frente * (r.width // 2 + 40), r.centery + 12 + round(batida / 3)),
            (r.centerx - frente * (r.width // 2 - 4), r.centery + 14),
        ]
        pygame.draw.polygon(tela, asa, cauda)
        if p < 1:  # a corrupção: manchas roxas
            roxo = tuple(cfg["cor_corrupcao"])
            for dx, dy in ((-18, 4), (4, 12), (22, -2)):
                if p < 0.7:
                    pygame.draw.circle(tela, roxo, (r.centerx + dx, r.centery + dy), 5)
        if self.estado == EstadoChefe.PURIFICANDO:  # brilhos dourados subindo
            for i in range(8):
                y = r.bottom - round((tempo * 120 + i * 24) % (r.height + 90))
                pygame.draw.rect(
                    tela, (255, 224, 120), (r.left + 6 + i * (r.width - 12) // 7, y, 4, 4)
                )
