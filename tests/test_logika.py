import pytest

from app.logika import MAX_NOCI, izracunaj_iznos


def test_osnovni_obracun() -> None:
    assert izracunaj_iznos(3, 80.0) == 240.0


def test_popust_se_primjenjuje() -> None:
    assert izracunaj_iznos(2, 100.0, 0.25) == 150.0


def test_iznos_se_zaokruzuje_na_dvije_decimale() -> None:
    assert izracunaj_iznos(3, 33.333) == 100.0


@pytest.mark.parametrize(
    ("noci", "cijena", "popust", "ocekivano"),
    [
        (1, 50.0, 0.0, 50.0),
        (MAX_NOCI, 10.0, 0.0, 300.0),
        (2, 80.0, 1.0, 0.0),
        (1, 10_000.0, 0.0, 10_000.0),
    ],
)
def test_granicni_slucajevi(noci: int, cijena: float, popust: float, ocekivano: float) -> None:
    assert izracunaj_iznos(noci, cijena, popust) == pytest.approx(ocekivano)


@pytest.mark.parametrize(
    ("noci", "cijena", "popust", "poruka"),
    [
        (0, 80.0, 0.0, "noćenja"),
        (MAX_NOCI + 1, 80.0, 0.0, "noćenja"),
        (3, 0.0, 0.0, "Cijena"),
        (3, -10.0, 0.0, "Cijena"),
        (3, 80.0, -0.1, "Popust"),
        (3, 80.0, 1.5, "Popust"),
    ],
)
def test_neispravni_ulazi_bacaju_gresku(
    noci: int, cijena: float, popust: float, poruka: str
) -> None:
    with pytest.raises(ValueError, match=poruka):
        izracunaj_iznos(noci, cijena, popust)
