import os
import sys
import yaml
import webview
from api import Api

APP_NAME = "Proxmox Health GUI"
APP_VERSION = "1.1.0"


def app_dir():
    """Directorio base para archivos de configuración (junto al ejecutable si está empaquetado)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(relative):
    """Ruta de recursos empaquetados (ui/, assets/) compatible con PyInstaller --onefile."""
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)


def load_config(filename="config.yaml"):
    path = os.path.join(app_dir(), filename)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    config = load_config()
    api = Api(config)

    window = webview.create_window(
        f"{APP_NAME} v{APP_VERSION}",
        resource_path(os.path.join("ui", "index.html")),
        js_api=api,
        width=1280,
        height=800,
        resizable=True,
        maximized=True,
    )

    # Evita el intento de cargar GTK en Linux y usa Qt (PySide6) directamente
    webview.start(gui="qt", debug=False)


if __name__ == "__main__":
    main()
