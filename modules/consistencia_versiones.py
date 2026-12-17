from core.base_module import HealthModule


class ConsistenciaVersiones(HealthModule):
    name = "consistencia_versiones"
    category = "Versiones"

    def collect(self):
        items, alerts = [], []
        try:
            versions = {}
            for node in self.pve.nodes():
                try:
                    st = self.pve.node_status(node)
                    pvever = st.get("pveversion") or st.get("info", {}).get("version") or "?"
                except Exception:
                    pvever = "?"
                versions[node] = pvever
                items.append(self.item(f"Versión {node}", pvever))

            unique = set(versions.values())
            consistent = len(unique) <= 1
            items.append(self.item(
                "Consistencia de versiones",
                "OK" if consistent else f"DESAJUSTE: {sorted(unique)}",
                "ok" if consistent else "warn"
            ))
            if not consistent:
                alerts.append(self.alert(
                    "warning",
                    f"Versiones distintas entre nodos: {versions}"
                ))

            # Versión de PBS si está disponible
            try:
                # PBS no expone versión por proxmoxer directamente, se puede usar status
                pbs_info = self.pbs.get("/status") or {}
                pbsver = pbs_info.get("info", {}).get("version") if isinstance(pbs_info, dict) else None
                if pbsver:
                    items.append(self.item("Versión PBS", pbsver))
            except Exception:
                pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
