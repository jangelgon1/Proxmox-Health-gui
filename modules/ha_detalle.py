from core.base_module import HealthModule


class HADetalle(HealthModule):
    name = "ha_detalle"
    category = "HA Detalle"

    def collect(self):
        items, alerts = [], []
        try:
            try:
                status = self.pve.api.cluster.ha.status.current.get()
            except Exception:
                status = []

            if not isinstance(status, list):
                status = []

            # Mapa de configuración de recursos HA (nodo preferido, grupo, etc.)
            res_map = {}
            try:
                resources_cfg = self.pve.api.cluster.ha.resources.get()
                for r in resources_cfg:
                    sid = r.get("sid")
                    if sid:
                        res_map[sid] = r
            except Exception:
                pass

            items.append(self.item("Recursos HA totales", len(status)))

            error_count = 0
            for r in status:
                sid = r.get("sid") or r.get("id") or "?"
                state = r.get("state") or r.get("status") or "?"
                node = r.get("node") or r.get("current_node") or "?"

                cfg = res_map.get(sid, {})
                target = cfg.get("node") or r.get("target") or "cualquiera"
                group = cfg.get("group") or "—"

                st = "ok"
                # Los servicios internos de HA (quorum/master/fencing/lrm) no son invitados
                is_internal = sid in ("quorum", "master", "fencing") or sid.startswith("lrm:")

                if not is_internal and state in ("error", "stopped", "ignored"):
                    st = "crit" if state == "error" else "warn"
                    error_count += 1
                    alerts.append(self.alert(
                        "critical" if state == "error" else "warning",
                        f"HA recurso {sid} estado {state} (nodo {node} → target {target})"
                    ))

                if is_internal:
                    items.append(self.item(
                        f"HA interno · {sid}",
                        f"{state} | nodo {node}",
                        "ok"
                    ))
                else:
                    items.append(self.item(
                        f"HA {sid}",
                        f"estado {state} | nodo {node} | target {target} | grupo {group}",
                        st
                    ))

            items.append(self.item(
                "Recursos HA con problemas", error_count,
                "ok" if error_count == 0 else "crit"
            ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
