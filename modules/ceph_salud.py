from core.base_module import HealthModule


class CephSalud(HealthModule):
    name = "ceph_salud"
    category = "Salud Ceph"

    def collect(self):
        items, alerts = [], []
        try:
            try:
                ceph = self.pve.api.cluster.ceph.status.get()
            except Exception:
                items.append(self.item("Ceph", "no configurado en el clúster", "ok"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            health = (ceph.get("health") or {}).get("status", "?")
            st = "ok" if health == "HEALTH_OK" else ("warn" if health == "HEALTH_WARN" else "crit")
            items.append(self.item("Ceph Health", health, st))
            if st != "ok":
                alerts.append(self.alert(
                    "critical" if st == "crit" else "warning",
                    f"Ceph en estado {health}"
                ))

            osdmap = ceph.get("osdmap") or {}
            num_osd = osdmap.get("num_osds", 0)
            num_up = osdmap.get("num_up_osds", 0)
            num_in = osdmap.get("num_in_osds", 0)
            items.append(self.item(
                "OSDs",
                f"up {num_up}/{num_osd} | in {num_in}/{num_osd}",
                "ok" if num_up == num_osd and num_in == num_osd else "warn"
            ))

            monmap = ceph.get("monmap") or {}
            num_mon = monmap.get("num_mons", 0)
            items.append(self.item("Monitores Ceph", num_mon))

            # Pools
            try:
                pools = self.pve.api.cluster.ceph.pool.get()
                items.append(self.item("Pools Ceph", len(pools)))
            except Exception:
                pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
