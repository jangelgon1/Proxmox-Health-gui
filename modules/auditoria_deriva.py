from core.base_module import HealthModule
import json
import os


class AuditoriaDeriva(HealthModule):
    name = "auditoria_deriva"
    category = "Deriva Inventario"

    def __init__(self, pve, pbs, thresholds, state_path=".baseline_inventory.json"):
        super().__init__(pve, pbs, thresholds)
        self.state_path = state_path

    def _load_baseline(self):
        if not os.path.exists(self.state_path):
            return None
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def _save_baseline(self, data):
        try:
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]
            current_ids = sorted(
                f"{v.get('type')}:{v.get('vmid')}" for v in vms
            )

            baseline = self._load_baseline()
            if baseline is None:
                self._save_baseline({"vms": current_ids})
                items.append(self.item("Baseline inventario",
                                       f"Creada ahora con {len(current_ids)} invitados", "ok"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            old_ids = set(baseline.get("vms", []))
            new_ids = set(current_ids)
            added = sorted(new_ids - old_ids)
            removed = sorted(old_ids - new_ids)

            items.append(self.item("Invitados actuales", len(current_ids)))
            items.append(self.item("Añadidos desde baseline", len(added),
                                   "ok" if not added else "warn"))
            items.append(self.item("Eliminados desde baseline", len(removed),
                                   "ok" if not removed else "warn"))

            for x in added[:30]:
                items.append(self.item(f"Nuevo {x}", "apareció desde el último baseline", "warn"))
            for x in removed[:30]:
                items.append(self.item(f"Desaparecido {x}", "ya no existe vs. baseline", "warn"))

            if added:
                alerts.append(self.alert("warning", f"{len(added)} invitados nuevos: {added[:5]}"))
            if removed:
                alerts.append(self.alert("warning", f"{len(removed)} invitados eliminados: {removed[:5]}"))

            # Actualizar baseline
            self._save_baseline({"vms": current_ids})

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
