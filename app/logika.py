MAX_NOCI = 30
MAX_CIJENA_NOCI = 10_000.0


def izracunaj_iznos(noci: int, cijena_noci: float, popust: float = 0.0) -> float:
    if not 1 <= noci <= MAX_NOCI:
        raise ValueError(f"Broj noćenja mora biti između 1 i {MAX_NOCI}")
    if not 0 < cijena_noci <= MAX_CIJENA_NOCI:
        raise ValueError(f"Cijena po noći mora biti između 0 i {MAX_CIJENA_NOCI}")
    if not 0.0 <= popust <= 1.0:
        raise ValueError("Popust mora biti između 0 i 1")
    return round(noci * cijena_noci * (1 - popust), 2)
