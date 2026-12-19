from core.base_module import HealthModule


class CoberturaBackups(HealthModule):
    name = "cobertura_backups"
    category = "Cobertura Backups"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]

            # Invitados realmente cubiertos según PVE
            covered = set()
            try:
                info = self.pve.api.cluster.backup_info.get()
                for entry in info:
                    vid = entry.get("vmid") or entry.get("id")
                    if vid is not None:
                        try:
                            covered.add(int(vid))
                        except (TypeError, ValueError):
                            pass
            except Exception:
                # Fallback: leer vmid de los jobs de backup
                try:
                    jobs = self.pve.api.cluster.backup.get()
                    for j in jobs:
                        vmids = j.get("vmid")
                        if isinstance(vmids, str):
                            for x in vmids.split(","):
                                if x.strip().isdigit():
                                    covered.add(int(x.strip()))
                        elif isinstance(vmids, int):
                            covered.add(vmids)
                except Exception:
                    pass

            no_backup = []
            onboot_no_backup = []

            for v in vms:
                vmid = v.get("vmid")
                if vmid in covered:
                    continue
                node = v.get("node")
                vtype = v.get("type")
                onboot = False
                try:
                    if vtype == "qemu":
                        cfg = self.pve.api.nodes(node).qemu(vmid).config.get()
                    else:
                        cfg = self.pve.api.nodes(node).lxc(vmid).config.get()
                    onboot = str(cfg.get("onboot", "0")) == "1"
                except Exception:
                    pass

                entry = {
                    "vmid": vmid,
                    "name": v.get("name", ""),
                    "type": vtype,
                    "node": node,
                    "onboot": onboot,
                }
                no_backup.append(entry)
                if onboot:
                    onboot_no_backup.append(entry)

            items.append(self.item("Invitados totales", len(vms)))
            items.append(self.item("Cubiertos por backup", len(covered),
                                   "ok" if covered else "warn"))
            items.append(self.item("Sin cobertura de backup", len(no_backup),
                                   "ok" if not no_backup else "warn"))
            items.append(self.item("Con onboot=1 y sin backup", len(onboot_no_backup),
                                   "ok" if not onboot_no_backup else "crit"))

            for x in onboot_no_backup[:30]:
                items.append(self.item(
                    f"CRÍTICO onboot {x['type']} {x['vmid']} · {x['name']}",
                    f"nodo {x['node']} — sin backup configurado",
                    "crit"
                ))
                alerts.append(self.alert(
                    "critical",
                    f"{x['type']} {x['vmid']} ({x['name']}) arranca al inicio pero no tiene backup"
                ))

            for x in no_backup[:30]:
                if x["onboot"]:
                    continue
                items.append(self.item(
                    f"{x['type']} {x['vmid']} · {x['name']}",
                    f"nodo {x['node']} — sin backup",
                    "warn"
                ))

            if no_backup and not onboot_no_backup:
                alerts.append(self.alert(
                    "warning",
                    f"{len(no_backup)} invitados sin cobertura de backup"
                ))

            if len(no_backup) > 30:
                items.append(self.item(
                    "… y más",
                    f"{len(no_backup) - 30} invitados adicionales sin backup",
                    "warn"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
