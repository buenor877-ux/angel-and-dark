"""O save do jogo (Parte 20): os recordes de cada fase e as opções de som.

O que fica guardado:
- **Recordes**, por fase e por personagem (docs/04: "registro de tempo e mortes por
  fase", um motivo para jogar de novo): mais orbes, mais secretos, menor tempo e
  menos mortes. Cada um é o melhor de todas as vezes, separado dos outros.
- **Opções:** os volumes da pausa e se o som está ligado (a tecla M).

Onde fica:
- **No PC:** um arquivo JSON na pasta do usuário (~/.angel_and_dark/save.json).
- **No navegador:** o `localStorage` do site (o "cantinho" que o navegador guarda
  para cada site). O pygbag dá acesso a ele pelo módulo `platform`.

Um save estragado ou de versão antiga não quebra o jogo: começa do zero.
"""

import json
import sys
from pathlib import Path

NO_NAVEGADOR = sys.platform == "emscripten"
CHAVE_NAVEGADOR = "angel_and_dark_save"
ARQUIVO_PADRAO = Path.home() / ".angel_and_dark" / "save.json"


def _vazio() -> dict:
    return {"versao": 1, "opcoes": {}, "recordes": {}}


class Save:
    def __init__(self, arquivo: Path | None = None):
        """`arquivo` só para os testes; o jogo usa o padrão (ou o navegador)."""
        self.arquivo = arquivo or ARQUIVO_PADRAO
        self.dados = self._ler()

    # ---------- disco (ou navegador) ----------

    def _ler(self) -> dict:
        try:
            if NO_NAVEGADOR:
                import platform  # no pygbag, este é o módulo que fala com o navegador

                texto = platform.window.localStorage.getItem(CHAVE_NAVEGADOR)
            else:
                texto = self.arquivo.read_text(encoding="utf-8") if self.arquivo.exists() else None
            dados = json.loads(texto) if texto else _vazio()
        except (OSError, ValueError, AttributeError):
            return _vazio()  # estragado: começa do zero
        if not isinstance(dados, dict) or dados.get("versao") != 1:
            return _vazio()
        dados.setdefault("opcoes", {})
        dados.setdefault("recordes", {})
        return dados

    def gravar(self) -> None:
        texto = json.dumps(self.dados, ensure_ascii=False, indent=1)
        try:
            if NO_NAVEGADOR:
                import platform

                platform.window.localStorage.setItem(CHAVE_NAVEGADOR, texto)
            else:
                self.arquivo.parent.mkdir(parents=True, exist_ok=True)
                self.arquivo.write_text(texto, encoding="utf-8")
        except (OSError, AttributeError):
            pass  # sem onde guardar: o jogo segue, só não lembra da próxima vez

    # ---------- opções ----------

    @property
    def opcoes(self) -> dict:
        return self.dados["opcoes"]

    def guardar_opcoes(self, **opcoes) -> None:
        if all(self.opcoes.get(k) == v for k, v in opcoes.items()):
            return  # nada mudou: não escreve à toa
        self.opcoes.update(opcoes)
        self.gravar()

    # ---------- recordes ----------

    def recorde(self, fase: str, personagem: str) -> dict | None:
        return self.dados["recordes"].get(fase, {}).get(personagem)

    def registrar(self, fase: str, personagem: str, resultado: dict) -> list[str]:
        """Junta o `resultado` de uma fase concluída ao recorde. Devolve o que bateu recorde.

        `resultado` = {"orbes": int, "secretos": int, "tempo": segundos, "mortes": int}.
        Orbes e secretos: vale o maior. Tempo e mortes: vale o menor.
        """
        fases = self.dados["recordes"].setdefault(fase, {})
        antes = fases.get(personagem)
        if antes is None:
            fases[personagem] = {**resultado, "vezes": 1}
            self.gravar()
            return []  # a primeira vez não é "recorde": é o começo
        antes.update({k: v for k, v in resultado.items() if k.startswith("total_")})
        novos = []
        for chave, melhor in (("orbes", max), ("secretos", max), ("tempo", min), ("mortes", min)):
            valor = melhor(antes[chave], resultado[chave])
            if valor != antes[chave]:
                novos.append(chave)
            antes[chave] = valor
        antes["vezes"] = antes.get("vezes", 1) + 1
        self.gravar()
        return novos


def formatar_tempo(segundos: float) -> str:
    """125.4 → "2:05"."""
    s = int(segundos)
    return f"{s // 60}:{s % 60:02d}"
