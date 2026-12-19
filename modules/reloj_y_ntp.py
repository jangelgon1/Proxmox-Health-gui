from core.base_module import HealthModule


class RelojNTP(HealthModule):
    name = "reloj_ntp"
    category = "Reloj / NTP"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                try:
                    t = self.pve.api.nodes(node).time.get()
                except Exception:
                    t = {}
                ts = t.get("time")
                items.append(self.item(
                    f"Reloj {node}",
                    f"epoch {ts} ({t.get('localtime', '?')})",
                    "ok"
                ))

                # Servicios de sincronización horaria presentes
                try:
                    svcs = self.pve.api.nodes(node).services.get()
                    svc_map = {s.get("name"): s for s in svcs if s.get("name")}
                except Exception:
                    svc_map = {}

                found = None
                for cand in ("chrony", "systemd-timesyncd", "ntpd"):
                    if cand in svc_map:
                        found = (cand, svc_map[cand].get("state", "?"))
                        break
                if found:
                    name_s, state = found
                    st = "ok" if state == "running" else "crit"
                    items.append(self.item(
                        f"NTP {node}",
                        f"{name_s} estado {state}",
                        st
                    ))
                    if st == "crit":
                        alerts.append(self.alert(
                            "critical",
                            f"Nodo {node}: servicio NTP {name_s} en estado {state}"
                        ))
                else:
                    items.append(self.item(
                        f"NTP {node}",
                        "sin servicio NTP detectado (chrony/timesyncd/ntpd)",
                        "warn"
                    ))
                    alerts.append(self.alert(
                        "warning",
                        f"Nodo {node}: no se detecta servicio de sincronización horaria"
                    ))

            # Comparación de desfase entre nodos (diferencia de time)
            times = {}
            for node in self.pve.nodes():
                try:
                    t = self.pve.api.nodes(node).time.get()
                    if t.get("time"):
                        times[node] = int(t["time"])
                except Exception:
                    pass

            if len(times) >= 2:
                vals = list(times.values())
                skew = max(vals) - min(vals)
                st = "ok" if skew <= 5 else ("warn" if skew <= 30 else "crit")
                items.append(self.item(
                    "Desfase máx entre nodos",
                    f"{skew}s",
                    st
                ))
                if skew > 30:
                    alerts.append(self.alert(
                        "critical",
                        f"Desfase horario entre nodos de {skew}s"
                    ))
                elif skew > 5:
                    alerts.append(self.alert(
                        "warning",
                        f"Desfase horario entre nodos de {skew}s"
                    ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
