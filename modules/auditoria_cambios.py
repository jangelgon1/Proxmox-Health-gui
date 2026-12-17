from core.base_module import HealthModule
import time


class AuditoriaCambios(HealthModule):
    name = "auditoria_cambios"
    category = "Auditoría Cambios"

    def collect(self):
        items, alerts = [], []
        try:
            since = int(time.time()) - 7 * 86400
            admin_types = {
                "vzcreate", "qmcreate", "vzdestroy", "qmdestroy",
                "vzconfig", "qmconfig", "useradd", "usermod",
                "sysmodify", "srvreload", "network",
                "storage", "pveum", "pvenode", "cluster",
            }

            changes = []
            for node in self.pve.nodes():
                try:
                    tasks = self.pve.api.nodes(node).tasks.get(limit=200)
                except Exception:
                    continue
                for t in tasks:
                    ttype = t.get("type", "")
                    start = int(t.get("starttime") or 0)
                    if start < since:
                        continue
                    if ttype in admin_types:
                        changes.append({
                            "time": start,
                            "node": node,
                            "type": ttype,
                            "user": t.get("user", "?"),
                            "id": t.get("id", ""),
                            "status": t.get("status", "?"),
                        })

            changes.sort(key=lambda x: x["time"], reverse=True)
            items.append(self.item("Cambios admin últimos 7d", len(changes)))

            for c in changes[:50]:
                ts = time.strftime("%Y-%m-%d %H:%M", time.gmtime(c["time"]))
                items.append(self.item(
                    f"{ts} · {c['node']} · {c['type']}",
                    f"{c['user']} | id {c['id']} | {c['status']}",
                    "ok" if c["status"] in ("OK", None, "") else "warn"
                ))

            if len(changes) > 100:
                alerts.append(self.alert(
                    "warning",
                    f"{len(changes)} cambios de configuración en 7d — revisar"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
