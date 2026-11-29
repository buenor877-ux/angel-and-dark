"""O placar do que foi pego: orbes e secretos.

Só números, sem desenho: assim as regras (100 orbes = 1 vida, quantos secretos
foram achados) ficam fáceis de testar sozinhas.
"""


class Placar:
    def __init__(self, por_vida: int, total_orbes: int = 0, total_secretos: int = 0):
        self.por_vida = por_vida
        self.total_orbes = total_orbes  # quantas orbes a fase tem
        self.total_secretos = total_secretos
        self.orbes = 0  # o contador do HUD: chega em `por_vida`, vira vida e volta a 0
        self.orbes_na_fase = 0  # quantas desta fase já foram pegas (para a tela final)
        self.secretos = 0

    def pegar_orbe(self) -> bool:
        """Soma 1 orbe. Devolve True quando completou `por_vida` (ganhou 1 vida)."""
        self.orbes += 1
        self.orbes_na_fase += 1
        if self.orbes >= self.por_vida:
            self.orbes -= self.por_vida
            return True
        return False

    def pegar_secreto(self) -> None:
        self.secretos += 1

    @property
    def resumo(self) -> str:
        """Texto da tela de fase concluída."""
        return (
            f"Orbes {self.orbes_na_fase}/{self.total_orbes}"
            f"    Secretos {self.secretos}/{self.total_secretos}"
        )
