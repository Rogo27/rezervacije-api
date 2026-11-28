import os
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.logika import MAX_CIJENA_NOCI, MAX_NOCI, izracunaj_iznos

app = FastAPI(title="Rezervacije API", version="1.0.0")


@app.exception_handler(RequestValidationError)
async def greska_validacije(_: Request, exc: RequestValidationError) -> JSONResponse:
    greske = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": greske})


class ZahtjevCijene(BaseModel):
    noci: int = Field(ge=1, le=MAX_NOCI)
    cijena_noci: float = Field(gt=0, le=MAX_CIJENA_NOCI, allow_inf_nan=False)
    popust: float = Field(default=0.0, ge=0.0, le=1.0, allow_inf_nan=False)


class OdgovorCijene(BaseModel):
    iznos: float


def provjeri_api_kljuc(x_api_key: Annotated[str | None, Header()] = None) -> None:
    ocekivani = os.environ.get("API_KLJUC")
    if not ocekivani:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API ključ nije konfigurisan na serveru",
        )
    if x_api_key is None or not secrets.compare_digest(
        x_api_key.encode("utf-8"), ocekivani.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Neispravan ili nedostaje API ključ",
        )


@app.post(
    "/cijena",
    response_model=OdgovorCijene,
    dependencies=[Depends(provjeri_api_kljuc)],
)
def izracunaj(z: ZahtjevCijene) -> OdgovorCijene:
    return OdgovorCijene(iznos=izracunaj_iznos(z.noci, z.cijena_noci, z.popust))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
