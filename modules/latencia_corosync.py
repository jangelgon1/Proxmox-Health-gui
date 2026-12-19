import os
import re
from core.base_module import HealthModule

try:
    import paramiko
except ImportError:
    paramiko = None


class LatenciaCorosync(HealthModule):
    name = "latencia_corosync"
    category = "Latencia Corosync"

    def _ssh_run(self, host, cmd):
        if paramiko is None:
            raise RuntimeError("paramiko no instalado")
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        kwargs = {
            "hostname": host,
            "username": self.ssh_cfg.get("user", "root"),
            "timeout": self.ssh_cfg.get("timeout", 10),
        }
        if self.ssh_cfg.get("password"):
            kwargs["password"] = self.ssh_cfg["password"]
        elif self.ssh_cfg.get("key_path"):
            kwargs["key_filename"] = os.path.expanduser(self.ssh_cfg["key_path"])
        client.connect(**kwargs)
        try:
            _, stdout, _ = client.exec_command(cmd, timeout=15)
            return stdout.read().decode(errors="ignore")
        finally:
            client.close()

    def collect(self):
        items, alerts = [], []
        try:
            status = self.pve.cluster_status()
            nodes = [e for e in status if e.get("type") == "node"]

            # Mapa nodeid -> (nombre, ip)
            node_by_id = {}
            node_ips = {}
            for n in nodes:
                nodeid = n.get("nodeid")
                name = n.get("name")
                ip = n.get("ip")
                if nodeid is not None:
                    node_by_id[int(nodeid)] = {"name": name, "ip": ip}
                if name and ip:
                    node_ips[name] = ip

            expected_peers = max(len(nodes) - 1, 0)

            for name, ip in node_ips.items():
                try:
                    out_links = self._ssh_run(ip, "corosync-cfgtool -s 2>/dev/null")
                except Exception as e:
                    items.append(self.item(
                        f"Corosync {name}",
                        f"SSH no disponible ({e})",
                        "warn"
                    ))
                    continue

                # Parse LINK ID y el bloque de status
                links = re.findall(
                    r"LINK ID (\d+)\s+(\S+)\s*\n(.*?)(?=\nLINK ID|\Z)",
                    out_links, re.DOTALL
                )
                if not links:
                    items.append(self.item(
                        f"Corosync {name}",
                        "no se pudo parsear corosync-cfgtool -s",
                        "warn"
                    ))
                    continue

                for link_id, transport, block in links:
                    # Líneas tipo: "nodeid: 1: connected" o "nodeid: 2: localhost"
                    peer_lines = re.findall(
                        r"nodeid:\s*(\d+):\s*(\S+)", block
                    )
                    connected_peers = []
                    local_seen = False

                    for nid_str, state in peer_lines:
                        nid = int(nid_str)
                        if state == "localhost":
                            local_seen = True
                            continue
                        if state == "connected":
                            peer_info = node_by_id.get(nid, {})
                            pname = peer_info.get("name", f"nodeid-{nid}")
                            pip = peer_info.get("ip", "?")
                            connected_peers.append(f"{pname} ({pip})")
                        else:
                            # Estado distinto de connected/localhost -> enlace degradado
                            peer_info = node_by_id.get(nid, {})
                            pname = peer_info.get("name", f"nodeid-{nid}")
                            connected_peers.append(f"{pname} [{state}]")

                    st = "ok"
                    if len(connected_peers) < expected_peers:
                        st = "crit"
                        alerts.append(self.alert(
                            "critical",
                            f"Corosync {name} link {link_id} ({transport}) ve "
                            f"{len(connected_peers)}/{expected_peers} peers"
                        ))
                    elif any("[" in p for p in connected_peers):
                        st = "warn"
                        alerts.append(self.alert(
                            "warning",
                            f"Corosync {name} link {link_id} enlace degradado: {connected_peers}"
                        ))

                    detail = (
                        f"transport {transport} | local={'sí' if local_seen else 'no'} | "
                        f"peers {len(connected_peers)}/{expected_peers}: "
                        f"{', '.join(connected_peers) or 'ninguno'}"
                    )
                    items.append(self.item(
                        f"Corosync {name} link {link_id}",
                        detail,
                        st
                    ))

                # Latencia knet si está expuesta
                try:
                    out_lat = self._ssh_run(
                        ip,
                        "corosync-cmapctl 2>/dev/null | "
                        "grep -E 'stats\\.knet\\.node\\.[0-9]+\\.(ping_count|pong_count|latency)' "
                        "| head -40"
                    )
                except Exception:
                    out_lat = ""

                for line in out_lat.splitlines():
                    m = re.search(
                        r"stats\.knet\.node\.(\d+)\.(ping_count|pong_count|latency)\s*=\s*(.+)",
                        line
                    )
                    if not m:
                        continue
                    nid, key, val = m.groups()
                    peer_info = node_by_id.get(int(nid), {})
                    pname = peer_info.get("name", f"nodeid-{nid}")
                    if key == "latency":
                        try:
                            lat = float(val)
                            st_lat = "ok" if lat < 5 else ("warn" if lat < 20 else "crit")
                            items.append(self.item(
                                f"Knet latencia {name} → {pname}",
                                f"{lat:.2f} ms",
                                st_lat
                            ))
                        except ValueError:
                            pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
