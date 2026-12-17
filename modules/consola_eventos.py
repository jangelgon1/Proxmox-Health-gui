from core.base_module import HealthModule
from datetime import datetime, timezone

class ConsolaEventos(HealthModule):
    name = "consola_eventos"
    category = "Consola de Eventos"

    def collect(self):
        items, alerts = [], []
        try:
            pve_errs = self.pve.recent_errors(hours=24)
            pbs_errs = self.pbs.recent_errors(hours=24)
            all_errs = sorted(pve_errs + pbs_errs, key=lambda x: x["time"], reverse=True)

            items.append(self.item("Errores últimas 24h", len(all_errs),
                                   "ok" if not all_errs else "crit"))
            if all_errs:
                alerts.append(self.alert("critical",
                    f"{len(all_errs)} eventos de error en las últimas 24h"))

            for e in all_errs[:100]:  # muestra los 100 más recientes
                ts = datetime.fromtimestamp(e["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                items.append(self.item(
                    f"{ts} · {e.get('node')} · {e.get('type')} {e.get('vmid', '')}",
                    f"{e.get('user', '?')} — {e.get('status')}",
                    "crit"
                ))

            if not all_errs:
                items.append(self.item("Sin errores recientes", "OK", "ok"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
