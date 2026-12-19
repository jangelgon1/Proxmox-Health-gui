from core.base_module import HealthModule


class AislamientoRedInvitados(HealthModule):
    name = "aislamiento_red_invitados"
    category = "Aislamiento Red"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc") and r.get("status") == "running"]

            sin_firewall = []
            sin_vlan = []
            for v in vms:
                node = v.get("node")
                vmid = v.get("vmid")
                vtype = v.get("type")
                name = v.get("name", "")
                try:
                    cfg = self.pve.api.nodes(node).qemu(vmid).config.get() if vtype == "qemu" \
                        else self.pve.api.nodes(node).lxc(vmid).config.get()
                except Exception:
                    cfg = {}

                # Comprobar firewall
                fw = str(cfg.get("firewall", "0"))
                if fw != "1":
                    sin_firewall.append((vmid, name, node, vtype))

                # Comprobar VLAN en alguna interfaz
                has_vlan = False
                for key, val in cfg.items():
                    if key.startswith("net") and isinstance(val, str) and "tag=" in val:
                        has_vlan = True
                        break
                if not has_vlan:
                    sin_vlan.append((vmid, name, node, vtype))

            items.append(self.item("Invitados en ejecución", len(vms)))
            items.append(self.item("Invitados sin firewall activo", len(sin_firewall),
                                   "ok" if not sin_firewall else "warn"))
            items.append(self.item("Invitados sin VLAN asignada", len(sin_vlan),
                                   "ok" if not sin_vlan else "ok"))

            for x in sin_firewall[:30]:
                items.append(self.item(
                    f"Sin firewall {x[3]} {x[0]} · {x[1]}",
                    f"nodo {x[2]}",
                    "warn"
                ))

            if sin_firewall:
                alerts.append(self.alert(
                    "warning",
                    f"{len(sin_firewall)} invitados sin firewall activo a nivel de invitado"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
