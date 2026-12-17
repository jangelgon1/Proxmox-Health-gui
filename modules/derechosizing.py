from core.base_module import HealthModule


class Derechosizing(HealthModule):
    name = "derechosizing"
    category = "Derechosizing"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc") and r.get("status") == "running"]

            idle_cpu = []
            under_mem = []

            for v in vms:
                node = v.get("node")
                vmid = v.get("vmid")
                vtype = v.get("type")
                name = v.get("name", "")

                # Uso actual de CPU y memoria
                cpu_pct = float(v.get("cpu") or 0) * 100
                maxcpu = float(v.get("maxcpu") or 1)
                mem_pct = (float(v.get("mem") or 0) / max(float(v.get("maxmem") or 1), 1)) * 100

                # Heurística simple: si CPU < 5% y memoria < 40% de lo asignado
                if cpu_pct < 5.0 and mem_pct < 40.0:
                    idle_cpu.append({
                        "vmid": vmid, "name": name, "type": vtype, "node": node,
                        "cpu_pct": round(cpu_pct, 2), "mem_pct": round(mem_pct, 1),
                        "maxcpu": maxcpu,
                    })
                elif mem_pct < 30.0:
                    under_mem.append({
                        "vmid": vmid, "name": name, "type": vtype, "node": node,
                        "mem_pct": round(mem_pct, 1),
                        "maxmem_gb": round(float(v.get("maxmem") or 0) / 1e9, 1),
                    })

            items.append(self.item("Invitados en ejecución", len(vms)))
            items.append(self.item("Infrautilizados (CPU+RAM)", len(idle_cpu),
                                   "ok" if not idle_cpu else "warn"))
            items.append(self.item("RAM infrautilizada (<30%)", len(under_mem)))

            for x in idle_cpu[:30]:
                items.append(self.item(
                    f"{x['type']} {x['vmid']} · {x['name']}",
                    f"nodo {x['node']} | CPU {x['cpu_pct']}% (asignados {x['maxcpu']}) | RAM {x['mem_pct']}%",
                    "warn"
                ))
            for x in under_mem[:30]:
                items.append(self.item(
                    f"{x['type']} {x['vmid']} · {x['name']}",
                    f"nodo {x['node']} | RAM {x['mem_pct']}% de {x['maxmem_gb']}GB",
                    "ok"
                ))

            if idle_cpu:
                alerts.append(self.alert("warning",
                    f"{len(idle_cpu)} invitados infrautilizados (CPU<5%, RAM<40%)"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
