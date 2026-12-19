import os
import re
from core.base_module import HealthModule

try:
    import paramiko
except ImportError:
    paramiko = None


class LatenciaNodos(HealthModule):
    name = "latencia_nodos"
    category = "Latencia Malla"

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
            node_ips = {n.get("name"): n.get("ip") for n in nodes if n.get("ip")}
            if len(node_ips) < 2:
                items.append(self.item("Malla", "se necesitan al menos 2 nodos con IP", "warn"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            names = list(node_ips.keys())
            lat_max = 0.0

            for i, src in enumerate(names):
                dst = names[(i + 1) % len(names)]
                src_ip = node_ips[src]
                dst_ip = node_ips[dst]

                try:
                    # 1) Intento ICMP forzando la IP de origen
                    out = self._ssh_run(
                        src_ip,
                        f"ping -c 5 -W 2 -I {src_ip} {dst_ip} 2>/dev/null"
                    )
                except Exception as e:
                    items.append(self.item(f"Ping {src}→{dst}", f"SSH no disponible ({e})", "warn"))
                    continue

                m = re.search(
                    r"(?:rtt|round-trip) min/avg/max/(?:mdev|stddev) = "
                    r"([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)",
                    out
                )
                loss_m = re.search(r"(\d+)% packet loss", out)
                loss = int(loss_m.group(1)) if loss_m else 0

                if m and loss < 100:
                    avg = float(m.group(2))
                    maxv = float(m.group(3))
                    st = "ok" if avg < 5 and loss == 0 else ("warn" if avg < 20 and loss < 10 else "crit")
                    items.append(self.item(
                        f"Ping {src}→{dst}",
                        f"avg {avg:.2f}ms | max {maxv:.2f}ms | loss {loss}%",
                        st
                    ))
                    lat_max = max(lat_max, avg)
                    if st == "crit":
                        alerts.append(self.alert("critical", f"Latencia {src}→{dst} {avg:.2f}ms loss {loss}%"))
                    continue

                # 2) Fallback TCP al puerto 8006 (API PVE)
                try:
                    out_tcp = self._ssh_run(
                        src_ip,
                        f"python3 -c \""
                        f"import socket,time;"
                        f"s=socket.socket(); s.settimeout(2);"
                        f"t0=time.time();"
                        f"s.connect(('{dst_ip}',8006));"
                        f"t1=time.time();"
                        f"s.close();"
                        f"print(round((t1-t0)*1000,2))\" 2>/dev/null"
                    ).strip()
                    tcp_ms = float(out_tcp.splitlines()[-1]) if out_tcp else None
                except Exception:
                    tcp_ms = None

                if tcp_ms is not None:
                    st = "ok" if tcp_ms < 15 else ("warn" if tcp_ms < 40 else "crit")
                    items.append(self.item(
                        f"TCP {src}→{dst}",
                        f"{tcp_ms:.2f}ms (ICMP bloqueado por firewall)",
                        st
                    ))
                    lat_max = max(lat_max, tcp_ms)
                    if st == "crit":
                        alerts.append(self.alert("critical", f"Latencia TCP {src}→{dst} {tcp_ms:.2f}ms"))
                else:
                    items.append(self.item(
                        f"Ping/TCP {src}→{dst}",
                        f"ICMP 100% loss y TCP 8006 sin respuesta",
                        "crit"
                    ))
                    alerts.append(self.alert(
                        "critical",
                        f"Sin conectividad entre {src} ({src_ip}) y {dst} ({dst_ip})"
                    ))

            if lat_max > 0:
                items.append(self.item(
                    "Latencia máxima",
                    f"{lat_max:.2f} ms",
                    "ok" if lat_max < 15 else ("warn" if lat_max < 40 else "crit")
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
