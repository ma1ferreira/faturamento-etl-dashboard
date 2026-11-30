def formatar_br(valor: float, casas: int = 2) -> str:
    """1234.5 -> '1.234,50'. Troca os separadores usando um marcador temporário."""
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_moeda_br(valor: float) -> str:
    """1234.5 -> 'R$ 1.234,50'."""
    return f"R$ {formatar_br(valor)}"


def formatar_pct_br(valor: float, casas: int = 1) -> str:
    """12.34 -> '12,3%'. Recebe o valor JÁ em pontos percentuais (12.34, não 0.1234)."""
    return f"{formatar_br(valor, casas)}%"