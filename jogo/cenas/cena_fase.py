"""Cena de uma fase: personagem, inimigos, projéteis, cipós, galhos, orbes, secretos e câmera.

Regra das orbes e dos secretos ao morrer (Parte 9):
- perder uma vida e voltar ao checkpoint NÃO devolve nada: o que foi pego continua
  pego, e o contador continua igual. A punição já é a vida perdida;
- Game Over recomeça a fase do zero (cena nova): todas as orbes e secretos voltam,
  e o placar da fase volta a 0, como as vidas voltam a 3.

Cipós e galhos podres (Parte 10) voltam ao lugar quando o personagem perde uma vida,
como os inimigos: são cenário, o trecho recomeça igual.
"""

from enum import Enum

import pygame

from jogo import inimigos
from jogo.cenario.cipo import Cipo
from jogo.cenario.galho_podre import GalhoPodre
from jogo.cenas.cena import Cena
from jogo.coletaveis.efeitos import Aviso, Estalo
from jogo.coletaveis.itens import Orbe, Secreto, desenhar_orbe
from jogo.coletaveis.placar import Placar
from jogo.fases import carregador_fases
from jogo.fases.camera import Camera
from jogo.fases.fundo import Fundo
from jogo.interface.hud import Hud
from jogo.nucleo import config
from jogo.nucleo.controles import ler_comandos

TEMPO_MENSAGEM = 2.0  # segundos mostrando "Fase concluída!" ou "Game Over"


def texto_ajuda(personagem) -> str:
    """A linha de ajuda do HUD, com o nome dos ataques de quem está jogando."""
    teclas = ("J/Z", "K/X", "L/Shift", "S/Baixo")
    nomes = [a["nome"] for a in (*personagem.ataques, *personagem.poderes)]
    poderes = "   ".join(f"{t}: {n}" for t, n in zip(teclas, nomes, strict=False))
    return f"A/D: andar   W/Espaço: pular e soltar o cipó   Esc: trocar\n{poderes}"


class EstadoFase(Enum):
    """Máquina de estados da cena: o que a fase está fazendo agora."""

    JOGANDO = "jogando"
    CONCLUIDA = "concluida"
    FIM_DE_JOGO = "fim_de_jogo"


class CenaFase(Cena):
    def __init__(self, jogo, classe_personagem, nome_fase: str, fase=None):
        """`fase` pronta é opcional (os testes usam fases simples, sem Tiled)."""
        super().__init__(jogo)
        self.cores = {k: tuple(v) for k, v in jogo.cfg["cores"].items()}
        janela = jogo.cfg["janela"]
        tela = (janela["largura"], janela["altura"])

        self.fase = fase or carregador_fases.carregar(nome_fase, jogo.cfg["mapa"]["escala"])
        self.personagem = classe_personagem.criar((0, 0))
        self.camera = Camera(jogo.cfg["camera"], tela, self.fase.tamanho)
        self.inimigos = [inimigos.criar(i.tipo, i.area, i.propriedades) for i in self.fase.inimigos]
        self.projeteis = []  # sementes (e depois flechas, bolas de fogo...) voando agora
        self.golpes = []  # ataques de Angel e Dark acontecendo agora
        self._colocar_personagem(self.fase.inicio)

        cfg_fase = config.carregar("fases").get(nome_fase, {})
        cam_y_max = self.fase.altura - tela[1]
        self.fundo = Fundo(cfg_fase["fundo"], tela, cam_y_max) if "fundo" in cfg_fase else None
        self.titulo = cfg_fase.get("nome", self.fase.nome or nome_fase)
        self._criar_coletaveis()
        self._criar_cenario()
        self.hud = Hud(jogo.cfg["hud"], self.cores, self.imagem_orbe)

        self.estado = EstadoFase.JOGANDO
        self.tempo_mensagem = 0.0
        self.fonte_grande = pygame.font.Font(None, 64)
        self.fonte_resumo = pygame.font.Font(None, 36)
        self.tempo = 0.0  # relógio da cena: balanço das orbes e brilho dos secretos

    def _criar_coletaveis(self) -> None:
        self.cfg_coletaveis = config.carregar("coletaveis")
        cfg_orbe = self.cfg_coletaveis["orbe"]
        self.imagem_orbe = desenhar_orbe(cfg_orbe)
        self.orbes = [Orbe(c, cfg_orbe, self.imagem_orbe) for c in self.fase.orbes]
        self.secretos = [
            Secreto(n, lugar.area, self.cfg_coletaveis["secreto"], lugar.imagem)
            for n, lugar in enumerate(self.fase.secretos, start=1)
        ]
        self.placar = Placar(cfg_orbe["por_vida"], len(self.orbes), len(self.secretos))
        self.efeitos = []  # estalos e avisos que estão na tela agora
        self.fonte_aviso = pygame.font.Font(None, 30)

    def _criar_cenario(self) -> None:
        cfg = config.carregar("cenario")
        self.cipos = [Cipo(c.ancora, c.comprimento, cfg["cipo"]) for c in self.fase.cipos]
        self.galhos_podres = [
            GalhoPodre(g.area.copy(), cfg["galho_podre"], g.imagem) for g in self.fase.galhos_podres
        ]

    # ---------- regras ----------

    def _colocar_personagem(self, pes: tuple[int, int]) -> None:
        """Põe o personagem com os pés em `pes`, parado, e leva a câmera junto."""
        p = self.personagem
        # A altura normal (o Dark pode estar como sombra, baixinho, na hora de cair).
        p.inicio = (pes[0] - p.rect.width // 2, pes[1] - p.cfg["altura"])
        p.reiniciar()
        self.camera.centralizar(p.rect, p.olhando)

    def _perder_vida(self) -> None:
        if self.personagem.vida.perder_vida():
            self._colocar_personagem(self.fase.ponto_de_volta())
            for inimigo in self.inimigos:  # voltam todos, até os derrotados
                inimigo.reiniciar()
            for peca in (*self.cipos, *self.galhos_podres):
                peca.reiniciar()
            self.projeteis.clear()  # recomeça o trecho sem semente no ar
            self.golpes.clear()
            # Orbes e secretos já pegos continuam pegos (veja o topo do arquivo).
        else:
            self.estado = EstadoFase.FIM_DE_JOGO

    def atualizar(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        if any(e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE for e in eventos):
            self.jogo.ir_para_escolha(type(self.personagem))
            return

        self.tempo += dt
        if self.fundo:
            self.fundo.atualizar(dt)  # nuvens e pólen andam sozinhos, até na mensagem final
        for efeito in self.efeitos:
            efeito.atualizar(dt)
        self.efeitos = [e for e in self.efeitos if e.ativo]

        if self.estado != EstadoFase.JOGANDO:
            antes = self.tempo_mensagem
            self.tempo_mensagem += dt
            if antes < TEMPO_MENSAGEM <= self.tempo_mensagem:  # só no quadro em que o tempo acaba
                if self.estado == EstadoFase.FIM_DE_JOGO:
                    # Game Over: recomeça a mesma fase do início (decisão de 28/11).
                    self.jogo.iniciar_fase(type(self.personagem))
                else:
                    self.jogo.ir_para_escolha(type(self.personagem))
            return

        p = self.personagem
        pes_antes = p.rect.bottom  # para saber se ele veio de cima ao encostar num inimigo
        self._cenario(dt)
        galhos = self.fase.galhos + [g.rect for g in self.galhos_podres if g.firme]
        p.atualizar(dt, ler_comandos(eventos), self.fase.solidos, galhos, self.cipos)
        self.fase.ativar_checkpoints(p.rect)
        self._inimigos(dt, pes_antes)
        self._projeteis(dt)
        self._golpes(dt)
        self._coletar()

        perigo = self.fase.perigo_tocado(p.rect)
        if perigo is not None:
            p.levar_dano(perigo.centerx)

        if self.fase.caiu_para_fora(p.rect) or p.vida.sem_coracoes:
            self._perder_vida()
        elif self.fase.chegou(p.rect):
            self.estado = EstadoFase.CONCLUIDA
        else:
            self.camera.atualizar(dt, p.rect, p.olhando, p.no_chao)

    def _cenario(self, dt: float) -> None:
        """Cipós soltos balançam com a brisa; galho podre pisado começa a tremer."""
        p = self.personagem
        for cipo in self.cipos:
            if not cipo.segurado:  # o cipó segurado é movido pelo personagem
                cipo.atualizar(dt)
        for galho in self.galhos_podres:
            pisado = (
                p.no_chao
                and p.rect.bottom == galho.rect.top
                and p.rect.right > galho.rect.left
                and p.rect.left < galho.rect.right
            )
            galho.atualizar(dt, pisado)

    def _inimigos(self, dt: float, pes_antes: float) -> None:
        """Move os inimigos e resolve o contato: pisão derrota, encostar de lado machuca."""
        p = self.personagem
        cfg_geral = None
        for inimigo in self.inimigos:
            inimigo.atualizar(dt, self.fase.solidos, p.rect)
            self.projeteis.extend(inimigo.disparos)  # a cena passa a cuidar do que foi atirado
            inimigo.disparos.clear()
            if inimigo.foi_pisado(pes_antes, p.vel_y, p.rect):
                inimigo.derrotar()
                cfg_geral = inimigo.cfg
            elif inimigo.machuca(p.rect):
                p.levar_dano(inimigo.rect.centerx)
        if cfg_geral is not None:  # pulinho uma vez só, mesmo pisando em dois
            p.quicar(cfg_geral["quique"])

    def _golpes(self, dt: float) -> None:
        """Recolhe os ataques novos do personagem e move todos os que estão acontecendo."""
        p = self.personagem
        self.golpes.extend(p.golpes_novos)
        p.golpes_novos.clear()
        for golpe in self.golpes:
            golpe.atualizar(dt, self.fase.solidos, self.inimigos, self.projeteis)
        self.golpes = [g for g in self.golpes if g.ativo]
        self.projeteis = [pr for pr in self.projeteis if pr.ativo]  # rebatidas ou sugadas

    @property
    def tremor(self) -> float:
        """Quanto a tela treme agora (os golpes pesados do Dark e o soco da Angel)."""
        return max((g.tremor for g in self.golpes), default=0.0)

    def _projeteis(self, dt: float) -> None:
        """Move os projéteis; quem acerta o personagem tira 1 coração e some."""
        p = self.personagem
        for projetil in self.projeteis:
            projetil.atualizar(dt, self.fase.solidos)
            if projetil.acertou(p.rect):
                p.levar_dano(projetil.rect.centerx)
        self.projeteis = [pr for pr in self.projeteis if pr.ativo]

    def _coletar(self) -> None:
        """Pega as orbes e os secretos que o personagem está tocando."""
        p = self.personagem
        cfg = self.cfg_coletaveis
        for orbe in self.orbes:
            if orbe.coletado or not orbe.rect.colliderect(p.rect):
                continue
            orbe.coletado = True
            p.energia.ganhar(p.energia.cfg["por_orbe"])
            self.efeitos.append(Estalo(orbe.rect.center, cfg["orbe"]["efeito"]))
            if self.placar.pegar_orbe():
                p.vida.ganhar_vida()
                self._avisar("+1 VIDA!", cfg["aviso"]["cor_vida"])
        for secreto in self.secretos:
            if secreto.coletado or not secreto.rect.colliderect(p.rect):
                continue
            secreto.coletado = True
            self.placar.pegar_secreto()
            self.efeitos.append(Estalo(secreto.rect.center, cfg["secreto"]["efeito"]))
            total = self.placar.total_secretos
            self._avisar(f"Secreto {self.placar.secretos}/{total}!", cfg["aviso"]["cor_secreto"])

    def _avisar(self, texto: str, cor) -> None:
        pos = (self.personagem.rect.centerx, self.personagem.rect.top - 6)
        aviso = Aviso(texto, pos, tuple(cor), self.cfg_coletaveis["aviso"], self.fonte_aviso)
        self.efeitos.append(aviso)

    # ---------- desenho ----------

    def desenhar(self, tela: pygame.Surface) -> None:
        # Tremor: a câmera sai um pouco do lugar só durante o desenho do mundo.
        forca = self.tremor
        dx = dy = 0
        if forca:
            dx = round(forca * (1 if int(self.tempo * 60) % 2 else -1))
            dy = round(forca * 0.5 * (1 if int(self.tempo * 45) % 2 else -1))
        self.camera.x += dx
        self.camera.y += dy
        self._desenhar_mundo(tela)
        self.camera.x -= dx
        self.camera.y -= dy
        self._desenhar_interface(tela)

    def _desenhar_mundo(self, tela: pygame.Surface) -> None:
        if self.fundo:
            self.fundo.desenhar(tela, self.camera)
        else:
            tela.fill(self.cores["fundo"])
        self.fase.desenhar(tela, self.cores, self.camera)
        visao = getattr(self.personagem, "visao_ativa", False)  # inteligência da Angel
        if visao:
            self.fase.desenhar_ocultos(tela, self.camera, self.tempo)
        for galho in self.galhos_podres:
            galho.desenhar(tela, self.camera)
        for cipo in self.cipos:
            cipo.desenhar(tela, self.camera)
        self._desenhar_coletaveis(tela)
        for inimigo in self.inimigos:
            inimigo.desenhar(tela, self.camera)
        for projetil in self.projeteis:
            projetil.desenhar(tela, self.camera)
        self.personagem.desenhar(tela, self.camera)
        for golpe in self.golpes:
            golpe.desenhar(tela, self.camera)
        self.fase.desenhar_frente(tela, self.camera)  # água e folhagem (escondem secretos)
        if visao:  # a inteligência enxerga através da folhagem
            for secreto in self.secretos:
                secreto.desenhar(tela, self.camera, self.tempo)
                if not secreto.coletado:
                    pygame.draw.rect(tela, (140, 210, 255), self.camera.na_tela(secreto.rect), 2)
        for secreto in self.secretos:
            secreto.desenhar_brilho(tela, self.camera, self.tempo)
        for efeito in self.efeitos:
            efeito.desenhar(tela, self.camera)

    def _desenhar_interface(self, tela: pygame.Surface) -> None:
        # O HUD fica fixo na tela: não usa a câmera (e não treme).
        p = self.personagem
        self.hud.desenhar(
            tela,
            p.vida,
            f"{self.titulo} - {p.nome}",
            texto_ajuda(p),
            self.placar,
            energia=p.energia,
            cor_energia=p.cor_energia,
        )

        mensagens = {EstadoFase.CONCLUIDA: "Fase concluída!", EstadoFase.FIM_DE_JOGO: "Game Over"}
        if self.estado in mensagens:
            imagem = self.fonte_grande.render(
                mensagens[self.estado], True, self.cores["destaque"], self.cores["caixa"]
            )
            centro = tela.get_rect().center
            tela.blit(imagem, imagem.get_rect(center=centro))
            if self.estado == EstadoFase.CONCLUIDA:  # o que foi achado nesta fase
                resumo = self.fonte_resumo.render(
                    self.placar.resumo, True, self.cores["texto_fase"], self.cores["caixa"]
                )
                tela.blit(
                    resumo,
                    resumo.get_rect(midtop=(centro[0], imagem.get_rect(center=centro).bottom + 12)),
                )

    def _desenhar_coletaveis(self, tela: pygame.Surface) -> None:
        """Só desenha o que está perto da tela (a fase tem 100 orbes)."""
        visivel = pygame.Rect(round(self.camera.x), round(self.camera.y), *tela.get_size())
        visivel.inflate_ip(80, 80)
        for item in (*self.orbes, *self.secretos):
            if visivel.colliderect(item.rect):
                item.desenhar(tela, self.camera, self.tempo)
