from core.base_module import HealthModule

class Almacenamiento(HealthModule):
    name = "almacenamiento"
    category = "Almacenamiento"

    def collect(self):
        items, alerts = [], []
        try:
            # Uso por storage en cada nodo
            for node in self.pve.nodes():
                for s in self.pve.node_storage(node):
                    total = float(s.get("total") or 0)
                    used = float(s.get("used") or 0)
                    pct = round(used / total * 100, 1) if total > 0 else 0
                    st = self.pct_status(pct)
                    items.append(self.item(
                        f"{node}/{s.get('storage')}",
                        f"{pct}% ({used//1e9}GB/{total//1e9}GB)",
                        st
                    ))
                    if st == "crit":
                        alerts.append(self.alert("critical", f"Storage {node}/{s.get('storage')} al {pct}%"))
                    elif st == "warn":
                        alerts.append(self.alert("warning", f"Storage {node}/{s.get('storage')} al {pct}%"))

                # ZFS pools
                try:
                    zfs = self.pve.api.nodes(node).disks.zfs.get()
                    for p in zfs:
                        items.append(self.item(
                            f"ZFS {node}/{p.get('name')}",
                            p.get("health", "?"),
                            "ok" if p.get("health") == "ONLINE" else "warn"
                        ))
                except Exception:
                    pass

            # Ceph (si aplica)
            try:
                ceph = self.pve.api.cluster.ceph.status.get()
                health = ceph.get("health", {}).get("status", "?")
                items.append(self.item("Ceph health", health,
                                       "ok" if health == "HEALTH_OK" else "warn"))
            except Exception:
                items.append(self.item("Ceph", "No configurado", "ok"))

            # PBS datastores
            try:
                usage = self.pbs.datastore_usage()
                for u in usage:
                    total = u.get("total") or 0
                    used = u.get("used") or 0
                    pct = round(used / total * 100, 1) if total else 0
                    st = self.pct_status(pct)
                    items.append(self.item(
                        f"PBS {u.get('store')}",
                        f"{pct}% ({used//1e9}GB/{total//1e9}GB)",
                        st
                    ))
                    if st != "ok":
                        alerts.append(self.alert(st, f"PBS {u.get('store')} al {pct}%"))
            except Exception as e:
                items.append(self.item("PBS datastores", f"Error: {e}", "warn"))

            # SMART
            for node in self.pve.nodes():
                try:
                    disks = self.pve.api.nodes(node).disks.list.get()
                    for d in disks:
                        items.append(self.item(
                            f"Disco {node}/{d.get('dev')}",
                            d.get("model", "?") + " " + d.get("health", "?"),
                            "ok" if d.get("health") in ("PASSED", "OK", None) else "warn"
                        ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
