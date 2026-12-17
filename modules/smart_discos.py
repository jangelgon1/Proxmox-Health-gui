from core.base_module import HealthModule


class SMARTDiscos(HealthModule):
    name = "smart_discos"
    category = "SMART Discos"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                try:
                    disks = self.pve.api.nodes(node).disks.list.get()
                except Exception:
                    continue

                for d in disks:
                    dev = d.get("dev", "?")
                    model = d.get("model", "?")
                    health = d.get("health", "?")
                    status = "ok" if health in ("PASSED", "OK", "UNKNOWN", None) else "warn"

                    if health not in ("PASSED", "OK", None):
                        alerts.append(self.alert(
                            "warning",
                            f"Disco {node}/{dev} ({model}) health={health}"
                        ))

                    items.append(self.item(
                        f"Disco {node}/{dev}",
                        f"{model} | health {health} | {d.get('size', 0) // 1e9:.0f}GB",
                        status
                    ))

                    # Atributos SMART si están expuestos
                    try:
                        smart = self.pve.api.nodes(node).disks.smart.get(disk=dev)
                        if isinstance(smart, dict):
                            temp = smart.get("temperature")
                            if temp:
                                items.append(self.item(
                                    f"Temp {node}/{dev}",
                                    f"{temp}°C",
                                    "ok" if temp < 50 else ("warn" if temp < 60 else "crit")
                                ))
                            realloc = smart.get("reallocated_sector_ct")
                            pending = smart.get("current_pending_sector")
                            uncorr = smart.get("offline_uncorrectable")
                            for label, val in (
                                ("Reallocated_Sector_Ct", realloc),
                                ("Current_Pending_Sector", pending),
                                ("Offline_Uncorrectable", uncorr),
                            ):
                                if val is not None:
                                    st = "ok" if int(val) == 0 else "warn"
                                    items.append(self.item(
                                        f"SMART {node}/{dev} {label}",
                                        val, st
                                    ))
                                    if int(val) > 0:
                                        alerts.append(self.alert(
                                            "warning",
                                            f"SMART {node}/{dev} {label}={val}"
                                        ))
                    except Exception:
                        pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
