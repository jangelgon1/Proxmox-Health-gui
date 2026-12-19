from core.base_module import HealthModule


class HAFencing(HealthModule):
    name = "ha_fencing"
    category = "Fencing / Watchdog"

    def collect(self):
        items, alerts = [], []
        try:
            try:
                status = self.pve.api.cluster.ha.status.current.get()
            except Exception as e:
                return {"ok": False, "items": [], "alerts": [], "error": str(e)}

            if not isinstance(status, list):
                return {"ok": True, "items": [self.item("HA status", "formato inesperado", "warn")], "alerts": [], "error": None}

            fencing = None
            master = None
            quorum = None
            lrms = []

            for s in status:
                sid = s.get("sid") or s.get("id") or ""
                state = s.get("state") or s.get("status") or "?"
                node = s.get("node") or s.get("current_node") or "?"

                if sid == "fencing":
                    fencing = (state, node)
                elif sid == "master":
                    master = (state, node)
                elif sid == "quorum":
                    quorum = (state, node)
                elif sid.startswith("lrm:"):
                    lrms.append((node, state))

            # Quorum
            if quorum:
                st = "ok" if "OK" in quorum[0].upper() else "crit"
                items.append(self.item("HA Quorum", quorum[0], st))
                if st == "crit":
                    alerts.append(self.alert("critical", f"HA quorum en estado {quorum[0]}"))
            else:
                items.append(self.item("HA Quorum", "no presente", "warn"))

            # Master
            if master:
                st = "ok" if "active" in master[0].lower() else "warn"
                items.append(self.item("HA Master", f"{master[0]} | nodo {master[1]}", st))
            else:
                items.append(self.item("HA Master", "no presente", "warn"))

            # Fencing / Watchdog
            if fencing:
                state_f, node_f = fencing
                armed = "armed" in state_f.lower()
                st = "ok" if armed else "crit"
                items.append(self.item(
                    "HA Fencing",
                    f"{state_f} | nodo {node_f}",
                    st
                ))
                if not armed:
                    alerts.append(self.alert(
                        "critical",
                        f"HA fencing no armado en {node_f}: {state_f}"
                    ))
            else:
                items.append(self.item("HA Fencing", "no presente", "warn"))

            # LRM por nodo
            items.append(self.item("LRM detectados", len(lrms)))
            for node, state in lrms:
                st = "ok" if ("idle" in state.lower() or "active" in state.lower()) else "warn"
                items.append(self.item(
                    f"LRM {node}",
                    state,
                    st
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
