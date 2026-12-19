import os
import yaml
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from api import Api
from core.version import APP_NAME, APP_VERSION


def load_config(filename="config.yaml"):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


config = load_config()
api = Api(config)

# Configuración de seguridad web (opcional pero recomendada)
web_cfg = config.get("web") or {}
WEB_API_KEY = os.environ.get("PHG_API_KEY") or web_cfg.get("api_key") or ""

app = FastAPI(title=f"{APP_NAME} API", version=APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_api_key(x_api_key: str = Header(default="")):
    """
    Si hay una API Key configurada (en config.yaml -> web.api_key o variable
    de entorno PHG_API_KEY), exige que la cabecera X-API-Key coincida.
    Si no hay API Key configurada, permite acceso sin autenticación.
    """
    if WEB_API_KEY and x_api_key != WEB_API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized: invalid or missing X-API-Key")


@app.get("/api/version")
def get_version(_: None = Depends(check_api_key)):
    return {"version": api.get_version()}


@app.get("/api/tabs")
def get_tabs(_: None = Depends(check_api_key)):
    return api.get_tabs()


@app.get("/api/module/{name}")
def get_module(name: str, _: None = Depends(check_api_key)):
    res = api.get_module(name)
    # Devolvemos 200 incluso si ok=False para que el frontend pinte el error en su panel
    return JSONResponse(status_code=200, content=res)


@app.get("/api/global_alerts")
def get_global_alerts(_: None = Depends(check_api_key)):
    return api.get_global_alerts()


@app.get("/api/health")
def health():
    # Endpoint público de healthcheck (sin API key)
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION}


# Servir la UI estática (index.html, app.js, style.css)
# IMPORTANTE: montar al final para no tapar las rutas /api/*
ui_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui")
if os.path.isdir(ui_dir):
    app.mount("/", StaticFiles(directory=ui_dir, html=True), name="ui")


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("PHG_HOST", "0.0.0.0")
    port = int(os.environ.get("PHG_PORT", "8080"))

    if WEB_API_KEY:
        print(f"[PHG] Modo web con API Key activa (cabecera X-API-Key)")
    else:
        print("[PHG] AVISO: Modo web sin API Key. Configura 'web.api_key' en config.yaml o PHG_API_KEY.")

    uvicorn.run(app, host=host, port=port, log_level="info")
