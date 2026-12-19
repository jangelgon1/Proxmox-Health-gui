from core.base_module import HealthModule


class PBSUpdates(HealthModule):
    name = "pbs_updates"
    category = "Updates PBS"

    def collect(self):
        items, alerts = [], []
        try:
            # Intentar leer actualizaciones vía API de PBS
            try:
                updates = self.pbs.get("nodes/localhost/apt/update") or []
            except Exception:
                updates = []

            if not updates:
                items.append(self.item("Updates PBS", "0 pendientes (o sin datos)", "ok"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            n = len(updates)
            st = "ok" if n == 0 else "warn"
            items.append(self.item("Actualizaciones pendientes PBS", n, st))
            if n > 0:
                alerts.append(self.alert(
                    "warning",
                    f"PBS tiene {n} actualizaciones pendientes"
                ))

            for u in updates[:30]:
                pkg = u.get("package", "?")
                old_v = u.get("old-version", "?")
                new_v = u.get("version", "?")
                items.append(self.item(
                    f"Update {pkg}",
                    f"{old_v} → {new_v}",
                    "warn"
                ))

            if n > 30:
                items.append(self.item("… y más", f"{n - 30} actualizaciones adicionales", "warn"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
