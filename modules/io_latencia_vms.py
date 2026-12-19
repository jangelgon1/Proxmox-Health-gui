from core.base_module import HealthModule


class IOLatenciaVMs(HealthModule):
    name = "io_latencia_vms"
    category = "Latencia E/S VMs"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [
                r for r in resources
                if r.get("type") in ("qemu", "lxc") and r.get("status") == "running"
            ]

            altos = []
            for v in vms:
                node = v.get("node")
                vmid = v.get("vmid")
                vtype = v.get("type")
                try:
                    if vtype == "qemu":
                        rrd = self.pve.api.nodes(node).qemu(vmid).rrddata.get(timeframe="hour")
                    else:
                        rrd = self.pve.api.nodes(node).lxc(vmid).rrddata.get(timeframe="hour")
                except Exception:
                    continue

                if not rrd:
                    continue

                max_some = 0.0
                max_full = 0.0
                for p in rrd:
                    for key, target in (
                        ("pressureiosome", "some"),
                        ("pressureiofull", "full"),
                    ):
                        val = p.get(key)
                        if val is None:
                            continue
                        try:
                            fval = float(val)
                        except (TypeError, ValueError):
                            continue
                        if fval < 0:
                            continue
                        # PVE ya devuelve porcentaje (0..100); descartamos >100 por seguridad
                        if fval > 100.0:
                            continue
                        if target == "some" and fval > max_some:
                            max_some = fval
                        if target == "full" and fval > max_full:
                            max_full = fval

                # Umbral razonable: PSI IO some >= 10% sostenido en la última hora
                if max_some >= 10.0:
                    altos.append({
                        "vmid": vmid,
                        "name": v.get("name", ""),
                        "type": vtype,
                        "node": node,
                        "some_pct": round(max_some, 2),
                        "full_pct": round(max_full, 2),
                    })

            items.append(self.item("Invitados analizados", len(vms)))
            items.append(self.item(
                "Invitados con PSI IO >=10%",
                len(altos),
                "ok" if not altos else "warn"
            ))

            for x in sorted(altos, key=lambda z: z["some_pct"], reverse=True)[:30]:
                items.append(self.item(
                    f"{x['type']} {x['vmid']} · {x['name']}",
                    f"nodo {x['node']} | PSI IO some {x['some_pct']}% | full {x['full_pct']}%",
                    "warn"
                ))
                alerts.append(self.alert(
                    "warning",
                    f"{x['type']} {x['vmid']} ({x['name']}) PSI IO {x['some_pct']}%"
                ))

            if len(altos) > 30:
                items.append(self.item(
                    "… y más",
                    f"{len(altos) - 30} invitados adicionales con PSI IO alto",
                    "warn"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
