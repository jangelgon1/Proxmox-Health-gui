from core.base_module import HealthModule
import time


class TareasProgramadas(HealthModule):
    name = "tareas_programadas"
    category = "Tareas Programadas"

    def collect(self):
        items, alerts = [], []
        try:
            # Jobs de backup PVE
            try:
                jobs = self.pve.api.cluster.backup.get()
            except Exception:
                jobs = []

            items.append(self.item("Jobs backup PVE", len(jobs)))
            for j in jobs:
                sched = j.get("schedule", "?")
                start = j.get("starttime") or "?"
                vmid = j.get("vmid", "all")
                storage = j.get("storage", "?")
                items.append(self.item(
                    f"Backup {j.get('id', '?')}",
                    f"schedule {sched} | vmid {vmid} | storage {storage} | start {start}"
                ))

            # Próxima ejecución estimada para PBS (GC/Prune/Verify)
            try:
                usage = self.pbs.datastore_usage()
            except Exception as e:
                usage = []
                items.append(self.item("PBS datastores", f"Error: {e}", "warn"))

            for u in usage:
                store = u.get("store", "?")
                try:
                    tasks = self.pbs.get(f"nodes/localhost/tasks?store={store}") or []
                except Exception:
                    tasks = []

                for wtype in ("garbage_collection", "prune", "verify"):
                    recent = [
                        t for t in tasks
                        if (t.get("worker_type") or t.get("type")) == wtype
                    ]
                    if recent:
                        recent.sort(key=lambda x: x.get("starttime", 0), reverse=True)
                        last = recent[0]
                        ts = time.strftime(
                            "%Y-%m-%d %H:%M",
                            time.gmtime(last.get("starttime", 0))
                        )
                        items.append(self.item(
                            f"PBS {store} {wtype}",
                            f"última {ts} | estado {last.get('status')}"
                        ))
                    else:
                        items.append(self.item(
                            f"PBS {store} {wtype}",
                            "sin datos",
                            "warn"
                        ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
