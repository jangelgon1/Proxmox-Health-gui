from core.base_module import HealthModule


class PSIPressure(HealthModule):
    name = "psi_pressure"
    category = "Presión PSI"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                try:
                    rrd = self.pve.node_rrd(node, "hour")
                except Exception:
                    continue
                if not rrd:
                    continue

                last = rrd[-1]
                # PVE 9.x puede exponer campos pressure* en RRD
                pcpu_some = last.get("pressurecpusome")
                pcpu_full = last.get("pressurecpufull")
                pio_some = last.get("pressureiosome")
                pio_full = last.get("pressureiofull")
                pmem_some = last.get("pressurememorysome")
                pmem_full = last.get("pressurememoryfull")

                if pcpu_some is not None:
                    v = round(float(pcpu_some) * 100, 1)
                    items.append(self.item(
                        f"PSI CPU some {node}", f"{v}%",
                        "ok" if v < 10 else ("warn" if v < 30 else "crit")
                    ))
                    if v >= 30:
                        alerts.append(self.alert("warning", f"PSI CPU some en {node} al {v}%"))
                if pcpu_full is not None:
                    v = round(float(pcpu_full) * 100, 1)
                    items.append(self.item(
                        f"PSI CPU full {node}", f"{v}%",
                        "ok" if v < 5 else ("warn" if v < 20 else "crit")
                    ))
                if pio_some is not None:
                    v = round(float(pio_some) * 100, 1)
                    items.append(self.item(
                        f"PSI IO some {node}", f"{v}%",
                        "ok" if v < 10 else ("warn" if v < 30 else "crit")
                    ))
                    if v >= 30:
                        alerts.append(self.alert("warning", f"PSI IO some en {node} al {v}%"))
                if pio_full is not None:
                    v = round(float(pio_full) * 100, 1)
                    items.append(self.item(
                        f"PSI IO full {node}", f"{v}%",
                        "ok" if v < 5 else ("warn" if v < 20 else "crit")
                    ))
                if pmem_some is not None:
                    v = round(float(pmem_some) * 100, 1)
                    items.append(self.item(
                        f"PSI MEM some {node}", f"{v}%",
                        "ok" if v < 10 else ("warn" if v < 30 else "crit")
                    ))
                if pmem_full is not None:
                    v = round(float(pmem_full) * 100, 1)
                    items.append(self.item(
                        f"PSI MEM full {node}", f"{v}%",
                        "ok" if v < 5 else ("warn" if v < 20 else "crit")
                    ))

                if pcpu_some is None and pio_some is None:
                    items.append(self.item(
                        f"PSI {node}",
                        "campos pressure* no presentes en RRD (PVE < 9 o kernel sin PSI)",
                        "warn"
                    ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
