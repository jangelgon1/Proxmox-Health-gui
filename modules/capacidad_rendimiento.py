from core.base_module import HealthModule
import math

class CapacidadRendimiento(HealthModule):
    name = "capacidad_rendimiento"
    category = "Capacidad y Rendimiento"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                st = self.pve.node_status(node)

                cpu = round(float(st.get("cpu", 0) or 0) * 100, 1)

                mem = st.get("memory") or {}
                mem_pct = round(float(mem.get("used", 0) or 0) / max(float(mem.get("total", 1) or 1), 1) * 100, 1)

                swap = st.get("swap") or {}
                swap_pct = round(float(swap.get("used", 0) or 0) / max(float(swap.get("total", 1) or 1), 1) * 100, 1)

                load = st.get("loadavg") or [0, 0, 0]
                load_str = ", ".join(str(round(float(x), 2)) for x in load)

                uptime = int(float(st.get("uptime", 0) or 0))

                items.append(self.item(f"CPU {node}", f"{cpu}%", self.pct_status(cpu)))
                items.append(self.item(f"Memoria {node}", f"{mem_pct}%", self.pct_status(mem_pct)))
                items.append(self.item(f"Swap {node}", f"{swap_pct}%", self.pct_status(swap_pct)))
                items.append(self.item(f"Load {node}", load_str))
                items.append(self.item(f"Uptime {node}", f"{uptime // 3600}h"))

                # IO delay
                io = st.get("io") or {}
                if io:
                    delay = float(io.get("delay", 0) or 0)
                    items.append(self.item(f"IO delay {node}", f"{round(delay, 2)}%"))

                # Tendencia RRD (última hora)
                try:
                    rrd = self.pve.node_rrd(node, "hour")
                    if rrd:
                        last = rrd[-1]
                        last_cpu = float(last.get("cpu", 0) or 0)
                        items.append(self.item(
                            f"RRD CPU {node} (1h)",
                            f"{round(last_cpu * 100, 1)}%"
                        ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
