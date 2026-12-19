from core.base_module import HealthModule
from collections import Counter


class PoolsTags(HealthModule):
    name = "pools_tags"
    category = "Pools / Tags"

    def collect(self):
        items, alerts = [], []
        try:
            resources = self.pve.resources()
            vms = [r for r in resources if r.get("type") in ("qemu", "lxc")]

            pools = Counter()
            tags = Counter()
            sin_pool = 0
            sin_tags = 0

            for v in vms:
                pool = v.get("pool") or ""
                if pool:
                    pools[pool] += 1
                else:
                    sin_pool += 1

                tag_str = v.get("tags") or ""
                if isinstance(tag_str, str) and tag_str:
                    for t in tag_str.split(";"):
                        if t.strip():
                            tags[t.strip()] += 1
                else:
                    sin_tags += 1

            items.append(self.item("Invitados totales", len(vms)))
            items.append(self.item("Sin pool asignado", sin_pool,
                                   "ok" if sin_pool == 0 else "warn"))
            items.append(self.item("Sin tags", sin_tags,
                                   "ok" if sin_tags == 0 else "warn"))

            for pool, cnt in pools.most_common():
                items.append(self.item(f"Pool {pool}", cnt))

            for tag, cnt in tags.most_common(30):
                items.append(self.item(f"Tag {tag}", cnt))

            if sin_pool > 0:
                alerts.append(self.alert(
                    "warning",
                    f"{sin_pool} invitados sin pool asignado"
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
