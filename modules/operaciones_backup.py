from core.base_module import HealthModule
import time


class OperacionesBackup(HealthModule):
    name = "operaciones_backup"
    category = "Operaciones y Backup"

    def collect(self):
        items, alerts = [], []
        try:
            # Jobs de backup configurados
            try:
                jobs = self.pve.api.cluster.backup.get()
                items.append(self.item("Jobs de backup", len(jobs)))
            except Exception:
                jobs = []
                items.append(self.item("Jobs de backup", "N/A", "warn"))

            # Tareas de backup recientes (vzdump)
            recent = []
            for node in self.pve.nodes():
                try:
                    t = self.pve.node_tasks(node, typefilter="vzdump", limit=50)
                    recent.extend(t)
                except Exception:
                    pass
            items.append(self.item("Backups recientes (PVE)", len(recent)))

            # Filtrar tareas realmente fallidas:
            # En PVE, status suele ser "OK", "WARNINGS: x", "job errors", "running" o None
            failed = []
            for t in recent:
                status = t.get("status")
                if status is None or status == "" or status == "running":
                    continue
                if status == "OK":
                    continue
                # Ignorar advertencias benignas si las hay
                if isinstance(status, str) and status.upper().startswith("WARNINGS"):
                    continue
                failed.append(t)

            items.append(self.item(
                "Tareas fallidas", len(failed),
                "ok" if not failed else "crit"
            ))
            if failed:
                sample = ", ".join(
                    f"{t.get('type')}@{t.get('node')} ({t.get('status')})"
                    for t in failed[:3]
                )
                alerts.append(self.alert(
                    "critical",
                    f"{len(failed)} tareas fallidas: {sample}"
                ))

            # Datastores PBS y uso
            stores = []
            try:
                usage = self.pbs.datastore_usage()
                for u in usage:
                    total = float(u.get("total") or 0)
                    used = float(u.get("used") or 0)
                    pct = round(used / total * 100, 1) if total else 0
                    items.append(self.item(
                        f"PBS {u.get('store')}",
                        f"{pct}% ({used/1e9:.1f}GB/{total/1e9:.1f}GB)",
                        self.pct_status(pct)
                    ))
                    stores.append(u.get("store"))
            except Exception as e:
                items.append(self.item("PBS datastores", f"Error: {e}", "warn"))

            # Backups sin verificar > umbral
            stale_days = self.thresholds.get("backup_stale_days", 7)
            now = time.time()
            stale_count = 0
            for store in stores:
                try:
                    snaps = self.pbs.datastore_snapshots(store)
                    for s in snaps:
                        verify = s.get("verification") or {}
                        last = verify.get("last")
                        if last:
                            last = float(last)
                            age_days = (now - last) / 86400
                            if age_days > stale_days:
                                stale_count += 1
                except Exception:
                    pass
            items.append(self.item(
                f"Backups sin verificar >{stale_days}d", stale_count,
                "ok" if stale_count == 0 else "warn"
            ))
            if stale_count:
                alerts.append(self.alert("warning", f"{stale_count} backups sin verificar"))

            # Tareas PBS por datastore
            for store in stores:
                try:
                    tasks = self.pbs.tasks(store)
                    items.append(self.item(f"Tareas PBS {store}", len(tasks)))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
