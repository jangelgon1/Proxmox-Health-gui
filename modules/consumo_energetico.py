import os
from core.base_module import HealthModule

try:
    import paramiko
except ImportError:
    paramiko = None


class ConsumoEnergetico(HealthModule):
    name = "consumo_energetico"
    category = "Consumo Energético"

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
            return stdout.read().decode(errors="ignore").strip()
        finally:
            client.close()

    def collect(self):
        items, alerts = [], []
        try:
            status = self.pve.cluster_status()
            nodes = [e for e in status if e.get("type") == "node"]

            for n in nodes:
                name = n.get("name")
                ip = n.get("ip") or name
                try:
                    # Lee dos veces el paquete RAPL con 1 s de diferencia -> potencia media (W)
                    cmd = (
                        "bash -c '"
                        "read_total() { s=0; for f in /sys/class/powercap/intel-rapl:*/energy_uj; do "
                        "[ -r $f ] && s=$((s + $(cat $f))); done; echo $s; }; "
                        "a=$(read_total); sleep 1; b=$(read_total); "
                        "echo $a; echo $b; uptime -p 2>/dev/null || true'"
                    )
                    out = self._ssh_run(ip, cmd)
                except Exception as e:
                    items.append(self.item(f"RAPL {name}", f"SSH no disponible ({e})", "warn"))
                    continue

                lines = [l.strip() for l in out.splitlines() if l.strip()]
                if len(lines) < 2 or not (lines[0].isdigit() and lines[1].isdigit()):
                    items.append(self.item(f"RAPL {name}", "sin /sys/class/powercap/intel-rapl (CPU sin RAPL)", "warn"))
                    continue

                a = int(lines[0])      # microjulios
                b = int(lines[1])
                delta_uj = max(b - a, 0)
                watts = delta_uj / 1e6  # µJ en 1 s -> W

                # Acumulado en kWh desde el arranque
                kwh = b / 1e6 / 3.6e6

                items.append(self.item(
                    f"Potencia {name}",
                    f"{watts:.1f} W",
                    "ok" if watts < 25 else ("warn" if watts < 60 else "crit")
                ))
                items.append(self.item(
                    f"Energía acumulada {name}",
                    f"{kwh:.3f} kWh desde el arranque",
                    "ok"
                ))

                if watts >= 60:
                    alerts.append(self.alert("warning", f"Nodo {name} consume {watts:.1f} W"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
