from core.base_module import HealthModule


class VMsSinBackup(HealthModule):
    name = "vms_sin_backup"
    category = "VMs sin Backup"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]

            # Jobs de backup configurados
            try:
                jobs = self.pve.api.cluster.backup.get()
            except Exception:
                jobs = []

            # Extraer vmid excluidos/incluidos por job
            covered = set()
            for j in jobs:
                # 'vmid' puede ser string "100,101" o int
                vmids = j.get("vmid")
                if isinstance(vmids, str):
                    for x in vmids.split(","):
                        if x.strip().isdigit():
                            covered.add(int(x.strip()))
                elif isinstance(vmids, int):
                    covered.add(vmids)

            sin_backup = []
            for v in vms:
                vmid = v.get("vmid")
                if vmid in covered:
                    continue
                node = v.get("node")
                vtype = v.get("type")
                try:
                    if vtype == "qemu":
                        cfg = self.pve.api.nodes(node).qemu(vmid).config.get()
                    else:
                        cfg = self.pve.api.nodes(node).lxc(vmid).config.get()
                except Exception:
                    cfg = {}

                # Detectar discos con storage local o no cubierto por backup
                local_disks = []
                for k, val in cfg.items():
                    if not isinstance(val, str):
                        continue
                    if not (k.startswith("scsi") or k.startswith("virtio") or k.startswith("ide") or k.startswith("rootfs") or k.startswith("mp")):
                        continue
                    # Ej: "local-lvm:vm-100-disk-0,size=32G"
                    if ":" in val:
                        storage = val.split(":")[0]
                        if storage.startswith("local") and storage != "local-lvm":
                            local_disks.append((k, storage))

                if local_disks:
                    sin_backup.append({
                        "vmid": vmid,
                        "name": v.get("name", ""),
                        "node": node,
                        "type": vtype,
                        "disks": local_disks,
                    })

            items.append(self.item("Invitados totales", len(vms)))
            items.append(self.item("Jobs de backup activos", len(jobs)))
            items.append(self.item("VMs/CT con disco local sin cubrir", len(sin_backup),
                                   "ok" if not sin_backup else "warn"))

            for x in sin_backup[:50]:
                disks_str = ", ".join(f"{k}→{s}" for k, s in x["disks"])
                items.append(self.item(
                    f"{x['type']} {x['vmid']} · {x['name']}",
                    f"nodo {x['node']} | {disks_str}",
                    "warn"
                ))

            if sin_backup:
                alerts.append(self.alert(
                    "warning",
                    f"{len(sin_backup)} invitados con discos locales sin backup configurado"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
