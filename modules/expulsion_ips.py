from core.base_module import HealthModule
import re


class DuplicadosIP(HealthModule):
    name = "duplicados_ip"
    category = "Duplicados IP"

    IP_RE = re.compile(r"ip=(\d{1,3}(?:\.\d{1,3}){3})")

    def _get_guest_config(self, node, vmid, vtype):
        try:
            if vtype == "qemu":
                return self.pve.api.nodes(node).qemu(vmid).config.get()
            return self.pve.api.nodes(node).lxc(vmid).config.get()
        except Exception:
            return {}

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [
                r for r in resources
                if r.get("type") in ("qemu", "lxc") and r.get("status") == "running"
            ]

            ip_map = {}
            for v in vms:
                cfg = self._get_guest_config(v["node"], v["vmid"], v["type"])
                for key, val in cfg.items():
                    if not key.startswith("net"):
                        continue
                    if not isinstance(val, str):
                        continue
                    m = self.IP_RE.search(val)
                    if not m:
                        continue
                    ip = m.group(1)
                    ip_map.setdefault(ip, []).append({
                        "vmid": v["vmid"],
                        "name": v.get("name", ""),
                        "type": v["type"],
                        "node": v["node"],
                    })

            dup = {ip: lst for ip, lst in ip_map.items() if len(lst) > 1}
            items.append(self.item("IPs estáticas analizadas", len(ip_map)))
            items.append(self.item("IPs duplicadas", len(dup),
                                   "ok" if not dup else "crit"))

            for ip, lst in dup.items():
                resumen = ", ".join(
                    f"{x['type']}:{x['vmid']}@{x['node']}" for x in lst
                )
                items.append(self.item(f"Duplicada {ip}", resumen, "crit"))
                alerts.append(self.alert(
                    "critical",
                    f"IP {ip} duplicada en: {resumen}"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
