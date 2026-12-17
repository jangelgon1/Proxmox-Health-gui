from core.base_module import HealthModule


class TendenciasCapacidad(HealthModule):
    name = "tendencias_capacidad"
    category = "Tendencias Capacidad"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                try:
                    rrd = self.pve.node_rrd(node, "day")
                except Exception:
                    continue

                if not rrd:
                    continue

                # Media de cpu y mem en la ventana de 24h
                cpu_vals = [float(p.get("cpu") or 0) for p in rrd if p.get("cpu") is not None]
                mem_vals = [float(p.get("mem") or 0) for p in rrd if p.get("mem") is not None]
                max_cpu = round(max(cpu_vals) * 100, 1) if cpu_vals else 0
                avg_cpu = round(sum(cpu_vals) / len(cpu_vals) * 100, 1) if cpu_vals else 0
                max_mem = round(max(mem_vals) * 100, 1) if mem_vals else 0
                avg_mem = round(sum(mem_vals) / len(mem_vals) * 100, 1) if mem_vals else 0

                items.append(self.item(
                    f"CPU {node} 24h",
                    f"avg {avg_cpu}% | max {max_cpu}%",
                    "ok" if max_cpu < 85 else "warn"
                ))
                items.append(self.item(
                    f"Mem {node} 24h",
                    f"avg {avg_mem}% | max {max_mem}%",
                    "ok" if max_mem < 85 else "warn"
                ))

            # Predicción de llenado de storage (últimos datos RRD storage)
            for node in self.pve.nodes():
                try:
                    storages = self.pve.node_storage(node)
                    for s in storages:
                        total = float(s.get("total") or 0)
                        used = float(s.get("used") or 0)
                        if total > 0:
                            pct = round(used / total * 100, 1)
                            if pct >= self.thresholds.get("storage_warn", 85):
                                alerts.append(self.alert(
                                    "warning",
                                    f"Storage {node}/{s.get('storage')} al {pct}%"
                                ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
