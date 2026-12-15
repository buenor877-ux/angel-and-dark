"""General do Vento: o sub-chefe da Fase 2, Medieval (Parte 24, docs/09).

Um cavaleiro de armadura com lança, corrompido pelo vilão, no topo da torre. Ele
alterna dois ataques, sempre com aviso:
- **Investida:** recua e brilha (o aviso), depois corre com a lança em linha reta
  até bater num degrau ou na ponta da arena. Os degraus da arena são abrigo.
- **Rajada:** gira a lança acima da cabeça (o aviso: as bandeiras dele viram) e
  sopra o vento contra o jogador, empurrando para os espinhos da entrada da arena.
  É mais forte que o vento da fase: nem parado no chão o jogador firma os pés.
  Atrás de um degrau, o vento não pega. A sombra do Dark não é levada.

Com metade da vida, a **2ª etapa**: avisa mais rápido, a rajada dura mais e troca
de lado, e entra o **pulo com a lança**: o chão racha onde ele vai cair (como as
raízes da Árvore), ele salta e crava a lança ali.

Purificado: a armadura perde o roxo, o vento vira brisa. Desenhado com a folha do
ChatGPT (Parte 26); sem ela, por código (o prompt está no docs/09).
"""

import math

import pygame

from jogo.inimigos.chefes.arvore_ancia import EstadoChefe, chao_embaixo
from jogo.personagens.sprites import folha


def _misturar(a, b, p: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b, strict=True))


class GeneralDoVento:
    nome = "General do Vento"
    mensagem_purificacao = "O General do Vento foi purificado!"

    def __init__(self, area: pygame.Rect, cfg: dict, arena: pygame.Rect | None = None):
        self.cfg = cfg
        self.area = pygame.Rect(area)  # o corpo, onde ele começa
        self.arena = pygame.Rect(arena) if arena is not None else self.area.inflate(800, 0)
        self.vida_max = cfg["vida"]
        self.rect = self.area.copy()
        self.folha = folha("general_do_vento", "inimigos")  # None: desenhado por código
        self.reiniciar()

    def reiniciar(self) -> None:
        self.rect = self.area.copy()
        self.x = float(self.rect.x)
        self.vida = self.vida_max
        self.estado = EstadoChefe.DORMINDO
        self.tempo_invulneravel = 0.0
        self.tempo_estado = 0.0
        self.olhando = -1  # começa olhando para a entrada da arena
        self.ataque = None  # "investida", "rajada" ou "pulo"
        self.fase_ataque = None  # "aviso" ou "ataque"
        self.cronometro = 0.0  # tempo que falta nesta fase do ataque
        self.pausa = self.cfg["pausa"][0]
        self.proximo = 0  # índice no ciclo de ataques
        self.lado_rajada = -1
        self.rajadas = 0  # quantas rajadas já soprou (na etapa 2, cada uma troca de lado)
        self.alvo_pulo = 0.0  # x onde ele vai cair
        self.base_pulo = 0.0
        self.saida_pulo = (0.0, 0.0)
        self.impacto = 0.0  # > 0: a onda do pulo machuca
        self.disparos: list = []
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
    def purificada(self) -> bool:  # o nome que a cena usa para "o chefe já foi vencido"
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

    @property
    def lanca(self) -> pygame.Rect | None:
        """A ponta da lança na investida (machuca, além do corpo)."""
        if self.ataque != "investida" or self.fase_ataque != "ataque":
            return None
        r = pygame.Rect(0, 0, self.cfg["alcance_lanca"], 14)
        r.centery = self.rect.centery
        if self.olhando > 0:
            r.left = self.rect.right
        else:
            r.right = self.rect.left
        return r

    def machuca(self, rect: pygame.Rect) -> bool:
        if not self.vivo:
            return False
        lanca = self.lanca
        return rect.colliderect(self.rect) or (lanca is not None and lanca.colliderect(rect))

    def perigos(self) -> list[pygame.Rect]:
        """A onda de choque do pulo com a lança, logo depois de cair."""
        if self.impacto <= 0:
            return []
        onda = pygame.Rect(0, 0, self.cfg["pulo"]["largura_onda"], 40)
        onda.midbottom = self.rect.midbottom
        return [onda]

    @property
    def tremor(self) -> float:
        if self.impacto > 0:
            return self.cfg["pulo"]["tremor"]
        if self.ataque == "pulo" and self.fase_ataque == "aviso":
            return 1.0
        return 0.0

    # ---------- o vento dele ----------

    def empurrao(self, rect: pygame.Rect, no_chao: bool) -> tuple[float, float]:
        """O vento da rajada: em toda a arena, menos atrás de um degrau (a cena testa)."""
        if not self.vivo or self.ataque != "rajada" or self.fase_ataque != "ataque":
            return 0.0, 0.0
        if not self.arena.colliderect(rect):
            return 0.0, 0.0
        return self.lado_rajada * self.cfg["rajada"]["forca"], 0.0

    # ---------- a luta ----------

    def atualizar(self, dt: float, solidos: list[pygame.Rect], alvo: pygame.Rect) -> None:
        self.tempo_invulneravel = max(0.0, self.tempo_invulneravel - dt)
        self.tempo_estado += dt
        self.impacto = max(0.0, self.impacto - dt)
        if self.estado == EstadoChefe.PURIFICANDO:
            if self.tempo_estado >= self.cfg["tempo_purificacao"]:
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
        if self.fase_ataque == "aviso":
            if self.cronometro <= 0:
                self._soltar(alvo)
            return
        if self.ataque == "investida":
            self._correr(dt, solidos)
        elif self.ataque == "pulo":
            self._saltar(dt)
        elif self.cronometro <= 0:  # rajada: acabou o tempo
            self._terminar()

    def _comecar_ataque(self, alvo: pygame.Rect, solidos: list[pygame.Rect]) -> None:
        ciclo = self.cfg["ciclo"][self.etapa - 1]
        self.ataque = ciclo[self.proximo % len(ciclo)]
        self.proximo += 1
        self.fase_ataque = "aviso"
        i = self.etapa - 1
        cfg = self.cfg[self.ataque]
        self.cronometro = cfg["aviso"][i]
        if self.ataque == "rajada":
            # Sopra para o lado contrário de onde ele está (empurra o jogador para longe
            # dele). Na etapa 2, troca de lado a cada rajada.
            centro = self.arena.centerx
            longe = -1 if self.rect.centerx > centro else 1
            troca = self.etapa == 2 and self.rajadas % 2 == 1
            self.lado_rajada = -longe if troca else longe
            self.rajadas += 1
            self.sons.append("inimigos/gargula")
        elif self.ataque == "pulo":
            self.alvo_pulo = float(alvo.centerx)
            self.base_pulo = chao_embaixo(self.alvo_pulo, alvo.bottom, solidos)
            self.sons.append("inimigos/raiz_aviso")
        else:
            self.sons.append("inimigos/espada")

    def _soltar(self, alvo: pygame.Rect) -> None:
        cfg = self.cfg[self.ataque]
        self.fase_ataque = "ataque"
        if self.ataque == "rajada":
            self.cronometro = cfg["duracao"][self.etapa - 1]
            self.sons.append("personagens/velocidade")
        elif self.ataque == "pulo":
            self.cronometro = cfg["tempo_no_ar"]
            self.saida_pulo = (float(self.rect.centerx), float(self.rect.bottom))
            self.sons.append("inimigos/mergulho")
        else:
            self.olhando = 1 if alvo.centerx > self.rect.centerx else -1
            self.sons.append("inimigos/investida")

    def _correr(self, dt: float, solidos: list[pygame.Rect]) -> None:
        passo = self.olhando * self.cfg["investida"]["velocidade"] * dt
        self.x += passo
        self.rect.x = round(self.x)
        bateu = self.rect.collidelist(solidos) != -1
        fora = self.rect.left < self.arena.left or self.rect.right > self.arena.right
        if bateu or fora:
            self.x -= passo
            self.rect.x = round(self.x)
            self.rect.clamp_ip(self.arena)
            self.x = float(self.rect.x)
            self.sons.append("inimigos/escudo")
            self._terminar()

    def _saltar(self, dt: float) -> None:
        """Um arco do lugar de saída até o alvo marcado; ao cair, a onda de choque."""
        cfg = self.cfg["pulo"]
        p = 1 - max(0.0, self.cronometro) / cfg["tempo_no_ar"]
        x0, y0 = self.saida_pulo
        x = x0 + (self.alvo_pulo - x0) * p
        base = y0 + (self.base_pulo - y0) * p
        altura = math.sin(p * math.pi) * cfg["altura"]
        self.rect.midbottom = (round(x), round(base - altura))
        self.x = float(self.rect.x)
        if self.cronometro <= 0:
            self.rect.midbottom = (round(self.alvo_pulo), round(self.base_pulo))
            self.rect.clamp_ip(self.arena)
            self.x = float(self.rect.x)
            self.impacto = cfg["tempo_onda"]
            self.sons.append("personagens/estrondo")
            self._terminar()

    def _terminar(self) -> None:
        self.ataque = None
        self.fase_ataque = None
        self.pausa = self.cfg["pausa"][self.etapa - 1]

    # ---------- desenho (por código, até a arte chegar) ----------

    def _purificacao(self) -> float:
        if self.estado == EstadoChefe.PURIFICADA:
            return 1.0
        if self.estado == EstadoChefe.PURIFICANDO:
            return min(1.0, self.tempo_estado / self.cfg["tempo_purificacao"])
        return 0.0

    def animacao(self, tempo: float) -> tuple[str, int]:
        """O quadro do sprite pelo que ele está fazendo."""
        if self.impacto > 0:
            return "cravando", 0
        if self.ataque == "pulo" and self.fase_ataque == "ataque":
            return "pulo", 0
        if self.ataque == "investida":
            if self.fase_ataque == "aviso":
                return "recuando", 0
            return "investindo", int(tempo * 14)
        if self.ataque == "rajada":
            return "girando", int(tempo * (14 if self.fase_ataque == "ataque" else 7))
        return "parado", int(tempo * 2)

    def _desenhar_sprite(self, tela: pygame.Surface, camera, tempo: float) -> None:
        f = self.folha
        p = self._purificacao()
        r = camera.na_tela(self.rect)
        if self.ataque == "investida" and self.fase_ataque == "aviso":  # recua tremendo
            r = r.move(-self.olhando * 6 + round(math.sin(tempo * 50) * 2), 0)
        if self.ataque == "pulo" and self.fase_ataque == "aviso":  # treme antes de pular
            r = r.move(round(math.sin(tempo * 60) * 2), 0)
        anim, i = self.animacao(tempo)
        quadro = f.quadro(anim, i, self.olhando)
        lugar = quadro.get_rect(midbottom=r.midbottom)
        if p >= 1:
            quadro = f.quadro("purificado", 0, self.olhando)
            tela.blit(quadro, quadro.get_rect(midbottom=r.midbottom))
        else:
            tela.blit(quadro, lugar)
            if p > 0:  # purificando: o cavaleiro de prata vai aparecendo por cima
                limpo = f.quadro("purificado", 0, self.olhando)
                limpo.set_alpha(round(255 * p))
                tela.blit(limpo, limpo.get_rect(midbottom=r.midbottom))
                limpo.set_alpha(None)
        if self.fase_ataque == "aviso" and int(tempo * 14) % 2 == 0:  # vermelho = vou atacar
            sil = f.silhueta(anim, i, self.olhando, tuple(self.cfg["cor_aviso"]))
            sil.set_alpha(110)
            tela.blit(sil, lugar)
            sil.set_alpha(None)
        if self.tempo_invulneravel > 0 and int(self.tempo_invulneravel * 30) % 2 == 0:
            sil = f.silhueta(anim, i, self.olhando, (255, 255, 255))  # piscou: levou o golpe
            sil.set_alpha(150)
            tela.blit(sil, lugar)
            sil.set_alpha(None)
        self._desenhar_efeitos(tela, camera, tempo, r)

    def _desenhar_efeitos(self, tela, camera, tempo: float, r: pygame.Rect) -> None:
        """O que o sprite não desenha: a rajada, a onda do pulo e os brilhos da purificação."""
        if self.ataque == "rajada" and self.fase_ataque == "ataque":
            self._desenhar_rajada(tela, camera, tempo)
        for onda in self.perigos():
            pygame.draw.ellipse(tela, (230, 236, 250), camera.na_tela(onda), 3)
        if self.estado == EstadoChefe.PURIFICANDO:
            for i in range(6):
                y = r.bottom - round((tempo * 110 + i * 30) % (r.height + 80))
                pygame.draw.rect(
                    tela, (230, 240, 255), (r.left + 6 + i * (r.width - 12) // 5, y, 4, 4)
                )

    def desenhar(self, tela: pygame.Surface, camera, tempo: float) -> None:
        cfg = self.cfg
        p = self._purificacao()
        if self.ataque == "pulo" and self.fase_ataque == "aviso":  # o chão racha onde vai cair
            self._desenhar_racha(tela, camera, tempo)
        if self.folha is not None:
            self._desenhar_sprite(tela, camera, tempo)
            return
        r = camera.na_tela(self.rect)
        if self.ataque == "investida" and self.fase_ataque == "aviso":  # recua tremendo
            r = r.move(-self.olhando * 6 + round(math.sin(tempo * 50) * 2), 0)
        cor = _misturar(cfg["cor_armadura"], cfg["cor_armadura_purificada"], p)
        avisando = self.fase_ataque == "aviso" and int(tempo * 14) % 2 == 0
        if avisando:
            cor = tuple(cfg["cor_aviso"])
        if self.tempo_invulneravel > 0 and int(self.tempo_invulneravel * 30) % 2 == 0:
            cor = (255, 255, 255)
        frente = self.olhando
        # Capa atrás, do roxo da corrupção ao azul.
        capa = _misturar(cfg["cor_capa"], cfg["cor_capa_purificada"], p)
        ondula = round(math.sin(tempo * 6) * 4)
        pontas = [
            (r.centerx, r.top + 14),
            (r.centerx - frente * (r.width // 2 + 14), r.bottom - 6 + ondula),
            (r.centerx - frente * 4, r.bottom - 10),
        ]
        pygame.draw.polygon(tela, capa, pontas)
        pygame.draw.rect(tela, cor, r)
        pygame.draw.rect(tela, (40, 34, 50), r, 2)
        # Elmo e viseira: olhos vermelhos corrompido; fechados e calmos purificado.
        elmo = pygame.Rect(0, 0, r.width - 16, 26)
        elmo.midtop = (r.centerx, r.top + 4)
        pygame.draw.rect(tela, _misturar(cor, (255, 255, 255), 0.15), elmo)
        olho_y = elmo.centery
        if p < 1:
            cor_olho = tuple(cfg["cor_olho"]) if not avisando else (255, 230, 120)
            for dx in (-8, 4):
                pygame.draw.rect(tela, cor_olho, (elmo.centerx + dx, olho_y - 2, 6, 4))
        else:
            pygame.draw.line(
                tela, (40, 40, 60), (elmo.left + 8, olho_y), (elmo.right - 8, olho_y), 2
            )
        # A lança: para a frente na investida, girando na rajada, em pé no resto.
        cor_lanca = tuple(cfg["cor_lanca"])
        mao = (r.centerx + frente * 10, r.centery)
        if self.ataque == "rajada":
            angulo = tempo * (18 if self.fase_ataque == "ataque" else 9)
            meia = 46
            dx, dy = math.cos(angulo) * meia, math.sin(angulo) * meia * 0.4
            topo = (r.centerx, r.top - 10)
            pygame.draw.line(
                tela, cor_lanca, (topo[0] - dx, topo[1] - dy), (topo[0] + dx, topo[1] + dy), 5
            )
        elif self.ataque == "investida" and self.fase_ataque == "ataque":
            ponta = (mao[0] + frente * (cfg["alcance_lanca"] + 20), mao[1])
            pygame.draw.line(tela, cor_lanca, mao, ponta, 5)
            pygame.draw.polygon(
                tela,
                (230, 230, 240),
                [
                    ponta,
                    (ponta[0] - frente * 12, ponta[1] - 6),
                    (ponta[0] - frente * 12, ponta[1] + 6),
                ],
            )
        else:
            pygame.draw.line(tela, cor_lanca, (mao[0], r.bottom), (mao[0], r.top - 30), 5)
            pygame.draw.polygon(
                tela,
                (230, 230, 240),
                [(mao[0], r.top - 44), (mao[0] - 6, r.top - 30), (mao[0] + 6, r.top - 30)],
            )
        if self.ataque == "rajada" and self.fase_ataque == "ataque":
            self._desenhar_rajada(tela, camera, tempo)
        for onda in self.perigos():  # a onda de choque do pulo
            o = camera.na_tela(onda)
            pygame.draw.ellipse(tela, (230, 236, 250), o, 3)
        if self.estado == EstadoChefe.PURIFICANDO:  # brilhos subindo
            for i in range(6):
                y = r.bottom - round((tempo * 110 + i * 30) % (r.height + 80))
                pygame.draw.rect(
                    tela, (230, 240, 255), (r.left + 6 + i * (r.width - 12) // 5, y, 4, 4)
                )

    def _desenhar_racha(self, tela, camera, tempo: float) -> None:
        x = round(self.alvo_pulo - camera.x)
        y = round(self.base_pulo - camera.y)
        meia = self.cfg["pulo"]["largura_onda"] // 2
        pygame.draw.line(tela, (50, 40, 50), (x - meia, y - 2), (x + meia, y - 2), 3)
        for i, dx in enumerate((-meia, -meia // 2, 0, meia // 2, meia)):
            salto = round(abs(math.sin(tempo * 30 + i)) * 8)
            pygame.draw.rect(tela, (120, 124, 140), (x + dx - 3, y - 6 - salto, 6, 4))

    def _desenhar_rajada(self, tela, camera, tempo: float) -> None:
        a = camera.na_tela(self.arena)
        lado = self.lado_rajada
        for i in range(16):
            y = a.bottom - 60 - (i * 47) % 360
            x = (i * 131 + tempo * 520) % a.width
            x = a.left + (x if lado > 0 else a.width - x)
            fim = round(x - lado * 36)
            pygame.draw.line(tela, (110, 130, 150), (round(x), y + 2), (fim, y + 2), 2)
            pygame.draw.line(tela, (236, 244, 250), (round(x), y), (fim, y), 2)
