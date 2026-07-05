import pathlib
from typing import Literal
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict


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


class Spiel(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    spieler1: WebSocket | None = None
    spieler1_schiffe: list[Schiff] | None = None
    spieler2: WebSocket | None = None
    spieler2_schiffe: list[Schiff] | None = None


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
            spiel.spieler1_schiffe = data["schiffe"]
        else:
            spiel.spieler2_schiffe = data["schiffe"]
        if spiel.spieler1_schiffe is not None and spiel.spieler2_schiffe is not None:
            assert spiel.spieler1 is not None and spiel.spieler2 is not None
            await spiel.spieler1.send_json({"event": "gegner_schießt"})
            await spiel.spieler2.send_json({"event": "schießen"})
        await websocket.receive_json()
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
