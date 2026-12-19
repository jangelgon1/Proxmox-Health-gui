from abc import ABC, abstractmethod


class HealthModule(ABC):
    name = "base"
    category = "General"

    def __init__(self, pve, pbs, thresholds, ssh_cfg=None, ups_cfg=None):
        self.pve = pve
        self.pbs = pbs
        self.thresholds = thresholds
        self.ssh_cfg = ssh_cfg or {}
        self.ups_cfg = ups_cfg or {}

    @abstractmethod
    def collect(self) -> dict:
        raise NotImplementedError

    def item(self, label, value, status="ok", detail=""):
        return {
            "label": label,
            "value": str(value),
            "status": status,
            "detail": detail,
        }

    def alert(self, level, msg):
        return {"level": level, "msg": msg}

    def pct_status(self, pct):
        if pct >= self.thresholds.get("storage_crit", 95):
            return "crit"
        if pct >= self.thresholds.get("storage_warn", 85):
            return "warn"
        return "ok"
