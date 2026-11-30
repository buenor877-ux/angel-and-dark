"""Som e música do jogo (Parte 16).

Um "tocador" só para o jogo inteiro (`som`, no fim do arquivo). Quem quer um som
não toca direto: cada peça (personagem, inimigo, árvore) anota o nome do som numa
lista `sons`, e a cena recolhe e manda tocar. É o mesmo jeito dos golpes e das
sementes: a peça não precisa saber que existe áudio, e os testes leem a lista.

- Efeitos: assets/sons/<grupo>/<nome>.ogg, carregados na primeira vez e guardados.
- Música: assets/musicas/<fase>/<nome>.ogg, tocada em "streaming" (não carrega
  o arquivo todo na memória) e em loop.
- Sem placa de som (ou no teste), o jogo continua: o tocador só fica mudo.
- M liga e desliga o som (o Jogo cuida da tecla).

Volumes e quais músicas tocam ficam em config/som.toml.
"""

from pathlib import Path

import pygame

from jogo.nucleo import config

RAIZ = Path(__file__).resolve().parents[2]


class Tocador:
    def __init__(self):
        self.cfg = config.carregar("som")
        self.ligado = True  # o M desliga
        # Os volumes de agora (começam os da config; a pausa muda, Parte 19).
        self.volume_musica = self.cfg["volume_musica"]
        self.volume_efeitos = self.cfg["volume_efeitos"]
        self.musica_atual: str | None = None
        self._sons: dict[str, pygame.mixer.Sound | None] = {}
        self.tocados: list[str] = []  # os últimos efeitos pedidos (os testes olham aqui)

    @property
    def disponivel(self) -> bool:
        return pygame.mixer.get_init() is not None

    @staticmethod
    def preparar() -> None:
        """Antes do pygame.init(): som mono em 22050 Hz (o formato dos arquivos)."""
        pygame.mixer.pre_init(22050, -16, 1, 512)

    def iniciar(self) -> None:
        """Depois do pygame.init(): mais canais, para os sons não se cortarem."""
        if not self.disponivel:
            try:
                pygame.mixer.init(22050, -16, 1, 512)
            except pygame.error:
                return  # sem placa de som: o jogo segue mudo
        pygame.mixer.set_num_channels(self.cfg["canais"])

    # ---------- efeitos ----------

    def _carregar(self, nome: str) -> "pygame.mixer.Sound | None":
        if nome not in self._sons:
            caminho = RAIZ / "assets" / "sons" / f"{nome}.ogg"
            som = None
            if self.disponivel and caminho.exists():
                som = pygame.mixer.Sound(str(caminho))
                som.set_volume(self._volume_do_efeito(nome))
            self._sons[nome] = som
        return self._sons[nome]

    def _volume_do_efeito(self, nome: str) -> float:
        return self.volume_efeitos * self.cfg["volumes"].get(nome.split("/")[-1], 1.0)

    def definir_volumes(self, musica: float, efeitos: float) -> None:
        """Muda os volumes (de 0 a 1), já valendo para o que está tocando."""
        self.volume_musica = round(min(1.0, max(0.0, musica)), 2)
        self.volume_efeitos = round(min(1.0, max(0.0, efeitos)), 2)
        if not self.disponivel:
            return
        for nome, efeito in self._sons.items():
            if efeito is not None:
                efeito.set_volume(self._volume_do_efeito(nome))
        pygame.mixer.music.set_volume(self.volume_musica if self.ligado else 0)

    def tocar(self, nome: str) -> None:
        """Toca o efeito `nome` (ex.: "personagens/pulo")."""
        self.tocados = (self.tocados + [nome])[-50:]
        if not self.ligado:
            return
        som = self._carregar(nome)
        if som is not None:
            som.play()

    def tocar_todos(self, nomes: list[str]) -> None:
        """Toca uma lista (sem repetir o mesmo som no mesmo quadro) e esvazia a lista."""
        for nome in dict.fromkeys(nomes):
            self.tocar(nome)
        nomes.clear()

    # ---------- música ----------

    def musica(self, chave: str | None) -> None:
        """Troca a música (a chave vem de [musicas] em config/som.toml). None = silêncio."""
        if chave == self.musica_atual:
            return
        self.musica_atual = chave
        if not self.disponivel:
            return
        if chave is None or chave not in self.cfg["musicas"]:
            pygame.mixer.music.fadeout(self.cfg["fade_ms"])
            return
        caminho = RAIZ / self.cfg["musicas"][chave]
        if not caminho.exists():
            return
        pygame.mixer.music.load(str(caminho))
        pygame.mixer.music.set_volume(self.volume_musica if self.ligado else 0)
        pygame.mixer.music.play(-1, fade_ms=self.cfg["fade_ms"])

    def alternar(self) -> None:
        """Liga ou desliga todo o som (a tecla M)."""
        self.ligado = not self.ligado
        if self.disponivel:
            pygame.mixer.music.set_volume(self.volume_musica if self.ligado else 0)
            if not self.ligado:
                pygame.mixer.stop()  # corta os efeitos que estão tocando


som = Tocador()
