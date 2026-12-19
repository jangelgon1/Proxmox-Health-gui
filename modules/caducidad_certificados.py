from core.base_module import HealthModule
from datetime import datetime, timezone
import time


class CaducidadCertificados(HealthModule):
    name = "caducidad_certificados"
    category = "Caducidad Certs"

    def collect(self):
        items, alerts = [], []
        try:
            now = time.time()
            for node in self.pve.nodes():
                try:
                    certs = self.pve.api.nodes(node).certificates.info.get()
                except Exception:
                    continue
                for c in certs:
                    ts = c.get("notafter")
                    if not ts:
                        continue
                    try:
                        days = (int(ts) - now) / 86400.0
                    except Exception:
                        continue
                    st = "ok"
                    if days < 0:
                        st = "crit"
                        alerts.append(self.alert("critical", f"Cert {node}/{c.get('filename')} CADUCADO"))
                    elif days < 30:
                        st = "crit"
                        alerts.append(self.alert("critical", f"Cert {node}/{c.get('filename')} caduca en {days:.0f} días"))
                    elif days < 90:
                        st = "warn"
                        alerts.append(self.alert("warning", f"Cert {node}/{c.get('filename')} caduca en {days:.0f} días"))
                    fecha = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
                    items.append(self.item(
                        f"Cert {node}/{c.get('filename', 'cert')}",
                        f"expira {fecha} (en {days:.0f} días)",
                        st
                    ))
            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
