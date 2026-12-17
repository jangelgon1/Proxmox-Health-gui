from core.base_module import HealthModule
import time


class PBSMantenimiento(HealthModule):
    name = "pbs_mantenimiento"
    category = "PBS Mantenimiento"

    @staticmethod
    def _fmt_ts(ts):
        if not ts:
            return "nunca"
        try:
            return time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(ts)))
        except Exception:
            return str(ts)

    def collect(self):
        items, alerts = [], []
        try:
            try:
                usage = self.pbs.datastore_usage()
            except Exception as e:
                return {"ok": False, "items": [], "alerts": [], "error": str(e)}

            for u in usage:
                store = u.get("store", "?")
                try:
                    tasks = self.pbs.get(f"nodes/localhost/tasks?store={store}") or []
                except Exception:
                    tasks = []

                # Últimos GC / Prune / Verify por datastore
                for wtype in ("garbage_collection", "prune", "verify"):
                    relevant = [
                        t for t in tasks
                        if (t.get("worker_type") or t.get("type")) == wtype
                    ]
                    if not relevant:
                        items.append(self.item(
                            f"PBS {store} {wtype}",
                            "sin ejecuciones recientes",
                            "warn"
                        ))
                        continue

                    relevant.sort(key=lambda x: x.get("starttime", 0), reverse=True)
                    last = relevant[0]
                    status = last.get("status", "?")
                    ts = self._fmt_ts(last.get("starttime"))
                    st = "ok" if status == "OK" else "warn"
                    items.append(self.item(
                        f"PBS {store} {wtype}",
                        f"último {ts} | estado {status}",
                        st
                    ))
                    if status not in ("OK", None, ""):
                        alerts.append(self.alert(
                            "warning",
                            f"PBS {store} {wtype} último estado {status}"
                        ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
