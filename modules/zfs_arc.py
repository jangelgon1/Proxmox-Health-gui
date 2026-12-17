from core.base_module import HealthModule


class ZFSARC(HealthModule):
    name = "zfs_arc"
    category = "ZFS ARC"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                try:
                    arc = self.pve.api.nodes(node).disks.zfs.get()
                except Exception:
                    continue

                # Buscar stats de ARC si están expuestas vía /nodes/{node}/status o /storage
                try:
                    st = self.pve.node_status(node)
                except Exception:
                    st = {}

                # Campos típicos si el kernel/collectd los exporta
                arc_size = st.get("zfs_arc_size") or st.get("arc_size")
                arc_max = st.get("zfs_arc_max") or st.get("arc_max")
                arc_hit = st.get("zfs_arc_hit_ratio") or st.get("arc_hit_ratio")

                if arc_size is None and arc_max is None and arc_hit is None:
                    items.append(self.item(
                        f"ZFS ARC {node}",
                        "sin métricas ARC expuestas por la API (opcional: usar zpool iostat / arcstat vía SSH)",
                        "ok"
                    ))
                    continue

                if arc_size is not None:
                    size_gb = float(arc_size) / 1e9
                    items.append(self.item(f"ARC size {node}", f"{size_gb:.2f} GB"))
                if arc_max is not None:
                    max_gb = float(arc_max) / 1e9
                    items.append(self.item(f"ARC max {node}", f"{max_gb:.2f} GB"))
                if arc_hit is not None:
                    hit_pct = round(float(arc_hit) * 100, 1) if float(arc_hit) <= 1 else round(float(arc_hit), 1)
                    st_hit = "ok" if hit_pct >= 80 else ("warn" if hit_pct >= 60 else "crit")
                    items.append(self.item(f"ARC hit ratio {node}", f"{hit_pct}%", st_hit))
                    if hit_pct < 60:
                        alerts.append(self.alert("warning", f"ARC hit ratio bajo en {node}: {hit_pct}%"))

                # Pools ZFS
                try:
                    pools = self.pve.api.nodes(node).disks.zfs.get()
                    for p in pools:
                        items.append(self.item(
                            f"ZFS pool {node}/{p.get('name')}",
                            p.get("health", "?"),
                            "ok" if p.get("health") == "ONLINE" else "warn"
                        ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
