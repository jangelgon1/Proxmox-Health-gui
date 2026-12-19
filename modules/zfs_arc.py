import os
from core.base_module import HealthModule

try:
    import paramiko
except ImportError:
    paramiko = None


class ZFSARC(HealthModule):
    name = "zfs_arc"
    category = "ZFS ARC"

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
            return stdout.read().decode(errors="ignore").strip()
        finally:
            client.close()

    @staticmethod
    def _parse_arcstats(raw):
        stats = {}
        for line in raw.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[1].isdigit():
                try:
                    stats[parts[0]] = int(parts[2])
                except ValueError:
                    pass
        return stats

    def collect(self):
        items, alerts = [], []
        try:
            status = self.pve.cluster_status()
            nodes = [e for e in status if e.get("type") == "node"]

            for n in nodes:
                name = n.get("name")
                ip = n.get("ip") or name
                try:
                    raw = self._ssh_run(ip, "cat /proc/spl/kstat/zfs/arcstats 2>/dev/null")
                except Exception as e:
                    items.append(self.item(f"ZFS ARC {name}", f"SSH no disponible ({e})", "warn"))
                    continue

                if not raw:
                    items.append(self.item(f"ZFS ARC {name}", "sin /proc/spl/kstat/zfs/arcstats", "ok"))
                    continue

                st = self._parse_arcstats(raw)
                if not st:
                    items.append(self.item(f"ZFS ARC {name}", "formato arcstats no reconocido", "warn"))
                    continue

                size = st.get("size", 0)
                c_max = st.get("c_max", 0)
                hits = st.get("hits", 0)
                misses = st.get("misses", 0)

                size_gb = size / 1e9
                cmax_gb = c_max / 1e9
                pct = round(size / c_max * 100, 1) if c_max else 0
                hit_pct = round(hits / (hits + misses) * 100, 1) if (hits + misses) else 0

                items.append(self.item(
                    f"ARC size {name}",
                    f"{size_gb:.2f} GB de {cmax_gb:.1f} GB ({pct}%)",
                    "ok" if pct < 95 else "warn"
                ))
                st_hit = "ok" if hit_pct >= 80 else ("warn" if hit_pct >= 60 else "crit")
                items.append(self.item(
                    f"ARC hit ratio {name}",
                    f"{hit_pct}% (hits {hits:,} / misses {misses:,})",
                    st_hit
                ))

                if hit_pct < 60:
                    alerts.append(self.alert("warning", f"ARC hit ratio bajo en {name}: {hit_pct}%"))

                # L2 ARC (en tu caso deshabilitada)
                l2_size = st.get("l2_size", 0)
                items.append(self.item(
                    f"L2 ARC {name}",
                    "deshabilitada" if l2_size == 0 else f"{l2_size / 1e9:.2f} GB",
                    "ok"
                ))

                # Presión / ajuste de tamaño
                if c_max and size >= c_max:
                    items.append(self.item(
                        f"ARC lleno {name}",
                        "ARC alcanzó el límite c_max",
                        "warn"
                    ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
