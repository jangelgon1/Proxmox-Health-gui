from core.base_module import HealthModule

class InventarioVMs(HealthModule):
    name = "inventario_vms"
    category = "Inventario VMs"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]
            templates = [v for v in vms if v.get("template")]
            paused = [v for v in vms if v.get("status") in ("paused", "internal-error")]

            items.append(self.item("Total VM/CT", len(vms)))
            items.append(self.item("En ejecución", sum(1 for v in vms if v.get("status") == "running")))
            items.append(self.item("Plantillas / base VMs", len(templates)))
            items.append(self.item("CT LXC", sum(1 for v in vms if v.get("type") == "lxc")))
            items.append(self.item("VMs en paused/error", len(paused),
                                   "ok" if not paused else "warn"))

            # QEMU agent activo (usar ping/get-osinfo en lugar de network-get-interfaces)
            agent_missing = []
            for v in vms:
                if v.get("type") != "qemu" or v.get("status") != "running":
                    continue
                try:
                    self.pve.api.nodes(v["node"]).qemu(v["vmid"]).agent.post("ping")
                except Exception:
                    agent_missing.append(v["vmid"])

            items.append(self.item("VMs sin agente QEMU", len(agent_missing),
                                   "ok" if not agent_missing else "warn"))

            # Snapshots antiguos (ejemplo: >30 días)
            stale_snapshots = 0
            for v in vms:
                if v.get("status") != "running":
                    continue
                try:
                    snaps = self.pve.api.nodes(v["node"]).qemu(v["vmid"]).snapshot.get()
                    stale_snapshots += max(0, len(snaps) - 1)
                except Exception:
                    pass
            items.append(self.item("Snapshots acumulados", stale_snapshots,
                                   "ok" if stale_snapshots < 10 else "warn"))

            if paused:
                alerts.append(self.alert("warning", f"VMs en estado anómalo: {paused}"))
            if agent_missing:
                alerts.append(self.alert("warning", f"VMs sin agente QEMU: {agent_missing}"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
