from core.base_module import HealthModule


class SaludLXC(HealthModule):
    name = "salud_lxc"
    category = "Salud LXC"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            cts = [r for r in resources if r.get("type") == "lxc" and r.get("status") == "running"]
            items.append(self.item("CT LXC en ejecución", len(cts)))

            sin_mem = []
            sin_rootfs = []
            for c in cts:
                node = c.get("node")
                vmid = c.get("vmid")
                name = c.get("name", "")
                try:
                    cfg = self.pve.api.nodes(node).lxc(vmid).config.get()
                except Exception:
                    cfg = {}
                rootfs = cfg.get("rootfs", "")
                mem = c.get("maxmem", 0) or 0
                if not rootfs:
                    sin_rootfs.append((vmid, name, node))
                if mem <= 0:
                    sin_mem.append((vmid, name, node))
                items.append(self.item(
                    f"CT {vmid} · {name}",
                    f"nodo {node} | RAM {round(mem/1e9,1)}GB | rootfs {rootfs[:40] or '?'}"
                ))

            items.append(self.item("CT sin rootfs configurado", len(sin_rootfs),
                                   "ok" if not sin_rootfs else "warn"))
            items.append(self.item("CT sin límite de memoria", len(sin_mem),
                                   "ok" if not sin_mem else "warn"))

            if sin_mem:
                alerts.append(self.alert("warning", f"{len(sin_mem)} CT sin límite de memoria"))
            if sin_rootfs:
                alerts.append(self.alert("warning", f"{len(sin_rootfs)} CT sin rootfs"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
