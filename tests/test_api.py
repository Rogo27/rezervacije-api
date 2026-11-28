from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app

KLJUC = "test-kljuc-123"


@pytest.fixture
def klijent(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("API_KLJUC", KLJUC)
    with TestClient(app) as c:
        yield c


def posalji(klijent: TestClient, tijelo: Any, kljuc: str | None = KLJUC) -> Any:
    zaglavlja = {"X-API-Key": kljuc} if kljuc is not None else {}
    return klijent.post("/cijena", json=tijelo, headers=zaglavlja)


def test_health(klijent: TestClient) -> None:
    r = klijent.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_health_ne_trazi_kljuc(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_KLJUC", raising=False)
    assert TestClient(app).get("/health").status_code == 200


def test_cijena_ispravan_zahtjev(klijent: TestClient) -> None:
    r = posalji(klijent, {"noci": 3, "cijena_noci": 80})
    assert r.status_code == 200
    assert r.json() == {"iznos": 240.0}


def test_cijena_sa_popustom(klijent: TestClient) -> None:
    r = posalji(klijent, {"noci": 2, "cijena_noci": 100, "popust": 0.5})
    assert r.status_code == 200
    assert r.json()["iznos"] == pytest.approx(100.0)


@pytest.mark.parametrize(
    ("tijelo", "ocekivano"),
    [
        ({"noci": 1, "cijena_noci": 50}, 50.0),
        ({"noci": 30, "cijena_noci": 10}, 300.0),
        ({"noci": 2, "cijena_noci": 80, "popust": 1.0}, 0.0),
        ({"noci": 2, "cijena_noci": 80, "popust": 0.0}, 160.0),
        ({"noci": 1, "cijena_noci": 10_000}, 10_000.0),
    ],
)
def test_granicni_slucajevi(klijent: TestClient, tijelo: dict[str, Any], ocekivano: float) -> None:
    r = posalji(klijent, tijelo)
    assert r.status_code == 200
    assert r.json()["iznos"] == pytest.approx(ocekivano)


@pytest.mark.parametrize(
    "tijelo",
    [
        {"noci": 0, "cijena_noci": 80},
        {"noci": 31, "cijena_noci": 80},
        {"noci": -3, "cijena_noci": 80},
        {"noci": 3, "cijena_noci": 0},
        {"noci": 3, "cijena_noci": -50},
        {"noci": 3, "cijena_noci": 10_000.01},
        {"noci": 3, "cijena_noci": 80, "popust": 1.5},
        {"noci": 3, "cijena_noci": 80, "popust": -0.1},
        {"noci": "tri", "cijena_noci": 80},
        {"noci": 3},
        {},
    ],
)
def test_neispravan_unos_vraca_422(klijent: TestClient, tijelo: dict[str, Any]) -> None:
    assert posalji(klijent, tijelo).status_code == 422


def test_beskonacna_cijena_se_odbija(klijent: TestClient) -> None:
    r = klijent.post(
        "/cijena",
        content='{"noci": 1, "cijena_noci": Infinity}',
        headers={"X-API-Key": KLJUC, "Content-Type": "application/json"},
    )
    assert r.status_code == 422
    assert "input" not in r.json()["detail"][0]


def test_neispravan_json_vraca_422(klijent: TestClient) -> None:
    r = klijent.post(
        "/cijena",
        content="ovo nije json",
        headers={"X-API-Key": KLJUC, "Content-Type": "application/json"},
    )
    assert r.status_code == 422


def test_bez_kljuca_vraca_401(klijent: TestClient) -> None:
    assert posalji(klijent, {"noci": 3, "cijena_noci": 80}, kljuc=None).status_code == 401


def test_pogresan_kljuc_vraca_401(klijent: TestClient) -> None:
    assert posalji(klijent, {"noci": 3, "cijena_noci": 80}, kljuc="pogresan").status_code == 401


def test_kljuc_sa_ne_ascii_znakovima_ne_rusi_server(klijent: TestClient) -> None:
    r = klijent.post(
        "/cijena",
        json={"noci": 3, "cijena_noci": 80},
        headers={"X-API-Key": "ključ".encode()},
    )
    assert r.status_code == 401


def test_nekonfigurisan_kljuc_vraca_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_KLJUC", raising=False)
    r = TestClient(app).post(
        "/cijena", json={"noci": 3, "cijena_noci": 80}, headers={"X-API-Key": "bilo-sta"}
    )
    assert r.status_code == 503


def test_greska_ne_otkriva_ocekivani_kljuc(klijent: TestClient) -> None:
    r = posalji(klijent, {"noci": 3, "cijena_noci": 80}, kljuc="pogresan")
    assert KLJUC not in r.text
