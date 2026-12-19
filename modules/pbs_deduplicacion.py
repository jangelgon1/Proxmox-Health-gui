from core.base_module import HealthModule


class PBSDeduplicacion(HealthModule):
    name = "pbs_deduplicacion"
    category = "Deduplicación PBS"

    def collect(self):
        items, alerts = [], []
        try:
            usage = self.pbs.datastore_usage()
            for u in usage:
                store = u.get("store", "?")
                try:
                    # La API de PBS expone el estado del último GC por datastore
                    gc = self.pbs.get(f"admin/datastore/{store}/gc-status") or {}
                except Exception:
                    gc = {}

                index_bytes = gc.get("index-data-bytes")
                disk_bytes = gc.get("disk-bytes")

                if index_bytes and disk_bytes and float(disk_bytes) > 0:
                    factor = float(index_bytes) / float(disk_bytes)
                    st = "ok" if factor >= 2.0 else ("warn" if factor >= 1.2 else "warn")
                    items.append(self.item(
                        f"Dedup factor {store}",
                        f"{factor:.2f}x (lógico {float(index_bytes)/1e9:.1f}GB / físico {float(disk_bytes)/1e9:.1f}GB)",
                        st
                    ))
                    if factor < 1.2:
                        alerts.append(self.alert(
                            "warning",
                            f"PBS {store}: factor de deduplicación bajo ({factor:.2f}x)"
                        ))
                else:
                    items.append(self.item(
                        f"Dedup factor {store}",
                        "sin datos de último GC (ejecuta garbage-collection)",
                        "warn"
                    ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
