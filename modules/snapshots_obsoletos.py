from core.base_module import HealthModule
import time


class SnapshotsObsoletos(HealthModule):
    name = "snapshots_obsoletos"
    category = "Snapshots Obsoletos"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]

            now = time.time()
            total_stale_30 = 0
            total_stale_90 = 0
            chains_gt5 = 0

            for v in vms:
                node = v.get("node")
                vmid = v.get("vmid")
                vtype = v.get("type")
                name = v.get("name", "")
                try:
                    if vtype == "qemu":
                        snaps = self.pve.api.nodes(node).qemu(vmid).snapshot.get()
                    else:
                        snaps = self.pve.api.nodes(node).lxc(vmid).snapshot.get()
                except Exception:
                    continue

                # Excluir el "current"
                snaps = [s for s in snaps if s.get("name") != "current"]
                if not snaps:
                    continue

                if len(snaps) > 5:
                    chains_gt5 += 1
                    items.append(self.item(
                        f"Cadena >5 snapshots {vtype} {vmid} ({name})",
                        f"{len(snaps)} snapshots en {node}",
                        "warn"
                    ))

                for s in snaps:
                    st_time = s.get("snaptime")
                    if not st_time:
                        continue
                    age_days = (now - int(st_time)) / 86400.0
                    if age_days > 90:
                        total_stale_90 += 1
                        items.append(self.item(
                            f"Snapshot >90d {vtype} {vmid} ({s.get('name')})",
                            f"{age_days:.0f} días en {node}",
                            "crit"
                        ))
                    elif age_days > 30:
                        total_stale_30 += 1
                        items.append(self.item(
                            f"Snapshot >30d {vtype} {vmid} ({s.get('name')})",
                            f"{age_days:.0f} días en {node}",
                            "warn"
                        ))

            items.append(self.item("Snapshots >30d", total_stale_30,
                                   "ok" if total_stale_30 == 0 else "warn"))
            items.append(self.item("Snapshots >90d", total_stale_90,
                                   "ok" if total_stale_90 == 0 else "crit"))
            items.append(self.item("Cadenas >5 snapshots", chains_gt5,
                                   "ok" if chains_gt5 == 0 else "warn"))

            if total_stale_90 > 0:
                alerts.append(self.alert("critical", f"{total_stale_90} snapshots con >90 días"))
            if total_stale_30 > 0:
                alerts.append(self.alert("warning", f"{total_stale_30} snapshots con >30 días"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
