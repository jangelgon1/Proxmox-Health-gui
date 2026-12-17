from core.base_module import HealthModule


class CorosyncQuorum(HealthModule):
    name = "corosync_quorum"
    category = "Corosync Quórum"

    def collect(self):
        items, alerts = [], []
        try:
            status = self.pve.cluster_status()
            cluster = next((e for e in status if e.get("type") == "cluster"), {})
            nodes = [e for e in status if e.get("type") == "node"]

            quorate = bool(cluster.get("quorate", 0))
            online_nodes = [n for n in nodes if n.get("online")]
            votes = len(online_nodes)
            expected = len(nodes)
            total_votes = votes

            items.append(self.item(
                "Quórum",
                "OK" if quorate else "PERDIDO",
                "ok" if quorate else "crit"
            ))
            if not quorate:
                alerts.append(self.alert("critical", "Clúster sin quórum"))

            items.append(self.item(
                "Votos",
                f"{votes}/{expected} (total {total_votes})",
                "ok" if votes >= expected else "warn"
            ))

            for n in nodes:
                name = n.get("name")
                online = bool(n.get("online"))
                items.append(self.item(
                    f"Nodo {name}",
                    "online" if online else "offline",
                    "ok" if online else "crit"
                ))
                if not online:
                    alerts.append(self.alert("critical", f"Nodo {name} offline"))

            # Latencia ring si está expuesta en RRD del nodo
            for node in self.pve.nodes():
                try:
                    rrd = self.pve.node_rrd(node, "hour")
                    if rrd:
                        last = rrd[-1]
                        # Campos típicos de corosync en RRD si existen
                        ring_lat = last.get("corosync_ring_latency")
                        if ring_lat is not None:
                            items.append(self.item(
                                f"Latencia ring {node}",
                                f"{ring_lat} ms",
                                "ok" if float(ring_lat) < 50 else "warn"
                            ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
