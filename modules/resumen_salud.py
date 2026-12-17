from core.base_module import HealthModule

class ResumenSalud(HealthModule):
    name = "resumen_salud"
    category = "Resumen y Salud"

    def collect(self):
        items, alerts = [], []
        try:
            status = self.pve.cluster_status()
            cluster = next((e for e in status if e.get("type") == "cluster"), {})
            nodes = [e for e in status if e.get("type") == "node"]
            online = sum(1 for n in nodes if n.get("online"))

            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]
            running = sum(1 for v in vms if v.get("status") == "running")

            quorate = bool(cluster.get("quorate", 0))
            items.append(self.item("Quórum", "OK" if quorate else "PERDIDO",
                                   "ok" if quorate else "crit"))
            if not quorate:
                alerts.append(self.alert("critical", "Clúster PVE sin quórum"))

            items.append(self.item("Nodos online", f"{online}/{len(nodes)}",
                                   "ok" if online == len(nodes) else "crit"))
            if online < len(nodes):
                alerts.append(self.alert("critical", f"Nodos offline: {len(nodes) - online}"))

            items.append(self.item("VMs en ejecución", f"{running}/{len(vms)}", "ok"))
            items.append(self.item("Alertas globales", "0", "ok"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
