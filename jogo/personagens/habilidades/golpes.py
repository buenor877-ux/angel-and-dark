"""Os ataques de Angel e Dark (Parte 11). Cada ataque solta um "golpe" na fase.

O golpe é como o projétil dos inimigos, mas ao contrário: ele procura inimigos
para acertar. A cena cuida da lista de golpes (igual à de projéteis) e, a cada
quadro, chama `atualizar` passando os sólidos, os inimigos e os projéteis.

Regras de todo golpe:
- acerta cada inimigo UMA vez só (`atingidos`);
- quem é acertado chama `levar_golpe(dano)`. Os inimigos de hoje são derrotados
  com 1 golpe; o sub-chefe vai descontar o dano da vida dele;
- `tremor` diz quanto a tela treme agora (0 = nada).

Tudo é desenhado com formas de cor cheia, sem transparência (leve na web).
"""

import math

import pygame


def _mao(corpo: pygame.Rect, direcao: int) -> tuple[int, int]:
    """De onde o ataque sai: a frente do corpo, um pouco acima do meio."""
    return (corpo.right if direcao > 0 else corpo.left), corpo.centery - 4


class Golpe:
    """Todo golpe é criado com (cfg, corpo de quem atacou, direção: 1 ou -1)."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.dano = cfg["dano"]
        self.tempo = 0.0
        self.ativo = True
        self.atingidos: set[int] = set()  # id() dos inimigos já acertados

    @property
    def tremor(self) -> float:
        return 0.0

    def _acertar(self, inimigo) -> bool:
        """Acerta `inimigo` se ele ainda está vivo e não foi acertado por este golpe."""
        if not inimigo.vivo or id(inimigo) in self.atingidos:
            return False
        self.atingidos.add(id(inimigo))
        inimigo.levar_golpe(self.dano)
        return True

    def atualizar(self, dt: float, solidos: list, inimigos: list, projeteis: list) -> None:
        self.tempo += dt

    def desenhar(self, tela: pygame.Surface, camera) -> None:
        pass


# ---------------------------------------------------------------------------------
# Angel
# ---------------------------------------------------------------------------------


class DisparoLuz(Golpe):
    """Poder de luz: um disparo rápido em linha reta. Some no primeiro inimigo ou parede."""

    def __init__(self, cfg: dict, corpo: pygame.Rect, direcao: int):
        super().__init__(cfg)
        self.direcao = direcao
        self.rect = pygame.Rect(0, 0, cfg["largura"], cfg["altura"])
        self.rect.center = _mao(corpo, direcao)
        self.x = float(self.rect.x)
        self.percorrido = 0.0

    def atualizar(self, dt, solidos, inimigos, projeteis) -> None:
        super().atualizar(dt, solidos, inimigos, projeteis)
        passo = self.cfg["velocidade"] * dt
        self.x += self.direcao * passo
        self.rect.x = round(self.x)
        self.percorrido += passo
        if self.rect.collidelist(solidos) != -1 or self.percorrido >= self.cfg["alcance"]:
            self.ativo = False
            return
        for inimigo in inimigos:
            if inimigo.rect.colliderect(self.rect) and self._acertar(inimigo):
                self.ativo = False
                return

    def desenhar(self, tela, camera) -> None:
        r = camera.na_tela(self.rect)
        pygame.draw.ellipse(tela, self.cfg["cor_borda"], r)
        pygame.draw.ellipse(tela, self.cfg["cor"], r.inflate(-6, -4))
        # Rastro: dois risquinhos atrás do disparo.
        atras = r.left if self.direcao > 0 else r.right
        for i, comprimento in enumerate((14, 8)):
            y = r.centery - 2 + i * 4
            x2 = atras - self.direcao * comprimento
            pygame.draw.line(tela, self.cfg["cor_borda"], (atras, y), (x2, y), 2)


class Soco(Golpe):
    """Super força: um soco curto à frente. Acerta todos ali e rebate as sementes."""

    def __init__(self, cfg: dict, corpo: pygame.Rect, direcao: int):
        super().__init__(cfg)
        self.direcao = direcao
        self.rect = pygame.Rect(0, 0, cfg["alcance"], cfg["altura"])
        self.rect.centery = corpo.centery
        if direcao > 0:
            self.rect.left = corpo.right
        else:
            self.rect.right = corpo.left
        self.acertou_algo = False

    @property
    def tremor(self) -> float:
        return self.cfg["tremor"] if self.acertou_algo and self.ativo else 0.0

    def atualizar(self, dt, solidos, inimigos, projeteis) -> None:
        super().atualizar(dt, solidos, inimigos, projeteis)
        for inimigo in inimigos:
            if inimigo.rect.colliderect(self.rect) and self._acertar(inimigo):
                self.acertou_algo = True
        if self.cfg.get("destroi_projeteis"):
            for projetil in projeteis:
                if projetil.ativo and projetil.rect.colliderect(self.rect):
                    projetil.ativo = False
                    self.acertou_algo = True
        if self.tempo >= self.cfg["duracao"]:
            self.ativo = False

    def desenhar(self, tela, camera) -> None:
        r = camera.na_tela(self.rect)
        p = min(1.0, self.tempo / self.cfg["duracao"])
        punho = pygame.Rect(0, 0, 18, 18)
        punho.center = (
            round(r.left + r.width * (0.3 + 0.5 * p))
            if self.direcao > 0
            else round(r.right - r.width * (0.3 + 0.5 * p)),
            r.centery,
        )
        pygame.draw.rect(tela, self.cfg["cor"], punho)
        # Linhas de impacto saindo do punho.
        frente = punho.right if self.direcao > 0 else punho.left
        for dy in (-12, 0, 12):
            x2 = frente + self.direcao * (8 + round(10 * p))
            pygame.draw.line(
                tela,
                (255, 255, 255),
                (frente, punho.centery + dy // 2),
                (x2, punho.centery + dy),
                2,
            )


# ---------------------------------------------------------------------------------
# Dark
# ---------------------------------------------------------------------------------


def _ate_a_parede(
    origem: tuple[int, int], direcao: int, alcance: int, grossura: int, solidos: list
) -> pygame.Rect:
    """Retângulo do raio, da origem até o alcance ou até a primeira parede."""
    x, y = origem
    comprimento = alcance
    for i in range(0, alcance + 1, 6):  # anda de 6 em 6 px procurando parede
        ponto = pygame.Rect(x + direcao * i, y - grossura // 2, 6, grossura)
        if ponto.collidelist(solidos) != -1:
            comprimento = i
            break
    if direcao > 0:
        return pygame.Rect(x, y - grossura // 2, comprimento, grossura)
    return pygame.Rect(x - comprimento, y - grossura // 2, comprimento, grossura)


class RaioNegro(Golpe):
    """Raio negro: um risco de aviso, depois um raio que atravessa TODOS os inimigos da linha."""

    def __init__(self, cfg: dict, corpo: pygame.Rect, direcao: int):
        super().__init__(cfg)
        self.origem = _mao(corpo, direcao)
        self.direcao = direcao
        self.rect = pygame.Rect(self.origem, (0, 0))

    @property
    def disparando(self) -> bool:
        return self.tempo >= self.cfg["preparo"]

    @property
    def tremor(self) -> float:
        return self.cfg["tremor"] if self.disparando and self.ativo else 0.0

    def atualizar(self, dt, solidos, inimigos, projeteis) -> None:
        super().atualizar(dt, solidos, inimigos, projeteis)
        cfg = self.cfg
        self.rect = _ate_a_parede(
            self.origem, self.direcao, cfg["alcance"], cfg["grossura"], solidos
        )
        if self.disparando:
            for inimigo in inimigos:
                if inimigo.rect.colliderect(self.rect):
                    self._acertar(inimigo)
        if self.tempo >= cfg["preparo"] + cfg["duracao"]:
            self.ativo = False

    def desenhar(self, tela, camera) -> None:
        r = camera.na_tela(self.rect)
        if not self.disparando:  # aviso: só um risco fino
            pygame.draw.line(
                tela, self.cfg["cor_borda"], (r.left, r.centery), (r.right, r.centery), 2
            )
            return
        pygame.draw.rect(tela, self.cfg["cor_borda"], r.inflate(0, 6))
        pygame.draw.rect(tela, self.cfg["cor"], r)
        # Faíscas violeta ao longo do raio (mudam a cada quadro: parece energia).
        passo = 22
        for i, x in enumerate(range(r.left, r.right, passo)):
            dy = (-1) ** (i + int(self.tempo * 30)) * (self.cfg["grossura"] // 2 + 3)
            pygame.draw.rect(tela, self.cfg["cor_borda"], (x, r.centery + dy - 1, 6, 3))


class EsferaNegra(Golpe):
    """Poder da escuridão: uma esfera voa um pouco e vira um buraco negro que suga."""

    def __init__(self, cfg: dict, corpo: pygame.Rect, direcao: int):
        super().__init__(cfg)
        self.direcao = direcao
        mx, my = _mao(corpo, direcao)
        self.x, self.y = float(mx + direcao * cfg["raio_esfera"]), float(my)
        self.aberto = False  # False = esfera voando; True = buraco negro
        self.tempo_aberto = 0.0
        self.tempo_dentro: dict[int, float] = {}  # quanto tempo cada inimigo está no raio

    @property
    def centro(self) -> tuple[int, int]:
        return round(self.x), round(self.y)

    @property
    def rect(self) -> pygame.Rect:
        r = self.cfg["raio_esfera"]
        caixa = pygame.Rect(0, 0, 2 * r, 2 * r)
        caixa.center = self.centro
        return caixa

    @property
    def tremor(self) -> float:
        return self.cfg["tremor"] if self.aberto and self.ativo else 0.0

    def atualizar(self, dt, solidos, inimigos, projeteis) -> None:
        super().atualizar(dt, solidos, inimigos, projeteis)
        cfg = self.cfg
        if not self.aberto:
            self.x += self.direcao * cfg["velocidade"] * dt
            if self.tempo >= cfg["voo"] or self.rect.collidelist(solidos) != -1:
                self.aberto = True
            return
        self.tempo_aberto += dt
        cx, cy = self.centro
        for inimigo in inimigos:
            if not inimigo.vivo:
                continue
            dx, dy = cx - inimigo.rect.centerx, cy - inimigo.rect.centery
            distancia = math.hypot(dx, dy)
            if distancia > cfg["raio_puxao"]:
                continue
            chave = id(inimigo)
            self.tempo_dentro[chave] = self.tempo_dentro.get(chave, 0.0) + dt
            if distancia <= cfg["raio_centro"] or self.tempo_dentro[chave] >= cfg["tempo_sugar"]:
                self._acertar(inimigo)
            elif distancia > 0:  # puxa para o centro, sem tirar do território dele
                passo = min(distancia, cfg["forca_puxao"] * dt)
                inimigo.x += dx / distancia * passo
                inimigo.x = max(
                    inimigo.area.left, min(inimigo.x, inimigo.area.right - inimigo.rect.w)
                )
                inimigo.rect.x = round(inimigo.x)
        for projetil in projeteis:  # sementes por perto são sugadas
            px, py = projetil.rect.center
            if projetil.ativo and math.hypot(cx - px, cy - py) <= cfg["raio_puxao"]:
                projetil.ativo = False
        if self.tempo_aberto >= cfg["duracao"]:
            self.ativo = False

    def desenhar(self, tela, camera) -> None:
        cfg = self.cfg
        cx, cy = self.centro
        cx, cy = cx - round(camera.x), cy - round(camera.y)
        if not self.aberto:
            pygame.draw.circle(tela, cfg["cor_borda"], (cx, cy), cfg["raio_esfera"] + 2)
            pygame.draw.circle(tela, cfg["cor"], (cx, cy), cfg["raio_esfera"])
            return
        # Buraco negro: anéis que encolhem em direção ao centro (o "sugar").
        p = self.tempo_aberto
        for i in range(3):
            fase = (p * 1.6 + i / 3) % 1.0
            raio = round(cfg["raio_puxao"] * (1 - fase))
            if raio > cfg["raio_centro"]:
                pygame.draw.circle(tela, cfg["cor_borda"], (cx, cy), raio, 2)
        pygame.draw.circle(tela, cfg["cor_borda"], (cx, cy), cfg["raio_centro"] + 3)
        pygame.draw.circle(tela, cfg["cor"], (cx, cy), cfg["raio_centro"])


TIPOS = {
    "disparo_luz": DisparoLuz,
    "soco": Soco,
    "raio_negro": RaioNegro,
    "esfera_negra": EsferaNegra,
}
