"""Os ataques de Angel e Dark (Parte 11). Cada ataque solta um "golpe" na fase.

O golpe é como o projétil dos inimigos, mas ao contrário: ele procura inimigos
para acertar. A cena cuida da lista de golpes (igual à de projéteis) e, a cada
quadro, chama `atualizar` passando os sólidos, os inimigos e os projéteis.

Regras de todo golpe:
- acerta cada inimigo UMA vez só (`atingidos`);
- quem é acertado chama `levar_golpe(dano)`. Os inimigos de hoje são derrotados
  com 1 golpe; o sub-chefe vai descontar o dano da vida dele;
- `tremor` diz quanto a tela treme agora (0 = nada).

Tudo é desenhado com formas de cor cheia, sem transparência por pixel (leve na web).
O brilho (Parte 15) soma cor na tela, como luz: ver habilidades/efeitos.py.
"""

import math
import random

import pygame

from jogo.personagens.habilidades.efeitos import brilho, estrela, faiscas

DURACAO_ONDA = 0.30  # tempo da onda de choque do soco (o "estrondo")


def _mao(corpo: pygame.Rect, direcao: int) -> tuple[int, int]:
    """De onde o ataque sai: a frente do corpo, um pouco acima do meio."""
    return (corpo.right if direcao > 0 else corpo.left), corpo.centery - 4


class Golpe:
    """Todo golpe é criado com (cfg, corpo de quem atacou, direção: 1 ou -1)."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.dano = cfg.get("dano", 0)  # efeitos (como o lampejo do teletransporte) não têm dano
        self.tempo = 0.0
        self.ativo = True
        self.atingidos: set[int] = set()  # id() dos inimigos já acertados
        self.sons: list[str] = []  # a cena recolhe e toca (Parte 16)

    @property
    def tremor(self) -> float:
        return 0.0

    def _acertar(self, inimigo, **efeito) -> bool:
        """Acerta `inimigo` se ele ainda está vivo e não foi acertado por este golpe.

        `efeito` diz como ele cai: arremesso=(vx, vy) (voa longe),
        sugar_para=(x, y) (encolhe girando para dentro do buraco negro) ou
        tostar=True (o raio deixa tostado).
        """
        if not inimigo.vivo or id(inimigo) in self.atingidos:
            return False
        self.atingidos.add(id(inimigo))
        if "sugar_para" not in efeito:  # para onde o golpe ia: o escudo usa (Parte 22)
            efeito["direcao"] = getattr(self, "direcao", None)
        inimigo.levar_golpe(self.dano, **efeito)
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

    def soprar(self, vx: float, dt: float) -> None:
        """O vento leva a luz junto (Parte 21)."""
        self.x += vx * dt
        self.rect.x = round(self.x)

    def desenhar(self, tela, camera) -> None:
        """Uma bola de luz com brilho em volta e um rastro de estrelinhas."""
        r = camera.na_tela(self.rect)
        cor, borda = self.cfg["cor"], self.cfg["cor_borda"]
        sorteio = random.Random(int(self.tempo * 40))
        for i in range(6):  # rastro: brilhos cada vez menores atrás
            x = r.centerx - self.direcao * (8 + i * 9)
            y = r.centery + sorteio.randint(-3, 3)
            brilho(tela, (x, y), 10 - i, borda, 0.7 - i * 0.1)
            if i % 2:
                estrela(tela, (x, y), 4 - i // 2, cor)
        brilho(tela, r.center, 26, borda, 0.9)
        brilho(tela, r.center, 14, cor, 1.0)
        pygame.draw.ellipse(tela, borda, r)
        pygame.draw.ellipse(tela, cor, r.inflate(-6, -4))
        pygame.draw.ellipse(tela, (255, 255, 255), r.inflate(-12, -6))
        estrela(tela, r.center, 7 + sorteio.randint(0, 3), (255, 255, 255))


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
        self.tempo_impacto = None  # quando acertou: começa a onda de choque

    @property
    def tremor(self) -> float:
        if self.tempo_impacto is None or not self.ativo:
            return 0.0
        # Estrondo: treme forte no impacto e vai acalmando.
        return self.cfg["tremor"] * max(0.0, 1 - (self.tempo - self.tempo_impacto) / DURACAO_ONDA)

    def atualizar(self, dt, solidos, inimigos, projeteis) -> None:
        super().atualizar(dt, solidos, inimigos, projeteis)
        cfg = self.cfg
        if self.tempo <= cfg["duracao"]:  # só acerta enquanto o soco está "no ar"
            arremesso = (self.direcao * cfg["arremesso_x"], -cfg["arremesso_y"])
            for inimigo in inimigos:
                if inimigo.rect.colliderect(self.rect) and self._acertar(
                    inimigo, arremesso=arremesso
                ):
                    self._impacto()
            if cfg.get("destroi_projeteis"):
                for projetil in projeteis:
                    if projetil.ativo and projetil.rect.colliderect(self.rect):
                        projetil.ativo = False
                        self._impacto()
        fim = cfg["duracao"] if self.tempo_impacto is None else self.tempo_impacto + DURACAO_ONDA
        if self.tempo >= fim:
            self.ativo = False

    def _impacto(self) -> None:
        self.acertou_algo = True
        if self.tempo_impacto is None:
            self.tempo_impacto = self.tempo
            self.sons.append("personagens/estrondo")

    def desenhar(self, tela, camera) -> None:
        r = camera.na_tela(self.rect)
        if self.tempo_impacto is not None:
            self._desenhar_onda(tela, r)
        if self.tempo > self.cfg["duracao"]:
            return
        p = min(1.0, self.tempo / self.cfg["duracao"])
        punho = pygame.Rect(0, 0, 18, 18)
        punho.center = (
            round(r.left + r.width * (0.3 + 0.5 * p))
            if self.direcao > 0
            else round(r.right - r.width * (0.3 + 0.5 * p)),
            r.centery,
        )
        brilho(tela, punho.center, 24, self.cfg["cor"], 0.8)
        pygame.draw.circle(tela, self.cfg["cor"], punho.center, 10)
        pygame.draw.circle(tela, (255, 255, 255), punho.center, 5)
        # Linhas de velocidade atrás do punho e de impacto na frente.
        frente = punho.right if self.direcao > 0 else punho.left
        atras = punho.left if self.direcao > 0 else punho.right
        for dy in (-12, 0, 12):
            x2 = frente + self.direcao * (8 + round(10 * p))
            pygame.draw.line(
                tela,
                (255, 255, 255),
                (frente, punho.centery + dy // 2),
                (x2, punho.centery + dy),
                2,
            )
        for dy in (-7, 0, 7):
            x2 = atras - self.direcao * (10 + round(14 * p))
            pygame.draw.line(
                tela, self.cfg["cor"], (atras, punho.centery + dy), (x2, punho.centery + dy), 2
            )

    def _desenhar_onda(self, tela, r: pygame.Rect) -> None:
        """O estrondo: dois anéis que crescem, faíscas e poeira saindo do ponto do impacto."""
        p = min(1.0, (self.tempo - self.tempo_impacto) / DURACAO_ONDA)
        centro = (r.centerx + self.direcao * r.width // 4, r.centery)
        raio = self.cfg["onda_raio"]
        brilho(tela, centro, raio * (0.6 + 0.6 * p), self.cfg["cor"], 1 - p)  # o clarão
        brilho(tela, centro, raio * 0.4, (255, 255, 255), (1 - p) * 0.8)
        faiscas(tela, centro, p, 14, raio * 1.2, (255, 246, 196), id(self) % 9973, 4)
        pygame.draw.circle(tela, (255, 255, 255), centro, max(3, round(raio * p)), 3)
        pygame.draw.circle(tela, self.cfg["cor"], centro, max(2, round(raio * 0.6 * p)), 2)
        for i in range(8):
            angulo = i * math.pi / 4 + 0.3
            d = 10 + raio * 0.9 * p
            x, y = centro[0] + math.cos(angulo) * d, centro[1] + math.sin(angulo) * d
            lado = 6 if i % 2 else 4
            pygame.draw.rect(
                tela, (255, 240, 200), (round(x) - lado // 2, round(y) - lado // 2, lado, lado)
            )


# ---------------------------------------------------------------------------------
# Teletransporte (Angel, Parte 12): só um efeito, não acerta ninguém
# ---------------------------------------------------------------------------------


class Lampejo(Golpe):
    """Brilho de onde a Angel sumiu e de onde ela apareceu."""

    DURACAO = 0.28

    def __init__(self, cfg: dict, origem: pygame.Rect, destino: pygame.Rect):
        super().__init__(cfg)
        self.origem, self.destino = origem.copy(), destino.copy()

    def atualizar(self, dt, solidos, inimigos, projeteis) -> None:
        super().atualizar(dt, solidos, inimigos, projeteis)
        if self.tempo >= self.DURACAO:
            self.ativo = False

    def desenhar(self, tela, camera) -> None:
        p = self.tempo / self.DURACAO
        # Origem: a silhueta some se fechando numa linha; destino: abre de uma linha.
        for rect, fechando in ((self.origem, True), (self.destino, False)):
            r = camera.na_tela(rect)
            escala = (1 - p) if fechando else p
            largura = max(2, round(r.width * escala))
            faixa = pygame.Rect(0, 0, largura, r.height + 8)
            faixa.center = r.center
            forca = 1 - p if fechando else min(1.0, p * 2) * (1 - p * 0.5)
            brilho(tela, r.center, r.height * 0.9, self.cfg["cor_borda"], forca)
            pygame.draw.rect(tela, self.cfg["cor_borda"], faixa)
            pygame.draw.rect(tela, self.cfg["cor"], faixa.inflate(-4, -4))
            for i in range(6):  # penas de luz: sobem girando de leve
                y = r.bottom - round((i * 11 + p * 50) % (r.height + 10))
                x = r.centerx + round(math.sin(p * 9 + i) * (8 + i * 2))
                pena = pygame.Rect(0, 0, 4, 9)
                pena.center = (x, y)
                pygame.draw.ellipse(tela, (255, 255, 255) if i % 2 else self.cfg["cor"], pena)
                estrela(tela, (x + 6, y - 4), 3, self.cfg["cor"])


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
                    self._acertar(inimigo, tostar=True)
        if self.tempo >= cfg["preparo"] + cfg["duracao"]:
            self.ativo = False

    def desenhar(self, tela, camera) -> None:
        r = camera.na_tela(self.rect)
        if not self.disparando:  # aviso: só um risco fino
            pygame.draw.line(
                tela, self.cfg["cor_borda"], (r.left, r.centery), (r.right, r.centery), 2
            )
            return
        # Descarga elétrica: um zigue-zague que muda de forma 30 vezes por segundo.
        sorteio = random.Random(int(self.tempo * 30))  # mesmo quadro = mesmo desenho
        zigue = self.cfg["zigue"]
        inicio = r.left if self.direcao > 0 else r.right
        pontos = [(inicio, r.centery)]
        for x in range(18, r.width, 18):
            pontos.append((inicio + self.direcao * x, r.centery + sorteio.randint(-zigue, zigue)))
        pontos.append((inicio + self.direcao * r.width, r.centery))
        if len(pontos) < 2:
            return
        grossura = self.cfg["grossura"]
        for x, y in pontos[::2]:  # o brilho violeta em volta da descarga
            brilho(tela, (x, y), 22, self.cfg["cor_borda"], 0.45)
        brilho(tela, pontos[-1], 30, self.cfg["cor_borda"], 0.8)  # onde a descarga bate
        pygame.draw.lines(tela, self.cfg["cor"], False, pontos, grossura)  # corpo roxo-escuro
        pygame.draw.lines(
            tela, self.cfg["cor_borda"], False, pontos, max(2, grossura // 4)
        )  # miolo
        for x, y in pontos[2:-1:3]:  # galhinhos da descarga
            ponta = (
                x + self.direcao * sorteio.randint(6, 16),
                y + sorteio.choice((-1, 1)) * zigue * 2,
            )
            pygame.draw.line(tela, self.cfg["cor_borda"], (x, y), ponta, 2)
        # Faíscas saltando da ponta e da mão.
        faiscas(
            tela, pontos[-1], (self.tempo * 6) % 1, 6, 26, (220, 170, 255), int(self.tempo * 30)
        )
        faiscas(
            tela, pontos[0], (self.tempo * 8) % 1, 4, 14, (220, 170, 255), int(self.tempo * 30) + 7
        )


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
                self.sons.append("personagens/buraco_negro")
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
            # Quanto mais perto, mais ele estica e gira (o desenho; o corpo não muda).
            inimigo.puxao = (cx, cy, 1 - distancia / cfg["raio_puxao"])
            if distancia <= cfg["raio_centro"] or self.tempo_dentro[chave] >= cfg["tempo_sugar"]:
                self._acertar(inimigo, sugar_para=(cx, cy))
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
        borda, escuro = cfg["cor_borda"], cfg["cor"]
        if not self.aberto:  # a esfera voando, com fiapos girando em volta
            brilho(tela, (cx, cy), cfg["raio_esfera"] * 3, borda, 0.7)
            for i in range(3):
                a = self.tempo * 14 + i * 2.1
                ponto = (cx + math.cos(a) * 13, cy + math.sin(a) * 13)
                pygame.draw.circle(tela, borda, (round(ponto[0]), round(ponto[1])), 2)
            pygame.draw.circle(tela, borda, (cx, cy), cfg["raio_esfera"] + 2)
            pygame.draw.circle(tela, escuro, (cx, cy), cfg["raio_esfera"])
            return
        # Buraco negro: anéis que encolhem e partículas em espiral caindo no centro.
        p = self.tempo_aberto
        fim = min(1.0, (cfg["duracao"] - p) / 0.2)  # fecha nos últimos instantes
        abre = min(1.0, p / 0.15)
        forca = abre * fim
        brilho(tela, (cx, cy), cfg["raio_puxao"] * 0.7, borda, 0.35 * forca)
        for i in range(3):
            fase = (p * 1.6 + i / 3) % 1.0
            raio = round(cfg["raio_puxao"] * (1 - fase) * forca)
            if raio > cfg["raio_centro"]:
                pygame.draw.circle(tela, borda, (cx, cy), raio, 2)
        for i in range(26):  # espiral: cada partícula gira e cai para o centro
            fase = (p * 0.9 + i / 26) % 1.0
            raio = cfg["raio_centro"] + (cfg["raio_puxao"] - cfg["raio_centro"]) * (1 - fase)
            a = i * 2.4 + fase * 7
            x, y = cx + math.cos(a) * raio * forca, cy + math.sin(a) * raio * 0.55 * forca
            cor = (230, 200, 255) if i % 3 == 0 else borda
            lado = 3 + (i % 2)
            pygame.draw.rect(tela, cor, (round(x) - lado // 2, round(y) - lado // 2, lado, lado))
        centro = max(2, round((cfg["raio_centro"] + 3) * forca))
        pygame.draw.circle(tela, borda, (cx, cy), centro)
        pygame.draw.circle(tela, escuro, (cx, cy), max(1, centro - 3))
        pygame.draw.circle(tela, (230, 200, 255), (cx, cy), centro, 1)  # o anel de luz


TIPOS = {
    "disparo_luz": DisparoLuz,
    "soco": Soco,
    "raio_negro": RaioNegro,
    "esfera_negra": EsferaNegra,
}
