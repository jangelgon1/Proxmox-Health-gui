from core.base_module import HealthModule


class SDNEstado(HealthModule):
    name = "sdn_estado"
    category = "Estado SDN"

    def collect(self):
        items, alerts = [], []
        try:
            # Zonas configuradas
            try:
                zones = self.pve.api.cluster.sdn.zones.get()
            except Exception:
                zones = []

            # VNets configurados
            try:
                vnets = self.pve.api.cluster.sdn.vnets.get()
            except Exception:
                vnets = []

            if not zones and not vnets:
                items.append(self.item("SDN", "no configurado en el clúster", "ok"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            items.append(self.item("Zonas SDN", len(zones)))
            items.append(self.item("VNets SDN", len(vnets)))

            # Estado en vivo por nodo
            for node in self.pve.nodes():
                try:
                    zstatus = self.pve.api.nodes(node).sdn.zones.get()
                except Exception:
                    continue
                for z in zstatus:
                    zname = z.get("zone", "?")
                    status = z.get("status", "?")
                    st = "ok" if status == "available" else ("warn" if status == "pending" else "crit")
                    items.append(self.item(
                        f"SDN {node}/{zname}",
                        f"estado {status}",
                        st
                    ))
                    if st == "crit":
                        alerts.append(self.alert(
                            "critical",
                            f"Zona SDN {zname} en {node} estado {status}"
                        ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
