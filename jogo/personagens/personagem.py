"""O que Angel e Dark têm em comum: andar, pular, cair, bater nas plataformas,
pisar nos galhos e se pendurar nos cipós.

Angel e Dark herdam desta classe. Os poderes de cada um ficam nas classes filhas.
"""

import math
from enum import Enum

import pygame

from jogo.nucleo import config
from jogo.nucleo.controles import Comandos
from jogo.personagens.habilidades import golpes
from jogo.personagens.habilidades.energia import Energia
from jogo.personagens.sprites import folha
from jogo.personagens.vida import Vida


def carregar_config(chave: str) -> dict:
    """Junta o bloco [movimento] com o bloco do personagem; o do personagem vence."""
    dados = config.carregar("personagens")
    return {**dados["movimento"], **dados[chave]}


class Estado(Enum):
    """Máquina de estados: o que o personagem está fazendo agora."""

    PARADO = "parado"
    ANDANDO = "andando"
    PULANDO = "pulando"
    CAINDO = "caindo"
    PENDURADO = "pendurado"  # no cipó


def _aproximar(valor: float, alvo: float, passo: float) -> float:
    """Move `valor` em direção a `alvo` sem passar dele."""
    if valor < alvo:
        return min(valor + passo, alvo)
    return max(valor - passo, alvo)


class Personagem:
    nome = "Personagem"
    chave = ""  # nome do bloco em config/personagens.toml
    cor_energia = (200, 200, 200)  # cor da barra de energia no HUD

    def __init__(self, cfg: dict, posicao: tuple[float, float]):
        self.cfg = cfg
        self.cor = tuple(cfg["cor"])
        self.rect = pygame.Rect(0, 0, cfg["largura"], cfg["altura"])
        self.inicio = posicao
        self.vida = Vida(config.carregar("personagens")["vida"])
        poderes = config.carregar("poderes")
        self.energia = Energia(poderes["energia"])
        self.cfg_visual = poderes["visual"]
        self.cfg_animacao = config.carregar("personagens")["animacao"]
        self.folha = folha(self.chave)  # None: ainda sem sprite (desenha o retângulo)
        # Os 2 ataques deste personagem (vazio na classe base, que não tem poderes).
        blocos = poderes.get(self.chave, {})
        self.ataques = [blocos[n] for n in ("ataque1", "ataque2") if n in blocos]
        self.poderes = [blocos[n] for n in ("poder1", "poder2") if n in blocos]
        self.reiniciar()

    @classmethod
    def criar(cls, posicao: tuple[float, float]) -> "Personagem":
        """Cria o personagem já com a config dele."""
        return cls(carregar_config(cls.chave), posicao)

    def reiniciar(self) -> None:
        """Volta ao ponto inicial, parado."""
        # Posição guardada em float: o Rect só aceita inteiros e perderia precisão.
        self.x, self.y = float(self.inicio[0]), float(self.inicio[1])
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.no_chao = False
        self.olhando = 1  # 1 = direita, -1 = esquerda (a câmera usa para olhar à frente)
        self.tempo_desde_chao = 999.0  # para o tempo de coiote
        self.tempo_desde_pulo = 999.0  # para o buffer de pulo
        self.estado = Estado.CAINDO
        self.cipo = None  # o cipó em que está pendurado, ou None
        self.tempo_desde_soltar = 999.0  # acabou de soltar um cipó: não agarra de novo já
        self.embalo = False  # saiu de um cipó: mantém a velocidade até pousar
        self.energia.encher()  # voltar ao checkpoint enche a energia, como os corações
        self.recargas = [0.0] * len(self.ataques)  # tempo até poder usar cada ataque de novo
        self.tempo_poder = 0.0  # > 0: asas (Angel) ou sombra (Dark) aparecendo
        self.tempo_animacao = 0.0  # relógio da animação (parado, correndo)
        self.ataque_animado = None  # (qual ataque, tempo que falta) para a pose de ataque
        # Golpes que o personagem acabou de soltar. A cena recolhe e cuida deles,
        # do mesmo jeito que faz com as sementes da planta.
        self.golpes_novos: list = []
        # Sons que aconteceram neste quadro (Parte 16): a cena recolhe e toca.
        self.sons: list[str] = []
        # O que os poderes de cenário mudam (cada personagem ajusta em `usar_poderes`).
        self.multiplicador_velocidade = 1.0
        self.pode_pular = True
        self.pode_atacar = True
        self.pode_agarrar = True
        self.recargas_poder = [0.0] * len(self.poderes)
        self.reiniciar_poderes()
        self._sincronizar_rect()

    # ---------- atualização (chamada todo quadro) ----------

    def atualizar(
        self,
        dt: float,
        comandos: Comandos,
        plataformas: list[pygame.Rect],
        galhos: list[pygame.Rect] = (),
        cipos: list = (),
        vento: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """`galhos`: plataformas de mão única (só seguram quem vem de cima).
        `cipos`: cipós em que dá para agarrar.
        `vento`: o empurrão das rajadas (px/s), já somado pela cena (Parte 21)."""
        self.vida.atualizar(dt)
        self.energia.atualizar(dt)
        self._contar_animacao(dt)
        self.tempo_desde_soltar += dt
        self.recargas_poder = [max(0.0, r - dt) for r in self.recargas_poder]
        self.usar_poderes(dt, comandos, plataformas)
        if self.pode_atacar:
            self._atacar(dt, comandos)
        if self.cipo is not None:
            self._balancar(dt, comandos, plataformas)
            self._atualizar_estado()
            return
        if not self.vida.sem_controle:  # durante o empurrão, o controle não responde
            self._andar(dt, comandos)
            if self.pode_pular:
                self._pular(dt, comandos)
        self._aplicar_gravidade(dt)
        self.vento_x = vento[0] * self.resistencia_vento
        firmeza = self.cfg.get("firmeza_vento", 0)
        if self.no_chao and abs(self.vel_x) < 1 and abs(self.vento_x) <= firmeza:
            self.vento_x = 0.0  # parado no chão, firma os pés: o vento só atrapalha quem anda
        if vento[1] < 0:  # corrente de ar: sobe nela, devagar e sempre
            self.vel_y = min(self.vel_y, vento[1])
            self.no_chao = False
        self._mover_e_colidir(dt, plataformas, galhos)
        if self.no_chao:
            self.embalo = False
        elif self.pode_agarrar:
            self._tentar_agarrar(cipos)
        self._atualizar_estado()

    # ---------- poderes de cenário (cada personagem escreve os seus) ----------

    def reiniciar_poderes(self) -> None:
        """Desliga os poderes de cenário (início, checkpoint)."""

    def usar_poderes(self, dt: float, comandos: Comandos, solidos: list[pygame.Rect]) -> None:
        """Liga e desliga os poderes de cenário. A classe base não tem nenhum."""

    @property
    def resistencia_vento(self) -> float:
        """Quanto o vento leva este personagem (1 = tudo, 0 = nada). O Dark muda."""
        return 1.0

    def _pode_usar(self, i: int) -> bool:
        return i < len(self.poderes) and self.recargas_poder[i] <= 0 and not self.vida.sem_controle

    # ---------- ataques ----------

    def _atacar(self, dt: float, comandos: Comandos) -> None:
        self.tempo_poder = max(0.0, self.tempo_poder - dt)
        self.recargas = [max(0.0, r - dt) for r in self.recargas]
        if self.vida.sem_controle:  # sendo empurrado: não ataca
            return
        for i, apertou in enumerate((comandos.ataque1, comandos.ataque2)):
            if i >= len(self.ataques) or not apertou or self.recargas[i] > 0:
                continue
            cfg = self.ataques[i]
            if not self.energia.gastar(cfg["custo"]):
                continue  # sem energia: a barra pisca e nada acontece
            classe = golpes.TIPOS[cfg["tipo"]]
            self.golpes_novos.append(classe(cfg, self.rect.copy(), self.olhando))
            self.sons.append(cfg["som"])
            self.recargas[i] = cfg["recarga"]
            self.tempo_poder = self.cfg_visual["tempo_poder"]
            self.ataque_animado = (f"ataque{i + 1}", self.cfg_animacao["tempo_ataque"])

    def levar_dano(self, origem_x: float) -> bool:
        """Perde 1 coração e é empurrado para longe de `origem_x`. False = estava invulnerável."""
        if not self.vida.levar_dano():
            return False
        self._largar_cipo()  # levou dano pendurado: cai do cipó
        self.sons.append("personagens/dano")
        lado = 1 if self.rect.centerx >= origem_x else -1
        self.vel_x = lado * self.vida.cfg["empurrao_x"]
        self.vel_y = -self.vida.cfg["empurrao_y"]
        self.no_chao = False
        return True

    def quicar(self, forca: float) -> None:
        """Pulinho para cima ao pisar num inimigo. Segurar o pulo deixa mais alto,
        porque o corte do pulo (soltar o botão) vale aqui também."""
        self.vel_y = -forca
        self.no_chao = False

    def _andar(self, dt: float, comandos: Comandos) -> None:
        direcao = int(comandos.direita) - int(comandos.esquerda)
        if direcao:
            self.olhando = direcao
        if self.embalo and abs(self.vel_x) > self.cfg["velocidade"]:
            # Saiu do cipó mais rápido do que corre: mantém o embalo no ar,
            # a não ser que o jogador puxe para o lado contrário.
            if direcao != -math.copysign(1, self.vel_x):
                return
        alvo = direcao * self.cfg["velocidade"] * self.multiplicador_velocidade
        taxa = self.cfg["aceleracao"] if direcao else self.cfg["desaceleracao"]
        self.vel_x = _aproximar(self.vel_x, alvo, taxa * dt)

    def _pular(self, dt: float, comandos: Comandos) -> None:
        self.tempo_desde_chao = 0.0 if self.no_chao else self.tempo_desde_chao + dt
        self.tempo_desde_pulo = 0.0 if comandos.pulo_apertado else self.tempo_desde_pulo + dt

        pode_pular = self.tempo_desde_chao <= self.cfg["tempo_coiote"]
        quer_pular = self.tempo_desde_pulo <= self.cfg["tempo_buffer_pulo"]
        if pode_pular and quer_pular:
            self.sons.append("personagens/pulo")
            self.vel_y = -self.cfg["forca_pulo"]
            self.no_chao = False
            self.tempo_desde_chao = 999.0  # impede pulo duplo pelo coiote
            self.tempo_desde_pulo = 999.0

        # Pulo variável: soltar o botão enquanto sobe limita a velocidade de subida.
        limite_subida = -self.cfg["forca_pulo"] * self.cfg["corte_pulo"]
        if not comandos.pulo_segurado and self.vel_y < limite_subida:
            self.vel_y = limite_subida

    def _aplicar_gravidade(self, dt: float) -> None:
        self.vel_y = min(self.vel_y + self.cfg["gravidade"] * dt, self.cfg["velocidade_queda_max"])

    def _mover_e_colidir(
        self, dt: float, plataformas: list[pygame.Rect], galhos: list[pygame.Rect] = ()
    ) -> None:
        # Move um eixo de cada vez: assim sabemos de que lado bateu.
        empurrao = getattr(self, "vento_x", 0.0)  # o vento empurra junto (Parte 21)
        self.x += (self.vel_x + empurrao) * dt
        self._sincronizar_rect()
        for p in plataformas:
            if self.rect.colliderect(p):
                if self.vel_x + empurrao > 0:
                    self.rect.right = p.left
                elif self.vel_x + empurrao < 0:
                    self.rect.left = p.right
                self.x = float(self.rect.x)
                self.vel_x = 0.0

        pes_antes = self.rect.bottom
        self.y += self.vel_y * dt
        self._sincronizar_rect()
        self.no_chao = False
        for p in plataformas:
            if self.rect.colliderect(p):
                if self.vel_y > 0:
                    self.rect.bottom = p.top
                    self.no_chao = True
                elif self.vel_y < 0:
                    self.rect.top = p.bottom
                self.y = float(self.rect.y)
                self.vel_y = 0.0

        # Galho: só segura quem estava em cima dele e desceu (por baixo, atravessa).
        if self.vel_y > 0:
            for g in galhos:
                if pes_antes <= g.top < self.rect.bottom and self._em_cima_de(g):
                    self.rect.bottom = g.top
                    self.y = float(self.rect.y)
                    self.vel_y = 0.0
                    self.no_chao = True
                    break

        # Sensor de pé: encostada no chão (sem sobrepor) também conta como no chão.
        # Sem isto, a gravidade de meio pixel por quadro faz o estado piscar.
        if not self.no_chao and self.vel_y >= 0:
            no_galho = any(self.rect.bottom == g.top and self._em_cima_de(g) for g in galhos)
            if no_galho or self.rect.move(0, 1).collidelist(plataformas) != -1:
                self.no_chao = True
                self.vel_y = 0.0
                self.y = float(self.rect.y)

    def _em_cima_de(self, r: pygame.Rect) -> bool:
        """Os pés estão na mesma faixa horizontal de `r`?"""
        return self.rect.right > r.left and self.rect.left < r.right

    # ---------- cipó ----------

    def _tentar_agarrar(self, cipos: list) -> None:
        for cipo in cipos:
            if cipo.segurado or self.tempo_desde_soltar < cipo.cfg["tempo_sem_pegar"]:
                continue
            raio = cipo.onde_pegar(self.rect)
            if raio is not None:
                cipo.pegar(raio, self.vel_x, self.vel_y)
                self.sons.append("personagens/cipo_pegar")
                self.cipo = cipo
                self.embalo = False
                self._seguir_cipo()
                return

    def _balancar(self, dt: float, comandos: Comandos, plataformas: list[pygame.Rect]) -> None:
        cipo = self.cipo
        if comandos.pulo_apertado:
            self._soltar_cipo()
            return
        direcao = int(comandos.direita) - int(comandos.esquerda)
        if direcao:
            self.olhando = direcao
        angulo_antes = cipo.angulo
        cipo.atualizar(dt, direcao)
        self._seguir_cipo()
        if self.rect.collidelist(plataformas) != -1:  # o balanço bateu numa parede
            cipo.desfazer(angulo_antes)
            self._seguir_cipo()
        self.vel_x, self.vel_y = cipo.velocidade()

    def _seguir_cipo(self) -> None:
        """Põe a mão do personagem no ponto em que ele segura o cipó."""
        mx, my = self.cipo.ponto(self.cipo.raio)
        self.x = mx - self.rect.width / 2
        self.y = my - self.cipo.cfg["mao"]
        self._sincronizar_rect()
        self.no_chao = False

    def _soltar_cipo(self) -> None:
        """Pulo para fora do cipó: leva a velocidade do balanço e ganha um impulso para cima."""
        cfg = self.cipo.cfg
        vx, vy = self.cipo.velocidade()
        limite = cfg["velocidade_soltar_max"]
        self.vel_x = max(-limite, min(vx, limite))
        self.vel_y = max(-limite, min(vy, 0.0) - cfg["impulso_soltar"])
        self._largar_cipo()
        self.sons.append("personagens/cipo_soltar")
        self.embalo = True
        self.tempo_desde_pulo = 999.0  # o aperto que soltou não vira outro pulo
        self.tempo_desde_chao = 999.0

    def _largar_cipo(self) -> None:
        if self.cipo is not None:
            self.cipo.soltar()
            self.cipo = None
            self.tempo_desde_soltar = 0.0

    def _atualizar_estado(self) -> None:
        if self.cipo is not None:
            self.estado = Estado.PENDURADO
        elif not self.no_chao:
            self.estado = Estado.PULANDO if self.vel_y < 0 else Estado.CAINDO
        elif abs(self.vel_x) > 1:
            self.estado = Estado.ANDANDO
        else:
            self.estado = Estado.PARADO

    def _sincronizar_rect(self) -> None:
        self.rect.x = round(self.x)
        self.rect.y = round(self.y)

    # ---------- animação (Parte 14) ----------

    def _contar_animacao(self, dt: float) -> None:
        correndo = abs(self.vel_x) / self.cfg["velocidade"] if self.estado == Estado.ANDANDO else 1
        self.tempo_animacao += dt * max(correndo, 0.5)  # anda devagar: as pernas também
        if self.ataque_animado is not None:
            nome, falta = self.ataque_animado
            self.ataque_animado = (nome, falta - dt) if falta > dt else None

    def animacao(self) -> tuple[str, int]:
        """Qual quadro mostrar agora: (animação, número do quadro)."""
        cfg = self.cfg_animacao
        if self.vida.sem_controle:  # o empurrão de quem levou dano
            return "dano", 0
        if self.estado == Estado.PENDURADO:
            return "cipo", 0
        if self.ataque_animado is not None:
            nome, falta = self.ataque_animado
            feito = 1 - falta / cfg["tempo_ataque"]
            return nome, min(2, int(feito * 3))  # 3 quadros: prepara, solta, segura
        if self.estado == Estado.PULANDO:
            return "pulo", 0
        if self.estado == Estado.CAINDO:
            return "pulo", 1
        if self.estado == Estado.ANDANDO:
            return "correndo", int(self.tempo_animacao * cfg["quadros_por_segundo_correndo"])
        return "parado", int(self.tempo_animacao * cfg["quadros_por_segundo_parado"])

    def quadro_atual(self) -> pygame.Surface | None:
        if self.folha is None:
            return None
        anim, i = self.animacao()
        return self.folha.quadro(anim, i, self.olhando)

    def onde_desenhar(self, quadro: pygame.Surface, rect: pygame.Rect) -> pygame.Rect:
        """Pés do sprite nos pés do corpo; pendurado, as mãos no alto do corpo (no cipó)."""
        lugar = quadro.get_rect()
        if self.estado == Estado.PENDURADO:
            lugar.midtop = (rect.centerx, rect.top)
        else:
            lugar.midbottom = (rect.centerx, rect.bottom)
        return lugar

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface, camera=None) -> None:
        if not self.vida.visivel:  # piscando depois de levar dano
            return
        rect = camera.na_tela(self.rect) if camera else self.rect
        if self.tempo_poder > 0:
            self.desenhar_poder(tela, rect)
        self.desenhar_corpo(tela, rect)

    def desenhar_corpo(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        quadro = self.quadro_atual()
        if quadro is None:
            pygame.draw.rect(tela, self.cor, rect)
            return
        tela.blit(quadro, self.onde_desenhar(quadro, rect))

    def desenhar_poder(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """O aviso visual de que um poder está sendo usado. Cada personagem faz o seu."""
