from core.base_module import HealthModule
import time


class Replicacion(HealthModule):
    name = "replicacion"
    category = "Replicación"

    def collect(self):
        items, alerts = [], []
        try:
            try:
                jobs = self.pve.api.cluster.replication.get()
            except Exception:
                jobs = []

            items.append(self.item("Jobs de replicación", len(jobs)))

            failed = 0
            for j in jobs:
                jid = j.get("id") or f"{j.get('guest')}-{j.get('target')}"
                guest = j.get("guest", "?")
                target = j.get("target", "?")
                schedule = j.get("schedule", "?")
                last_sync = j.get("last_sync")
                duration = j.get("duration", 0)
                fail_count = j.get("fail_count", 0)

                status = "ok"
                if fail_count and int(fail_count) > 0:
                    status = "crit"
                    failed += 1
                    alerts.append(self.alert(
                        "critical",
                        f"Replicación {jid} (guest {guest} → {target}) con {fail_count} fallos"
                    ))

                last_str = "nunca"
                if last_sync:
                    try:
                        last_str = time.strftime(
                            "%Y-%m-%d %H:%M",
                            time.gmtime(int(last_sync))
                        )
                    except Exception:
                        last_str = str(last_sync)

                items.append(self.item(
                    f"Replica {jid} · guest {guest} → {target}",
                    f"schedule {schedule} | último {last_str} | duración {duration}s | fallos {fail_count}",
                    status
                ))

            items.append(self.item(
                "Jobs con fallos", failed,
                "ok" if failed == 0 else "crit"
            ))

            # Espacio libre en storages destino (chequeo rápido en nodos)
            for node in self.pve.nodes():
                try:
                    storages = self.pve.node_storage(node)
                    for s in storages:
                        total = float(s.get("total") or 0)
                        used = float(s.get("used") or 0)
                        if total > 0:
                            pct = round(used / total * 100, 1)
                            if pct >= self.thresholds.get("storage_crit", 95):
                                alerts.append(self.alert(
                                    "critical",
                                    f"Storage {node}/{s.get('storage')} al {pct}% (riesgo para replicación)"
                                ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
