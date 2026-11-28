# Rezervacije API

![CI](https://github.com/Rogo27/rezervacije-api/actions/workflows/ci.yml/badge.svg)

**Napredno programiranje (FIST4NP) – Mini projekat 3: testiran i obezbijeđen API**
Viktor Roganović, 25/024

FastAPI servis za obračun cijene rezervacije, nastao od API-ja iz nedjelje 5. Ima dva endpointa, 40 pytest testova, GitHub Actions CI (ruff, mypy, pytest, bandit, pip-audit) i zaštitu API ključem.

## Endpointi

| Metoda | Putanja | Opis | Ključ |
|---|---|---|---|
| `GET` | `/health` | provjera da servis radi | ne |
| `POST` | `/cijena` | obračun iznosa rezervacije | da, zaglavlje `X-API-Key` |

Primjer zahtjeva za `/cijena`:

```json
{"noci": 3, "cijena_noci": 80, "popust": 0.1}
```

Odgovor: `{"iznos": 216.0}`

Pravila validacije: `noci` od 1 do 30, `cijena_noci` veća od 0 i najviše 10.000, `popust` od 0 do 1. Neispravan unos vraća **422**, nedostajući ili pogrešan ključ **401**, a ako ključ nije postavljen na serveru **503**.

## Struktura

```
app/
├── logika.py     obračun i pravila, bez zavisnosti od FastAPI-ja
└── main.py       endpointi, Pydantic modeli, provjera API ključa
tests/
├── test_logika.py
└── test_api.py
.github/workflows/ci.yml
```

## Pokretanje

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt -r requirements-dev.txt

set API_KLJUC=moj-tajni-kljuc   # Windows cmd  (PowerShell: $env:API_KLJUC="..."; Linux/Mac: export API_KLJUC=...)
uvicorn app.main:app --reload
```

Dokumentacija: http://127.0.0.1:8000/docs. U Swaggeru se ključ šalje kroz polje `x-api-key`.

## Testovi

```bash
pytest --cov=app --cov-report=term-missing
```

| Fajl | Šta pokriva |
|---|---|
| `test_logika.py` (13) | obračun, popust, zaokruživanje, granice (1 i 30 noći, popust 0 i 1, maksimalna cijena), neispravne vrijednosti → `ValueError` |
| `test_api.py` (27) | `/health`; ispravni zahtjevi; granični slučajevi; 11 neispravnih unosa → 422 (van opsega, pogrešan tip, nedostaje polje, prazno tijelo); `Infinity` i neispravan JSON → 422; bez ključa i pogrešan ključ → 401; ključ sa ne-ASCII znakovima ne ruši server; nekonfigurisan ključ → 503; poruka greške ne otkriva ključ |

API testovi koriste `TestClient`, a ključ se postavlja kroz `monkeypatch`, pa testovi ne zavise od okruženja na računaru.

## CI

Workflow `.github/workflows/ci.yml` se pokreće na svaki push na `main` i na pull request. Ima dva posla:

1. **kvalitet-i-testovi**: `ruff check`, `ruff format --check`, `mypy app` (strict), `pytest` sa minimalnom pokrivenošću od 90%
2. **bezbjednost**: `bandit -r app`, `pip-audit -r requirements.txt`

Oba alata vraćaju grešku kad nađu problem, pa zelen CI znači da nema nalaza.

## Bezbjednosni pregled

```bash
bandit -c pyproject.toml -r app
pip-audit -r requirements.txt
ruff check .        # uključena i S pravila (bandit pravila u ruff-u)
```

| Alat / pregled | Nalaz | Rješenje |
|---|---|---|
| bandit | nema nalaza u `app/` | – |
| pip-audit | nema poznatih ranjivosti u zavisnostima | verzije se ne zaključavaju na staru verziju, CI provjerava pri svakom push-u |
| ruff `S` pravila | `assert` i testni ključ u testovima (S101, S105) | obrazloženo: normalno za testove, ključ nije prava tajna; isključeno samo za `tests/` |
| Pregled validacije | JSON prihvata `Infinity` i `NaN`, što bi dalo besmislen iznos | `allow_inf_nan=False` i gornja granica cijene |
| Test `test_beskonacna_cijena_se_odbija` | zahtjev sa `Infinity` je odbijen, ali FastAPI u poruci o grešci vraća poslani unos; `Infinity` se ne može zapisati u JSON, pa je server vraćao **500** umjesto 422 | sopstveni handler za `RequestValidationError` vraća samo `loc`, `msg` i `type`, bez korisnikovog unosa; sad je odgovor 422, a unos se ne reflektuje nazad klijentu |
| Pregled autentikacije | `secrets.compare_digest` baca grešku za ne-ASCII tekst, pa bi takav ključ srušio zahtjev (500) | poređenje bajtova (`encode("utf-8")`); test sa ne-ASCII ključem |
| Pregled autentikacije | obično poređenje `==` otkriva ključ kroz razliku u vremenu odgovora | `secrets.compare_digest` (poređenje u konstantnom vremenu) |
| Konfiguracija | ključ u kodu bi završio na GitHub-u | ključ se čita iz varijable okruženja `API_KLJUC`; `.env` je u `.gitignore`, u repozitorijumu je samo `.env.example` |

## Rizici i mjere

| # | Rizik | Posljedica | Mjera |
|---|---|---|---|
| 1 | Neovlašćen pristup | bilo ko može koristiti `/cijena` | API ključ u zaglavlju, poređenje u konstantnom vremenu; bez konfigurisanog ključa servis odbija zahtjeve (503) umjesto da radi otvoreno |
| 2 | Curenje tajni | ključ dospije u repozitorijum ili logove | ključ samo u varijabli okruženja, `.env` u `.gitignore`, poruke grešaka ne sadrže ključ (pokriveno testom) |
| 3 | Neispravan ili zlonamjeran unos | pogrešni iznosi, `NaN`/`Infinity`, rušenje servisa | Pydantic validacija sa granicama, zabrana `inf`/`nan`, provjera i u poslovnoj logici; 20+ testova neispravnih i graničnih unosa |
| 4 | Ranjive zavisnosti | poznata ranjivost u FastAPI-ju ili Starlette-u | `pip-audit` u CI-ju pri svakom push-u; ažuriranje verzije kad se pojavi nalaz |
| 5 | Preopterećenje (mnogo zahtjeva) | servis postane nedostupan | ograničena veličina vrijednosti; za produkciju predviđeno ograničenje broja zahtjeva (npr. `slowapi` ili na reverse proxy-ju) |
