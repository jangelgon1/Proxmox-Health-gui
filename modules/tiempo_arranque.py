from core.base_module import HealthModule
import json
import os
import time


class TiempoArranque(HealthModule):
    name = "tiempo_arranque"
    category = "Tiempo Arranque"

    def __init__(self, pve, pbs, thresholds, ssh_cfg=None):
        super().__init__(pve, pbs, thresholds, ssh_cfg)
        self.state_path = ".baseline_startup.json"

    def _load_baseline(self):
        if not os.path.exists(self.state_path):
            return {}
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_baseline(self, data):
        try:
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def collect(self):
        items, alerts = [], []
        try:
            baseline = self._load_baseline()
            now = time.time()
            since = int(now) - 7 * 86400

            # Recolectar tareas de arranque (qmstart / vzstart) recientes con duración
            starts = []
            for node in self.pve.nodes():
                try:
                    tasks = self.pve.api.nodes(node).tasks.get(limit=200)
                except Exception:
                    continue
                for t in tasks:
                    if t.get("type") not in ("qmstart", "vzstart"):
                        continue
                    st_time = int(t.get("starttime") or 0)
                    if st_time < since:
                        continue
                    # Si la tarea tiene 'duration' o endtime
                    dur = t.get("duration")
                    if dur is None and t.get("endtime"):
                        dur = int(t["endtime"]) - st_time
                    if dur is None:
                        continue
                    starts.append({
                        "node": node,
                        "vmid": t.get("id"),
                        "type": t.get("type"),
                        "time": st_time,
                        "duration": int(dur),
                        "status": t.get("status"),
                    })

            # Baseline: duración media por vmid
            new_baseline = dict(baseline)
            items.append(self.item("Arranques analizados (7d)", len(starts)))

            slow = []
            for s in starts:
                key = str(s["vmid"])
                prev = baseline.get(key)
                dur = s["duration"]
                if prev is None:
                    new_baseline[key] = dur
                    continue
                # Umbral: 2x baseline y al menos 10s más
                if dur > prev * 2 and dur > prev + 10:
                    slow.append((s, prev, dur))
                    new_baseline[key] = max(prev, dur)

            items.append(self.item("Arranques lentos vs baseline", len(slow),
                                   "ok" if not slow else "warn"))

            for s, prev, dur in slow[:30]:
                ts = time.strftime("%Y-%m-%d %H:%M", time.gmtime(s["time"]))
                items.append(self.item(
                    f"Lento {s['type']} {s['vmid']} @ {s['node']}",
                    f"{ts} | {dur}s (baseline {prev}s)",
                    "warn"
                ))
                alerts.append(self.alert(
                    "warning",
                    f"{s['type']} {s['vmid']} tardó {dur}s (baseline {prev}s)"
                ))

            self._save_baseline(new_baseline)
            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
