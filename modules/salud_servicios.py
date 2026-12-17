from core.base_module import HealthModule


class SaludServicios(HealthModule):
    name = "salud_servicios"
    category = "Salud Servicios"

    CRITICAL = ("pve-cluster", "corosync", "pvedaemon", "pveproxy", "pvestatd")

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                try:
                    services = self.pve.api.nodes(node).services.get()
                except Exception as e:
                    alerts.append(self.alert("warning", f"No se pudo consultar servicios en {node}: {e}"))
                    continue

                svc_map = {s.get("name"): s for s in services if s.get("name")}
                for name in self.CRITICAL:
                    s = svc_map.get(name)
                    if not s:
                        items.append(self.item(
                            f"Servicio {node}/{name}",
                            "no encontrado",
                            "warn"
                        ))
                        continue

                    state = s.get("state", "?")
                    # En PVE 9 la API devuelve state="running" y active ausente/None
                    is_running = (state == "running")
                    st = "ok" if is_running else "crit"
                    items.append(self.item(
                        f"Servicio {node}/{name}",
                        f"estado {state}",
                        st
                    ))
                    if not is_running:
                        alerts.append(self.alert(
                            "critical",
                            f"Servicio crítico {node}/{name} en estado {state}"
                        ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
