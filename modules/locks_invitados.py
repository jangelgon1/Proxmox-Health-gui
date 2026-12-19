from core.base_module import HealthModule
import time


class LocksInvitados(HealthModule):
    name = "locks_invitados"
    category = "Locks Invitados"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]

            locks = []
            for v in vms:
                node = v.get("node")
                vmid = v.get("vmid")
                vtype = v.get("type")
                lock = v.get("lock")
                if not lock:
                    # A veces 'lock' no viene en /cluster/resources; consultamos config
                    try:
                        if vtype == "qemu":
                            cfg = self.pve.api.nodes(node).qemu(vmid).config.get()
                        else:
                            cfg = self.pve.api.nodes(node).lxc(vmid).config.get()
                        lock = cfg.get("lock")
                    except Exception:
                        lock = None
                if not lock:
                    continue

                # Intentar obtener la tarea actual con el UPID si viene en el lock o en tasks
                upid = None
                start = None
                try:
                    tasks = self.pve.api.nodes(node).tasks.get(limit=50)
                    for t in tasks:
                        if str(t.get("id")) == str(vmid) and t.get("status") == "running":
                            upid = t.get("upid")
                            start = t.get("starttime")
                            break
                except Exception:
                    pass

                age_min = None
                if start:
                    age_min = round((time.time() - float(start)) / 60, 1)

                locks.append({
                    "vmid": vmid,
                    "name": v.get("name", ""),
                    "type": vtype,
                    "node": node,
                    "lock": lock,
                    "age_min": age_min,
                    "upid": upid,
                })

            items.append(self.item("Invitados analizados", len(vms)))
            items.append(self.item("Con lock activo", len(locks),
                                   "ok" if not locks else "warn"))

            for l in locks[:30]:
                age_str = f" | {l['age_min']} min" if l["age_min"] is not None else ""
                items.append(self.item(
                    f"{l['type']} {l['vmid']} · {l['name']}",
                    f"nodo {l['node']} | lock={l['lock']}{age_str}",
                    "warn"
                ))
                if l["age_min"] is not None and l["age_min"] > 60:
                    alerts.append(self.alert(
                        "warning",
                        f"{l['type']} {l['vmid']} ({l['name']}) con lock {l['lock']} desde hace {l['age_min']} min"
                    ))

            if locks:
                alerts.append(self.alert(
                    "warning",
                    f"{len(locks)} invitados con lock activo (posible tarea en curso o lock huérfano)"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
