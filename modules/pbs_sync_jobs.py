from core.base_module import HealthModule
import time


class PBSSyncJobs(HealthModule):
    name = "pbs_sync_jobs"
    category = "Sync Jobs PBS"

    def collect(self):
        items, alerts = [], []
        try:
            try:
                jobs = self.pbs.get("admin/sync") or []
            except Exception:
                jobs = []

            if not jobs:
                items.append(self.item("Sync jobs PBS", "no configurados", "ok"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            items.append(self.item("Sync jobs configurados", len(jobs)))

            failed = 0
            for j in jobs:
                jid = j.get("id", "?")
                store = j.get("store", "?")
                remote = j.get("remote", "?")
                remote_store = j.get("remote-store", "?")
                direction = j.get("sync-direction", "pull")
                last_state = j.get("last-run-state", "?")
                last_end = j.get("last-run-endtime")
                next_run = j.get("next-run")

                st = "ok"
                if last_state not in ("OK", None, ""):
                    st = "crit"
                    failed += 1
                    alerts.append(self.alert(
                        "critical",
                        f"Sync job {jid} ({store} ← {remote}/{remote_store}) último estado: {last_state}"
                    ))

                last_str = "nunca"
                if last_end:
                    try:
                        last_str = time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(last_end)))
                    except Exception:
                        last_str = str(last_end)

                next_str = "?"
                if next_run:
                    try:
                        next_str = time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(next_run)))
                    except Exception:
                        next_str = str(next_run)

                items.append(self.item(
                    f"Sync {jid} · {store} ← {remote}/{remote_store}",
                    f"dir {direction} | último {last_str} ({last_state}) | próximo {next_str}",
                    st
                ))

            items.append(self.item("Sync jobs con fallos", failed,
                                   "ok" if failed == 0 else "crit"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
