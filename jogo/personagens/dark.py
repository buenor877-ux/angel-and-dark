"""Dark, o personagem da escuridão.

Movimento herdado de Personagem, igual ao da Angel (decisão de 28/11).
Números em config/poderes.toml.
- Ataques (Parte 11): raio negro (descarga que atravessa a linha) e poder da
  escuridão (esfera que vira buraco negro).
- Poderes de cenário (Parte 12), os dois de SEGURAR a tecla:
  - Supervelocidade (L/Shift): corre bem mais rápido (e pula mais longe), gastando
    energia enquanto está ligada.
  - Sombra (S/seta para baixo): vira uma sombra baixinha que passa por frestas.
    Como sombra não pula, não ataca e não agarra cipó. Só levanta quando há espaço.
"""

import pygame

from jogo.personagens.habilidades.efeitos import brilho
from jogo.personagens.personagem import Personagem

COR_SOMBRA = (60, 24, 96)
COR_BRILHO = (170, 90, 255)
RASTRO = 4  # quantas "cópias" ficam atrás dele na supervelocidade


class Dark(Personagem):
    nome = "Dark"
    chave = "dark"
    cor_energia = COR_BRILHO  # violeta

    def reiniciar_poderes(self) -> None:
        self.veloz = False
        self.sombra = False
        self.rastro: list[pygame.Rect] = []
        self.rect.height = self.cfg["altura"]  # de pé (pode ter caído como sombra)
        self.multiplicador_velocidade = 1.0
        self.pode_pular = self.pode_atacar = self.pode_agarrar = True

    def usar_poderes(self, dt, comandos, solidos) -> None:
        cfg_veloz, cfg_sombra = self.poderes
        livre = not self.vida.sem_controle and self.cipo is None

        # Sombra: liga no chão, segurando a tecla, enquanto tiver energia.
        quer_sombra = comandos.poder2_segurado and livre and (self.sombra or self.no_chao)
        ligar = quer_sombra and self.energia.gastar(cfg_sombra["custo_por_segundo"] * dt)
        self._virar_sombra(ligar, solidos)

        # Supervelocidade: segurando a tecla, enquanto tiver energia (não vale como sombra).
        quer_veloz = comandos.poder1_segurado and livre and not self.sombra
        estava_veloz = self.veloz
        self.veloz = quer_veloz and self.energia.gastar(cfg_veloz["custo_por_segundo"] * dt)
        if self.veloz and not estava_veloz:
            self.sons.append(cfg_veloz["som"])

        if self.veloz:
            self.multiplicador_velocidade = cfg_veloz["multiplicador"]
        elif self.sombra:
            self.multiplicador_velocidade = cfg_sombra["velocidade"]
        else:
            self.multiplicador_velocidade = 1.0
        self.pode_pular = self.pode_atacar = self.pode_agarrar = not self.sombra
        if self.veloz or self.sombra:
            self.tempo_poder = max(self.tempo_poder, 0.1)  # a sombra violeta fica acesa

        self.rastro.append(self.rect.copy())
        self.rastro = self.rastro[-RASTRO * 2 :] if self.veloz else []

    @property
    def resistencia_vento(self) -> float:
        """Como sombra, rente ao chão, o vento não o leva; correndo, quase não (Parte 21)."""
        if self.sombra:
            return 0.0
        return self.poderes[0].get("resistencia_vento", 1.0) if self.veloz else 1.0

    def _virar_sombra(self, ligar: bool, solidos: list[pygame.Rect]) -> None:
        altura_sombra = self.poderes[1]["altura"]
        altura_normal = self.cfg["altura"]
        if ligar and not self.sombra:
            self._mudar_altura(altura_sombra)
            self.sombra = True
            self.sons.append(self.poderes[1]["som"])
        elif not ligar and self.sombra:
            em_pe = pygame.Rect(
                self.rect.x, self.rect.bottom - altura_normal, self.rect.width, altura_normal
            )
            if em_pe.collidelist(solidos) != -1:
                return  # ainda embaixo da fresta: continua sombra (sem gastar) até ter espaço
            self._mudar_altura(altura_normal)
            self.sombra = False

    def _mudar_altura(self, altura: int) -> None:
        """Muda a altura do corpo mantendo os pés no mesmo lugar."""
        pes = self.rect.bottom
        self.rect.height = altura
        self.y = float(pes - altura)
        self._sincronizar_rect()

    # ---------- desenho ----------

    def animacao(self) -> tuple[str, int]:
        if self.sombra:  # rastejando: os quadros só mudam enquanto ele anda
            fps = self.cfg_animacao["quadros_por_segundo_sombra"]
            return "sombra", int(self.tempo_animacao * fps) if abs(self.vel_x) > 1 else 0
        return super().animacao()

    def _silhueta(self, cor: tuple) -> pygame.Surface | None:
        if self.folha is None:
            return None
        anim, i = self.animacao()
        return self.folha.silhueta(anim, i, self.olhando, cor)

    def desenhar(self, tela: pygame.Surface, camera=None) -> None:
        if self.rastro and camera is not None and self.vida.visivel:
            for i, r in enumerate(self.rastro[:-1:2]):  # cópias violeta, das velhas às novas
                copia = camera.na_tela(r)
                cor = COR_SOMBRA if i % 2 else COR_BRILHO
                sil = self._silhueta(cor)
                if sil is None:
                    lado = 4 + i * 2
                    pygame.draw.rect(tela, cor, copia.inflate(-lado * 2, -lado), 2)
                else:
                    tela.blit(sil, self.onde_desenhar(sil, copia))
        super().desenhar(tela, camera)

    def desenhar_poder(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        """Sombra violeta em volta dele e "fumaça" subindo, enquanto usa um poder (docs/05)."""
        if self.sombra:
            return  # como sombra, o desenho é a própria sombra
        p = min(1.0, self.tempo_poder / self.cfg_visual["tempo_poder"])
        sil = self._silhueta(COR_BRILHO)
        if sil is None:
            pygame.draw.rect(tela, COR_BRILHO, rect.inflate(8, 8))
            pygame.draw.rect(tela, COR_SOMBRA, rect.inflate(4, 4))
        else:  # brilho escuro-violeta e o contorno com a forma dele
            brilho(tela, rect.center, 40, COR_BRILHO, 0.45 * p + 0.15)
            lugar = self.onde_desenhar(sil, rect)
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                tela.blit(sil, lugar.move(dx, dy))
        for i, dx in enumerate((-10, 2, 12)):  # fiapos de fumaça saindo da barra do sobretudo
            altura = round(10 + 8 * p) + i * 3
            pygame.draw.rect(
                tela, COR_SOMBRA, (rect.centerx + dx - 3, rect.bottom - 4, 6, altura // 2)
            )
            pygame.draw.rect(
                tela, COR_BRILHO, (rect.centerx + dx - 1, rect.top - altura // 2, 3, altura // 3)
            )

    def desenhar_corpo(self, tela: pygame.Surface, rect: pygame.Rect) -> None:
        if not self.sombra or self.folha is not None:
            super().desenhar_corpo(tela, rect)
            return
        # Sombra: uma mancha escura e achatada no chão, com o brilho violeta e os olhos.
        mancha = rect.inflate(16, 0)
        pygame.draw.ellipse(tela, COR_BRILHO, mancha)
        pygame.draw.ellipse(tela, COR_SOMBRA, mancha.inflate(-4, -4))
        olho = rect.right - 6 if self.olhando > 0 else rect.left + 2
        pygame.draw.rect(tela, COR_BRILHO, (olho, rect.top + 5, 4, 3))
