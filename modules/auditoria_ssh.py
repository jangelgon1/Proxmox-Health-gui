import os
import base64
import hashlib
from core.base_module import HealthModule

try:
    import paramiko
except ImportError:
    paramiko = None


class AuditoriaSSH(HealthModule):
    name = "auditoria_ssh"
    category = "Auditoría SSH"

    def __init__(self, pve, pbs, thresholds, ssh_cfg=None):
        super().__init__(pve, pbs, thresholds)
        self.ssh_cfg = ssh_cfg or {}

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
            _, stdout, _ = client.exec_command(cmd, timeout=10)
            return stdout.read().decode(errors="ignore")
        finally:
            client.close()

    def collect(self):
        items, alerts = [], []
        try:
            status = self.pve.cluster_status()
            nodes = [e for e in status if e.get("type") == "node"]
            node_ips = {n.get("name"): n.get("ip") for n in nodes if n.get("ip")}

            total_keys = 0
            root_logins = 0

            for name, ip in node_ips.items():
                try:
                    out = self._ssh_run(
                        ip,
                        "cat /root/.ssh/authorized_keys 2>/dev/null | grep -c '^ssh-' ; "
                        "grep -E '^(PermitRootLogin|PasswordAuthentication)' /etc/ssh/sshd_config 2>/dev/null || true; "
                        "wc -l /etc/ssh/ssh_known_hosts /root/.ssh/known_hosts 2>/dev/null || true"
                    )
                except Exception as e:
                    items.append(self.item(
                        f"SSH {name}",
                        f"SSH no disponible ({e})",
                        "warn"
                    ))
                    continue

                lines = out.splitlines()
                try:
                    nkeys = int(lines[0]) if lines and lines[0].isdigit() else 0
                except Exception:
                    nkeys = 0
                total_keys += nkeys

                permit_root = None
                pwd_auth = None
                known = []
                for l in lines[1:]:
                    if l.startswith("PermitRootLogin"):
                        permit_root = l.split()[-1]
                    elif l.startswith("PasswordAuthentication"):
                        pwd_auth = l.split()[-1]
                    else:
                        known.append(l.strip())

                if permit_root == "yes":
                    root_logins += 1
                    alerts.append(self.alert(
                        "warning",
                        f"Nodo {name}: PermitRootLogin=yes activo"
                    ))
                if pwd_auth == "yes":
                    alerts.append(self.alert(
                        "warning",
                        f"Nodo {name}: PasswordAuthentication=yes activo"
                    ))

                items.append(self.item(
                    f"Claves root {name}",
                    f"{nkeys} claves en authorized_keys",
                    "ok" if nkeys > 0 else "warn"
                ))
                items.append(self.item(
                    f"SSH config {name}",
                    f"PermitRootLogin={permit_root or '?'} | PasswordAuthentication={pwd_auth or '?'}",
                    "warn" if (permit_root == "yes" or pwd_auth == "yes") else "ok"
                ))

                # Entradas de known_hosts (posible contaminación)
                if known:
                    items.append(self.item(
                        f"known_hosts {name}",
                        " | ".join(k[:80] for k in known[:3]),
                        "ok"
                    ))

            items.append(self.item("Claves root totales", total_keys))
            items.append(self.item("Nodos con PermitRootLogin=yes", root_logins,
                                   "ok" if root_logins == 0 else "warn"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
