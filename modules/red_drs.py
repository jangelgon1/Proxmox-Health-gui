import time
from core.base_module import HealthModule


class RedDRS(HealthModule):
    name = "red_drs"
    category = "Red y DRS"

    @staticmethod
    def _fmt_rate(bytes_per_sec):
        if bytes_per_sec >= 1e6:
            return f"{bytes_per_sec / 1e6:.2f} MB/s"
        if bytes_per_sec >= 1e3:
            return f"{bytes_per_sec / 1e3:.1f} KB/s"
        return f"{bytes_per_sec:.0f} B/s"

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                net = self.pve.node_network(node)

                bridges = [n for n in net if n.get("type") == "bridge"]
                bonds = [n for n in net if n.get("type") == "bond"]
                vlans = [n for n in net if n.get("type") == "vlan"]

                items.append(self.item(f"Bridges {node}", len(bridges)))
                items.append(self.item(f"Bonds {node}", len(bonds)))
                items.append(self.item(f"VLANs {node}", len(vlans)))

                # Solo vmbr* y bond*
                for n in net:
                    ntype = n.get("type")
                    if ntype not in ("bridge", "bond"):
                        continue
                    iface = n.get("iface", "")
                    if not (iface.startswith("vmbr") or iface.startswith("bond")):
                        continue
                    active = n.get("active", 0)
                    items.append(self.item(
                        f"Interfaz {node}/{iface}",
                        "UP" if active else "DOWN",
                        "ok" if active else "warn"
                    ))

                # Tráfico total agregado del nodo (RRD)
                try:
                    rrd = self.pve.node_rrd(node, "hour")
                    if rrd:
                        last = rrd[-1]
                        netin = float(last.get("netin") or 0)
                        netout = float(last.get("netout") or 0)
                        items.append(self.item(
                            f"Tráfico total RRD {node}",
                            f"↓ {self._fmt_rate(netin)}  ↑ {self._fmt_rate(netout)}"
                        ))
                except Exception:
                    pass

            # Corosync ring / quórum
            status = self.pve.cluster_status()
            cluster = next((e for e in status if e.get("type") == "cluster"), {})
            ring = cluster.get("ring", {})
            if ring:
                items.append(self.item(
                    "Corosync ring",
                    f"quorum {ring.get('quorate', '?')}",
                    "ok" if ring.get("quorate") else "crit"
                ))

            # Recursos HA
            try:
                ha = self.pve.api.cluster.ha.status.current.get()
                items.append(self.item("Recursos HA", len(ha) if isinstance(ha, list) else "?"))
            except Exception:
                items.append(self.item("HA", "No configurado", "ok"))

            # Firewall del clúster
            try:
                fw = self.pve.api.cluster.firewall.rules.get()
                items.append(self.item("Reglas firewall clúster", len(fw)))
            except Exception:
                pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
