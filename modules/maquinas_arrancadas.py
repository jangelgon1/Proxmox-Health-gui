from core.base_module import HealthModule


class MaquinasArrancadas(HealthModule):
    name = "maquinas_arrancadas"
    category = "Máquinas Arrancadas"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()

            vms = [
                r for r in resources
                if r.get("type") == "qemu" and r.get("status") == "running"
            ]
            cts = [
                r for r in resources
                if r.get("type") == "lxc" and r.get("status") == "running"
            ]

            items.append(self.item("VMs QEMU arrancadas", len(vms), "ok"))
            items.append(self.item("Contenedores LXC arrancados", len(cts), "ok"))
            items.append(self.item("Total arrancadas", len(vms) + len(cts), "ok"))

            # VMs QEMU
            for v in sorted(vms, key=lambda x: (x.get("node", ""), x.get("vmid", 0))):
                maxcpu = v.get("maxcpu", "?")
                cores_used = round(float(v.get("cpu") or 0) * float(v.get("maxcpu") or 1), 2)
                cpu_pct = round(float(v.get("cpu") or 0) * 100, 1)
                maxmem = (float(v.get("maxmem") or 0)) / 1e9
                uptime_h = int(float(v.get("uptime") or 0)) // 3600
                items.append(self.item(
                    f"VM {v.get('vmid')} · {v.get('name', '')}",
                    f"nodo {v.get('node')} | CPU {maxcpu} cores "
                    f"({cores_used} en uso / {cpu_pct}%) | "
                    f"RAM {maxmem:.1f}GB | uptime {uptime_h}h",
                    "ok"
                ))

            # Contenedores LXC
            for c in sorted(cts, key=lambda x: (x.get("node", ""), x.get("vmid", 0))):
                maxcpu = c.get("maxcpu", "?")
                cores_used = round(float(c.get("cpu") or 0) * float(c.get("maxcpu") or 1), 2)
                cpu_pct = round(float(c.get("cpu") or 0) * 100, 1)
                maxmem = (float(c.get("maxmem") or 0)) / 1e9
                uptime_h = int(float(c.get("uptime") or 0)) // 3600
                items.append(self.item(
                    f"CT {c.get('vmid')} · {c.get('name', '')}",
                    f"nodo {c.get('node')} | CPU {maxcpu} cores "
                    f"({cores_used} en uso / {cpu_pct}%) | "
                    f"RAM {maxmem:.1f}GB | uptime {uptime_h}h",
                    "ok"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
