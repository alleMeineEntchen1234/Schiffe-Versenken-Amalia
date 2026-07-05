import pathlib
from typing import Literal
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field


from fastapi_esbuild.bundler import Bundler, Config as BundlerConfig
from utils.jinja2 import template_loader
from utils.logging import dont_log
from utils import url_for
import live_reloading
from utils import Jinja2Templates
from add_http_status_codes import add_http_status_codes
from env import env

if env.sentry.backend_config is not None:
    import sentry_sdk

    sentry_sdk.init(
        **env.sentry.backend_config,
    )

app = FastAPI(**env.fastapi_options)

REIHEN = ["1", "2", "3", "4", "5", "6", "7", "8"]
SPALTEN = ["A", "B", "C", "D", "E", "F", "G", "H"]
SCHIFFGROESSEN = {
    "Zerstörer": 2,
    "UBoot": 3,
    "Kreuzer": 3,
    "Schlachtschiff": 4,
    "Flugzeugträger": 5,
}

templates = Jinja2Templates(pathlib.Path(__file__).parent / "templates")

add_http_status_codes(app)


app.include_router(live_reloading.router, prefix="/live_reloading")


staticfilesdir = pathlib.Path(__file__).parent / "static"
staticfilesdir.mkdir(parents=True, exist_ok=True)
app.mount("/static", dont_log(StaticFiles(directory=staticfilesdir)))


def consts():
    d = {
        "GLOBAL_STATIC_FILES_PREFIX": "/static",
        "is_prod": env.is_prod,
        "SENTRY_FRONTEND_URL": env.sentry.frontend_url,
        "LIVE_RELOADING_JS": url_for(live_reloading.js),
    }
    return d


bundler = Bundler(
    BundlerConfig(
        build_on_startup=env.build_on_startup,
        minify=env.is_prod,
        sourcemap=not env.is_prod,
    ),
    pathlib.Path(__file__).parent / "frontend",
    user_templates=template_loader(
        pathlib.Path(__file__).parent / "templates", prefix="user_templates/"
    ),
    user_template_ctx=lambda _: consts(),
)
app.get("/bundled_assets/{path:path}")(bundler.get_file)


@live_reloading.reload_listener
def rebuild(file: str | None):
    if file is None:
        bundler.reload()
        return
    if (pathlib.Path(__file__).parent / file).is_relative_to(
        pathlib.Path(__file__).parent / "frontend"
    ):
        bundler.reload()


@app.get("/")
def index(request: Request):
    return bundler.spa_response(request, "index.tsx", "Startseite")


bundler.add_build_file("index.tsx")


class Schiff(BaseModel):
    schiff: str
    position: str
    richtung: Literal["nach-links", "nach-unten"]


def felder(schiff: Schiff):
    x = SPALTEN.index(schiff.position[0])
    y = REIHEN.index(schiff.position[1])
    felder = []
    for i in range(SCHIFFGROESSEN[schiff.schiff]):
        if schiff.richtung == "nach-links":
            felder.append(SPALTEN[x + i] + REIHEN[y])
        if schiff.richtung == "nach-unten":
            felder.append(SPALTEN[x] + REIHEN[y + i])
    return felder


def schießen(
    treffer: set[str], schiffe: list[Schiff], feld: str
) -> Literal["getroffen", "nicht_getroffen", "versenkt"]:
    for schiff in schiffe:
        if feld in felder(schiff):
            treffer.add(feld)
            for s in felder(schiff):
                if s not in treffer:
                    return "getroffen"
            return "versenkt"
    return "nicht_getroffen"


def gewonnen(schiffe: list[Schiff], treffer: set[str]):
    for schiff in schiffe:
        for feld in felder(schiff):
            if feld not in treffer:
                return False
    return True


class Spiel(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    spieler1: WebSocket | None = None
    spieler1_schiffe: list[Schiff] | None = None
    treffer_feld1: set[str] = Field(default_factory=set)

    spieler2: WebSocket | None = None
    spieler2_schiffe: list[Schiff] | None = None
    treffer_feld2: set[str] = Field(default_factory=set)


spiele: dict[str, Spiel] = {}


@app.websocket("/ws")
async def ws(websocket: WebSocket, name: str):
    await websocket.accept()
    if name not in spiele:
        spiele[name] = Spiel()
    spiel = spiele[name]
    if spiel.spieler1 is None:
        spiel.spieler1 = websocket
    else:
        spiel.spieler2 = websocket
    try:
        if spiel.spieler1 is not None and spiel.spieler2 is not None:
            await spiel.spieler1.send_json({"event": "Spiel_startet"})
            await spiel.spieler2.send_json({"event": "Spiel_startet"})
        data = await websocket.receive_json()
        assert data["event"] == "Schiff"
        if spiel.spieler1 is websocket:
            spiel.spieler1_schiffe = [Schiff.model_validate(s) for s in data["schiffe"]]
        else:
            spiel.spieler2_schiffe = [Schiff.model_validate(s) for s in data["schiffe"]]
        if spiel.spieler1_schiffe is not None and spiel.spieler2_schiffe is not None:
            assert spiel.spieler1 is not None and spiel.spieler2 is not None
            await spiel.spieler1.send_json({"event": "gegner_schießt"})
            await spiel.spieler2.send_json({"event": "schießen"})
        while True:
            data = await websocket.receive_json()
            assert (
                spiel.spieler1_schiffe is not None
                and spiel.spieler2_schiffe is not None
            )
            assert spiel.spieler1 is not None and spiel.spieler2 is not None
            assert data["event"] == "schießen"
            if spiel.spieler1 is websocket:
                res = schießen(
                    spiel.treffer_feld2, spiel.spieler2_schiffe, data["feld"]
                )
                if gewonnen(spiel.spieler2_schiffe, spiel.treffer_feld2):
                    await spiel.spieler1.send_json({"event": "end", "win": True})
                    await spiel.spieler2.send_json({"event": "end", "win": False})
                    break
                await spiel.spieler1.send_json(
                    {"event": "shoot_result", "feld": data["feld"], "result": res}
                )
                await spiel.spieler2.send_json(
                    {"event": "other_shoot_result", "feld": data["feld"], "result": res}
                )
            else:
                res = schießen(
                    spiel.treffer_feld1,
                    spiel.spieler1_schiffe,
                    data["feld"],
                )

                if gewonnen(spiel.spieler1_schiffe, spiel.treffer_feld1):
                    await spiel.spieler2.send_json({"event": "end", "win": True})
                    await spiel.spieler1.send_json({"event": "end", "win": False})
                    break

                await spiel.spieler2.send_json(
                    {
                        "event": "shoot_result",
                        "feld": data["feld"],
                        "result": res,
                    }
                )

                await spiel.spieler1.send_json(
                    {
                        "event": "other_shoot_result",
                        "feld": data["feld"],
                        "result": res,
                    }
                )

    except WebSocketDisconnect:
        try:
            del spiele[name]
        except KeyError:
            pass
        await websocket.close()


favicon_path = staticfilesdir / "favicon.ico"
if favicon_path.exists():

    @app.get("/favicon.ico")
    def favicon():
        return FileResponse(favicon_path)
