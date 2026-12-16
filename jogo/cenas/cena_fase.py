"""Cena de uma fase: personagem, inimigos, projéteis, cipós, galhos, orbes, secretos e câmera.

Regra das orbes e dos secretos ao morrer (Parte 9):
- perder uma vida e voltar ao checkpoint NÃO devolve nada: o que foi pego continua
  pego, e o contador continua igual. A punição já é a vida perdida;
- Game Over recomeça a fase do zero (cena nova): todas as orbes e secretos voltam,
  e o placar da fase volta a 0, como as vidas voltam a 3.

Cipós e galhos podres (Parte 10) voltam ao lugar quando o personagem perde uma vida,
como os inimigos: são cenário, o trecho recomeça igual.

Som (Parte 16): cada peça anota os sons dela numa lista `sons`; no fim do quadro a
cena junta todas e manda o tocador tocar. A música da fase troca para a da luta
enquanto a arena está fechada.
"""

from enum import Enum

import pygame

from jogo import inimigos
from jogo.cenario.cipo import Cipo
from jogo.cenario.galho_podre import GalhoPodre
from jogo.cenario.lava import Geiser, Lava
from jogo.cenario.vento import Vento
from jogo.cenas.cena import Cena
from jogo.coletaveis.efeitos import Aviso, Estalo
from jogo.coletaveis.itens import Orbe, Secreto, desenhar_orbe
from jogo.coletaveis.placar import Placar
from jogo.fases import carregador_fases
from jogo.fases.camera import Camera
from jogo.fases.fundo import Fundo
from jogo.inimigos import chefes
from jogo.inimigos.chefes import EstadoChefe
from jogo.interface.hud import Hud
from jogo.interface.pausa import MenuPausa, Pedido
from jogo.nucleo import config
from jogo.nucleo.controles import ler_comandos
from jogo.nucleo.save import formatar_tempo
from jogo.nucleo.som import som

TEMPO_MENSAGEM = 2.0  # segundos mostrando "Fase concluída!" ou "Game Over"
TECLAS_PAUSA = (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN, pygame.K_KP_ENTER)


def texto_ajuda(personagem) -> str:
    """A linha de ajuda do HUD, com o nome dos ataques de quem está jogando."""
    teclas = ("J/Z", "K/X", "L/Shift", "S/Baixo")
    nomes = [a["nome"] for a in (*personagem.ataques, *personagem.poderes)]
    poderes = "   ".join(f"{t}: {n}" for t, n in zip(teclas, nomes, strict=False))
    return f"A/D: andar   W/Espaço: pular e soltar o cipó   Esc/P: pausa   M: som\n{poderes}"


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
        lugar = self.fase.chefe
        self.chefe = chefes.criar(lugar.tipo, lugar.area, lugar.arena) if lugar else None
        self.hud = Hud(jogo.cfg["hud"], self.cores, self.imagem_orbe)

        self.estado = EstadoFase.JOGANDO
        self.tempo_mensagem = 0.0
        self.fonte_grande = pygame.font.Font(None, 64)
        self.fonte_resumo = pygame.font.Font(None, 36)
        self.tempo = 0.0  # relógio da cena: balanço das orbes e brilho dos secretos
        self.nome_fase = nome_fase
        self.sons: list[str] = []  # os sons da própria cena (orbe, checkpoint...)
        self.pausa: MenuPausa | None = None  # aberto = o jogo está parado (Parte 19)
        self.mortes = 0  # vidas perdidas nesta fase (para o recorde, Parte 20)
        self.recordes_novos: list[str] = []  # o que bateu recorde ao concluir
        som.musica(nome_fase)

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
        # Plataformas que afundam (Parte 27) são galhos podres com os tempos delas.
        self.galhos_podres += [
            GalhoPodre(g.area.copy(), cfg["plataforma_afunda"], g.imagem) for g in self.fase.afundam
        ]
        self.ventos = [
            Vento(v.area, v.direcao, cfg["vento"], v.troca, v.atraso, v.oculto)
            for v in self.fase.ventos
        ]
        self.lavas = [
            Lava(v.area, cfg["lava"], v.atraso, v.rapida, v.fixa) for v in self.fase.lavas
        ]
        self.geiseres = [
            Geiser(v.area, cfg["geiser"], v.atraso, v.quieto) for v in self.fase.geiseres
        ]
        self.ultimo_seguro = self.fase.inicio  # pés do último chão firme (a lava devolve para lá)

    # ---------- regras ----------

    def _colocar_personagem(self, pes: tuple[int, int]) -> None:
        """Põe o personagem com os pés em `pes`, parado, e leva a câmera junto."""
        p = self.personagem
        # A altura normal (o Dark pode estar como sombra, baixinho, na hora de cair).
        p.inicio = (pes[0] - p.rect.width // 2, pes[1] - p.cfg["altura"])
        p.reiniciar()
        self.camera.centralizar(p.rect, p.olhando)

    def _perder_vida(self) -> None:
        self.mortes += 1
        if self.personagem.vida.perder_vida():
            self.sons.append("personagens/perdeu_vida")
            self._colocar_personagem(self.fase.ponto_de_volta())
            self.ultimo_seguro = self.fase.ponto_de_volta()
            self.inimigos = [i for i in self.inimigos if not i.nascido]  # os pedaços somem
            for inimigo in self.inimigos:  # voltam todos, até os derrotados
                inimigo.reiniciar()
            for peca in (
                *self.cipos,
                *self.galhos_podres,
                *self.ventos,
                *self.lavas,
                *self.geiseres,
            ):
                peca.reiniciar()
            self.projeteis.clear()  # recomeça o trecho sem semente no ar
            self.golpes.clear()
            if self.chefe is not None and not self.chefe.purificada:
                self.chefe.reiniciar()  # a luta recomeça do zero (a arena abre de novo)
            # Orbes e secretos já pegos continuam pegos (veja o topo do arquivo).
        else:
            self.estado = EstadoFase.FIM_DE_JOGO
            som.musica(None)
            self.sons.append("interface/fim_de_jogo")

    def atualizar(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        if self.pausa is not None:
            self._na_pausa(eventos)
            return
        apertou_pausa = any(e.type == pygame.KEYDOWN and e.key in TECLAS_PAUSA for e in eventos)
        if apertou_pausa and self.estado == EstadoFase.JOGANDO:
            self.pausa = MenuPausa(self.cores)
            som.tocar("interface/confirmar")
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
                    self.jogo.iniciar_fase(type(self.personagem), fase=self.nome_fase)
                else:  # concluída: a escolha já abre na próxima fase
                    self.jogo.ir_para_escolha(type(self.personagem), fase=self.proxima_fase)
            som.tocar_todos(self.sons)
            return

        p = self.personagem
        pes_antes = p.rect.bottom  # para saber se ele veio de cima ao encostar num inimigo
        self._cenario(dt)
        galhos = self.fase.galhos + [g.rect for g in self.galhos_podres if g.firme]
        p.atualizar(dt, ler_comandos(eventos), self.solidos, galhos, self.cipos, self._vento_em(p))
        if self.fase.ativar_checkpoints(p.rect):
            self.sons.append("cenario/checkpoint")
        self._inimigos(dt, pes_antes)
        self._chefe(dt)
        self._projeteis(dt)
        self._golpes(dt)
        self._coletar()

        perigo = self.fase.perigo_tocado(p.rect)
        if perigo is not None:
            p.levar_dano(perigo.centerx)
        self._fogo(p)

        if self.fase.caiu_para_fora(p.rect) or p.vida.sem_coracoes:
            self._perder_vida()
        elif self.fase.chegou(p.rect) and (self.chefe is None or self.chefe.purificada):
            self.estado = EstadoFase.CONCLUIDA
            som.musica(None)
            self.sons.append("interface/fase_concluida")
            self._guardar_recorde()
        else:
            x_antes = self.camera.x
            self.camera.atualizar(dt, p.rect, p.olhando, p.no_chao)
            if self.arena_fechada:  # na luta, a câmera não segue o jogador: mostra a arena
                self.camera.x = x_antes
                self._enquadrar_arena(dt)
            som.musica(f"{self.nome_fase}_chefe" if self.arena_fechada else self.nome_fase)
        self._tocar_sons()

    def _tocar_sons(self) -> None:
        """Junta os sons de todas as peças deste quadro e toca (cada um uma vez só)."""
        fontes = [self.personagem, *self.inimigos]
        if self.chefe is not None:
            fontes.append(self.chefe)
        for peca in fontes:
            self.sons.extend(peca.sons)
            peca.sons.clear()
        som.tocar_todos(self.sons)

    @property
    def proxima_fase(self) -> str:
        """A fase depois desta na lista de config/jogo.toml (ou esta mesma, se for a última)."""
        fases = self.jogo.cfg["mapa"].get("fases", [self.nome_fase])
        if self.nome_fase in fases and fases.index(self.nome_fase) + 1 < len(fases):
            return fases[fases.index(self.nome_fase) + 1]
        return self.nome_fase

    @property
    def resultado(self) -> dict:
        """Como foi a fase até agora (o que vai para o recorde)."""
        return {
            "orbes": self.placar.orbes_na_fase,
            "secretos": self.placar.secretos,
            "tempo": round(self.tempo, 1),
            "mortes": self.mortes,
            "total_orbes": self.placar.total_orbes,
            "total_secretos": self.placar.total_secretos,
        }

    def _guardar_recorde(self) -> None:
        save = getattr(self.jogo, "save", None)
        if save is not None:
            self.recordes_novos = save.registrar(
                self.nome_fase, self.personagem.chave, self.resultado
            )

    def _na_pausa(self, eventos: list[pygame.event.Event]) -> None:
        """Com a pausa aberta, nada da fase se mexe: só o menu responde."""
        pedido = self.pausa.atualizar(eventos)
        save = getattr(self.jogo, "save", None)
        if pedido is not None and save is not None:  # fechou: guarda os volumes
            save.guardar_opcoes(volume_musica=som.volume_musica, volume_efeitos=som.volume_efeitos)
        if pedido == Pedido.CONTINUAR:
            self.pausa = None
        elif pedido == Pedido.TROCAR:
            self.jogo.ir_para_escolha(type(self.personagem))
        elif pedido == Pedido.TITULO:
            self.jogo.ir_para_titulo()

    # ---------- sub-chefe (Parte 13) ----------

    @property
    def _chefe_quieto(self) -> bool:
        """Antes da luta (dormindo) ou depois (purificada): sem barra de vida."""
        return self.chefe.estado in (EstadoChefe.DORMINDO, EstadoChefe.PURIFICADA)

    @property
    def arena_fechada(self) -> bool:
        return self.chefe is not None and self.chefe.vivo

    @property
    def parede_da_arena(self) -> pygame.Rect | None:
        """Durante a luta, uma parede de espinhos fecha a entrada da arena."""
        if not self.arena_fechada:
            return None
        arena = self.fase.chefe.arena
        return pygame.Rect(arena.left - 36, -self.fase.altura, 36, self.fase.altura * 3)

    @property
    def solidos(self) -> list[pygame.Rect]:
        parede = self.parede_da_arena
        extra = self.chefe.solidos_extra() if hasattr(self.chefe, "solidos_extra") else []
        return self.fase.solidos + ([parede] if parede else []) + extra

    def _enquadrar_arena(self, dt: float) -> None:
        """Durante a luta, a câmera mostra a arena inteira (o jogador vê a árvore e as raízes)."""
        arena = self.fase.chefe.arena
        alvo = arena.centerx - self.camera.largura / 2
        self.camera.x += (alvo - self.camera.x) * min(1.0, 6 * dt)
        self.camera.limitar()  # sem mostrar o lado de fora do mundo

    def _chefe(self, dt: float) -> None:
        """Acorda o chefe quando o jogador entra na arena; a luta: raízes, frutos e contato."""
        chefe = self.chefe
        if chefe is None:
            return
        p = self.personagem
        arena = self.fase.chefe.arena
        if p.rect.left >= arena.left + 4 and arena.contains(p.rect.clamp(arena)):
            chefe.acordar()
        chefe.atualizar(dt, self.solidos, p.rect)
        self.projeteis.extend(chefe.disparos)  # os frutos são projéteis como as sementes
        chefe.disparos.clear()
        if chefe.machuca(p.rect):
            p.levar_dano(chefe.tronco.centerx)
        for raiz in chefe.perigos():
            if p.rect.colliderect(raiz):
                p.levar_dano(raiz.centerx)
        if hasattr(chefe, "lava_queima") and chefe.lava_queima(p.rect):  # a Fênix (Parte 30)
            p.levar_dano(arena.centerx)
            x, y = chefe.ponto_seguro(p.rect, self.solidos)
            p.rect.midbottom = (x, y)
            p.x, p.y = float(p.rect.x), float(p.rect.y)
            p.vel_x = p.vel_y = 0.0

    def _fogo(self, p) -> None:
        """Lava e gêiser (Parte 27): a lava tira 1 coração e devolve ao último chão seguro;
        a coluna do gêiser machuca como um espinho."""
        for lava in self.lavas:
            if lava.queima(p.rect):
                p.levar_dano(lava.area.centerx)
                self._voltar_ao_seguro(p)
                return
        for geiser in self.geiseres:
            if geiser.queima(p.rect):
                p.levar_dano(geiser.area.centerx)
                return
        if p.no_chao and not self._em_fogo_ou_instavel(p):
            self.ultimo_seguro = p.rect.midbottom  # um chão firme, longe da lava

    def _em_fogo_ou_instavel(self, p) -> bool:
        """Não vale como chão seguro: dentro da área da lava ou do gêiser, ou numa plataforma
        que afunda ou cai (ela pode não estar lá quando ele voltar)."""
        zona = p.rect.inflate(24, 24)
        if any(a.area.colliderect(zona) for a in (*self.lavas, *self.geiseres)):
            return True
        pe = pygame.Rect(p.rect.left, p.rect.bottom, p.rect.width, 3)
        return any(g.rect.colliderect(pe) for g in self.galhos_podres)

    def _voltar_ao_seguro(self, p) -> None:
        p.rect.midbottom = self.ultimo_seguro
        p.x, p.y = float(p.rect.x), float(p.rect.y)
        p.vel_x = p.vel_y = 0.0
        self.camera.centralizar(p.rect, p.olhando)

    def _vento_em(self, p) -> tuple[float, float]:
        """A soma do empurrão de todas as faixas de vento em que o personagem está."""
        vx = vy = 0.0
        for vento in self.ventos:
            ex, ey = vento.empurrao(p.rect, p.no_chao)
            vx, vy = vx + ex, min(vy, ey)
        if self.chefe is not None and hasattr(self.chefe, "empurrao"):  # o General (Parte 24)
            ex, _ = self.chefe.empurrao(p.rect, p.no_chao)
            if ex and not self._abrigado(p.rect, ex):
                vx += ex
        return vx, vy

    def _abrigado(self, corpo: pygame.Rect, vento_x: float) -> bool:
        """Atrás de um bloco (um degrau da arena), a rajada do chefe não pega."""
        largura = 72
        x = corpo.left - largura if vento_x > 0 else corpo.right
        return (
            pygame.Rect(x, corpo.top + 4, largura, corpo.height - 8).collidelist(self.solidos) != -1
        )

    def _soprar(self, coisa, dt: float) -> None:
        """Flechas, sementes e a luz da Angel são levadas pelo vento (Parte 21)."""
        vx = sum(v.empurrao_projetil(coisa.rect) for v in self.ventos)
        if vx:
            coisa.soprar(vx, dt)

    def _cenario(self, dt: float) -> None:
        """Cipós soltos balançam com a brisa; galho podre pisado começa a tremer."""
        p = self.personagem
        for vento in self.ventos:
            vento.atualizar(dt)
        for fogo in (*self.lavas, *self.geiseres):
            fogo.atualizar(dt)
        for cipo in self.cipos:
            if not cipo.segurado:  # o cipó segurado é movido pelo personagem
                cipo.atualizar(dt)
        for galho in self.galhos_podres:
            antes = galho.estado
            pisado = (
                p.no_chao
                and p.rect.bottom == galho.rect.top
                and p.rect.right > galho.rect.left
                and p.rect.left < galho.rect.right
            )
            galho.atualizar(dt, pisado)
            if galho.estado != antes and galho.estado.value == "tremendo":
                self.sons.append("cenario/galho_rachando")

    def _inimigos(self, dt: float, pes_antes: float) -> None:
        """Move os inimigos e resolve o contato: pisão derrota, encostar de lado machuca."""
        p = self.personagem
        cfg_geral = None
        for inimigo in list(self.inimigos):
            inimigo.atualizar(dt, self.solidos, p.rect)
            self.projeteis.extend(inimigo.disparos)  # a cena passa a cuidar do que foi atirado
            inimigo.disparos.clear()
            self._receber_nascidos(inimigo)
            if inimigo.foi_pisado(pes_antes, p.vel_y, p.rect):
                inimigo.derrotar()
                self.sons.append("inimigos/pisao")
                cfg_geral = inimigo.cfg
                self._receber_nascidos(inimigo)  # o golem pisado se divide
            elif inimigo.machuca(p.rect):
                p.levar_dano(inimigo.rect.centerx)
        if cfg_geral is not None:  # pulinho uma vez só, mesmo pisando em dois
            p.quicar(cfg_geral["quique"])

    def _receber_nascidos(self, inimigo) -> None:
        """Os pedaços do golem (Parte 29) entram na fase como inimigos novos."""
        for novo in inimigo.nascidos:
            novo.nascido = True
            self.inimigos.append(novo)
        inimigo.nascidos.clear()

    def _golpes(self, dt: float) -> None:
        """Recolhe os ataques novos do personagem e move todos os que estão acontecendo."""
        p = self.personagem
        self.golpes.extend(p.golpes_novos)
        p.golpes_novos.clear()
        alvos = self.inimigos + ([self.chefe] if self.chefe is not None else [])
        for golpe in self.golpes:
            golpe.atualizar(dt, self.solidos, alvos, self.projeteis)
            if hasattr(golpe, "soprar"):
                self._soprar(golpe, dt)
            self.sons.extend(golpe.sons)  # o estrondo do soco, o buraco negro abrindo
            golpe.sons.clear()
        self.golpes = [g for g in self.golpes if g.ativo]
        self.projeteis = [pr for pr in self.projeteis if pr.ativo]  # rebatidas ou sugadas

    @property
    def tremor(self) -> float:
        """Quanto a tela treme agora (os golpes pesados do Dark e o soco da Angel)."""
        chefe = [self.chefe.tremor] if self.chefe is not None else []
        return max([g.tremor for g in self.golpes] + chefe, default=0.0)

    def _projeteis(self, dt: float) -> None:
        """Move os projéteis; quem acerta o personagem tira 1 coração e some."""
        p = self.personagem
        for projetil in self.projeteis:
            projetil.atualizar(dt, self.solidos)
            self._soprar(projetil, dt)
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
            self.sons.append("cenario/orbe")
            p.energia.ganhar(p.energia.cfg["por_orbe"])
            self.efeitos.append(Estalo(orbe.rect.center, cfg["orbe"]["efeito"]))
            if self.placar.pegar_orbe():
                p.vida.ganhar_vida()
                self.sons.append("cenario/vida_extra")
                self._avisar("+1 VIDA!", cfg["aviso"]["cor_vida"])
        for secreto in self.secretos:
            if secreto.coletado or not secreto.rect.colliderect(p.rect):
                continue
            secreto.coletado = True
            self.sons.append("cenario/secreto")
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
        for vento in self.ventos:
            vento.desenhar(tela, self.camera, self.tempo, visao)
        for fogo in (*self.geiseres, *self.lavas):
            fogo.desenhar(tela, self.camera, self.tempo)
        self._desenhar_coletaveis(tela)
        for inimigo in self.inimigos:
            inimigo.desenhar(tela, self.camera)
        if self.chefe is not None:
            self.chefe.desenhar(tela, self.camera, self.tempo)
        self._desenhar_parede_da_arena(tela)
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
        self._desenhar_hud(tela)
        if self.pausa is not None:
            self.pausa.desenhar(tela)

    def _desenhar_hud(self, tela: pygame.Surface) -> None:
        p = self.personagem
        self.hud.desenhar(
            tela,
            p.vida,
            f"{self.titulo} - {p.nome}",
            texto_ajuda(p),
            self.placar,
            energia=p.energia,
            cor_energia=p.cor_energia,
            chefe=self.chefe if self.chefe is not None and not self._chefe_quieto else None,
        )
        if self.chefe is not None and self.chefe.estado == EstadoChefe.PURIFICANDO:
            mensagem = getattr(
                self.chefe, "mensagem_purificacao", f"A {self.chefe.nome} foi purificada!"
            )
            texto = self.fonte_resumo.render(mensagem, True, (255, 246, 196), self.cores["caixa"])
            tela.blit(texto, texto.get_rect(center=(tela.get_width() // 2, 175)))

        mensagens = {EstadoFase.CONCLUIDA: "Fase concluída!", EstadoFase.FIM_DE_JOGO: "Game Over"}
        if self.estado in mensagens:
            imagem = self.fonte_grande.render(
                mensagens[self.estado], True, self.cores["destaque"], self.cores["caixa"]
            )
            centro = tela.get_rect().center
            tela.blit(imagem, imagem.get_rect(center=centro))
            if self.estado == EstadoFase.CONCLUIDA:  # o que foi achado nesta fase
                y = imagem.get_rect(center=centro).bottom + 12
                for linha in (self.placar.resumo, self._linha_tempo()):
                    resumo = self.fonte_resumo.render(
                        linha, True, self.cores["texto_fase"], self.cores["caixa"]
                    )
                    tela.blit(resumo, resumo.get_rect(midtop=(centro[0], y)))
                    y += resumo.get_height() + 6

    def _linha_tempo(self) -> str:
        """ "Tempo 1:23 (recorde!)    Mortes 0" """
        r = self.resultado
        marca = {k: " (recorde!)" if k in self.recordes_novos else "" for k in ("tempo", "mortes")}
        return (
            f"Tempo {formatar_tempo(r['tempo'])}{marca['tempo']}"
            f"    Mortes {r['mortes']}{marca['mortes']}"
        )

    def _desenhar_parede_da_arena(self, tela: pygame.Surface) -> None:
        """A parede de espinhos roxos que fecha a arena (a corrupção da árvore)."""
        parede = self.parede_da_arena
        if parede is None:
            return
        r = self.camera.na_tela(parede)
        topo, base = max(r.top, 0), min(r.bottom, tela.get_height())
        pygame.draw.rect(tela, (58, 30, 72), (r.centerx - 5, topo, 10, base - topo))
        for y in range(topo - topo % 24, base, 24):  # espinhos para os dois lados
            for lado in (-1, 1):
                ponta = (r.centerx + lado * 16, y + 6)
                pygame.draw.polygon(
                    tela, (150, 70, 170), [(r.centerx, y), ponta, (r.centerx, y + 12)]
                )

    def _desenhar_coletaveis(self, tela: pygame.Surface) -> None:
        """Só desenha o que está perto da tela (a fase tem 100 orbes)."""
        visivel = pygame.Rect(round(self.camera.x), round(self.camera.y), *tela.get_size())
        visivel.inflate_ip(80, 80)
        for item in (*self.orbes, *self.secretos):
            if visivel.colliderect(item.rect):
                item.desenhar(tela, self.camera, self.tempo)
