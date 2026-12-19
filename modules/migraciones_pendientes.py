from core.base_module import HealthModule
import time


class MigracionesPendientes(HealthModule):
    name = "migraciones_pendientes"
    category = "Migraciones"

    def collect(self):
        items, alerts = [], []
        try:
            since = int(time.time()) - 24 * 3600
            mig = []
            for node in self.pve.nodes():
                try:
                    tasks = self.pve.api.nodes(node).tasks.get(limit=200)
                except Exception:
                    continue
                for t in tasks:
                    ttype = t.get("type", "")
                    if ttype not in ("qmigrate", "vzmigrate"):
                        continue
                    start = int(t.get("starttime") or 0)
                    if start < since:
                        continue
                    mig.append({
                        "node": node,
                        "time": start,
                        "type": ttype,
                        "id": t.get("id"),
                        "status": t.get("status"),
                        "user": t.get("user"),
                    })

            mig.sort(key=lambda x: x["time"], reverse=True)
            items.append(self.item("Migraciones últimas 24h", len(mig)))

            failed = [m for m in mig if m["status"] not in (None, "", "OK", "running")]
            running = [m for m in mig if m["status"] == "running"]

            items.append(self.item("Migraciones en curso", len(running),
                                   "ok" if not running else "warn"))
            items.append(self.item("Migraciones fallidas 24h", len(failed),
                                   "ok" if not failed else "crit"))

            for m in mig[:30]:
                ts = time.strftime("%Y-%m-%d %H:%M", time.gmtime(m["time"]))
                items.append(self.item(
                    f"{ts} · {m['type']} · {m['id']}",
                    f"nodo {m['node']} | {m['user']} | {m['status']}",
                    "ok" if m["status"] in ("OK", "running", None) else "crit"
                ))

            if failed:
                alerts.append(self.alert(
                    "critical",
                    f"{len(failed)} migraciones fallidas en 24h"
                ))
            if running:
                alerts.append(self.alert(
                    "warning",
                    f"{len(running)} migraciones en curso"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
