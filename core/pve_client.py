from proxmoxer import ProxmoxAPI

class PVEClient:
    def __init__(self, cfg):
        self.api = ProxmoxAPI(
            cfg["host"],
            user=cfg["user"],
            token_name=cfg["token_name"],
            token_value=cfg["token_value"],
            verify_ssl=cfg.get("verify_ssl", False),
            port=cfg.get("port", 8006),
            service="PVE",
        )

    def nodes(self):
        return [e["name"] for e in self.api.cluster.status.get() if e.get("type") == "node"]

    def cluster_status(self):
        return self.api.cluster.status.get()

    def resources(self, rtype=None):
        path = self.api.cluster.resources
        if rtype:
            return path.get(type=rtype)
        return path.get()

    def node_status(self, node):
        return self.api.nodes(node).status.get()

    def node_storage(self, node):
        return self.api.nodes(node).storage.get()

    def node_network(self, node):
        return self.api.nodes(node).network.get()

    def node_tasks(self, node, **params):
        return self.api.nodes(node).tasks.get(**params)

    def node_rrd(self, node, timeframe="hour"):
        return self.api.nodes(node).rrddata.get(timeframe=timeframe)

    def node_sensors(self, node):
        """Devuelve los sensores de hardware del nodo (temperaturas, ventiladores, voltajes)."""
        try:
            return self.api.nodes(node).sensors.get()
        except Exception:
            return {}

    def recent_errors(self, hours=24, limit=200):
        import time
        since = int(time.time()) - hours * 3600
        errors = []
        for node in self.nodes():
            try:
                tasks = self.api.nodes(node).tasks.get(limit=limit)
            except Exception:
                continue
            for t in tasks:
                st = t.get("status")
                start = t.get("starttime") or 0
                if start < since:
                    continue
                if st in (None, "", "OK", "running"):
                    continue
                if isinstance(st, str) and st.upper().startswith("WARNINGS"):
                    continue
                errors.append({
                    "time": start,
                    "node": node,
                    "type": t.get("type"),
                    "vmid": t.get("id"),
                    "user": t.get("user"),
                    "status": st,
                    "upid": t.get("upid"),
                })
        errors.sort(key=lambda x: x["time"], reverse=True)
        return errors
