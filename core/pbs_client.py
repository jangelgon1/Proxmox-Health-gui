import requests

class PBSClient:
    def __init__(self, cfg):
        self.base = f"https://{cfg['host']}:{cfg.get('port', 8007)}/api2/json"
        self.verify = cfg.get("verify_ssl", False)
        secret = f"{cfg['user']}!{cfg['token_name']}:{cfg['token_value']}"
        self.headers = {"Authorization": f"PBSAPIToken={secret}"}

    def get(self, path):
        url = f"{self.base}/{path.lstrip('/')}"
        r = requests.get(url, headers=self.headers, verify=self.verify, timeout=15)
        r.raise_for_status()
        return r.json().get("data")

    def datastore_usage(self):
        return self.get("status/datastore-usage") or []

    def datastore_groups(self, store):
        return self.get(f"admin/datastore/{store}/groups") or []

    def datastore_snapshots(self, store):
        return self.get(f"admin/datastore/{store}/snapshots") or []

    def tasks(self, store):
        return self.get(f"nodes/localhost/tasks?store={store}") or []

    def recent_errors(self, hours=24):
        import time
        since = int(time.time()) - hours * 3600
        errors = []
        try:
            tasks = self.get("nodes/localhost/tasks") or []
        except Exception:
            return errors
        for t in tasks:
            st = t.get("status")
            start = t.get("starttime") or 0
            if start < since:
                continue
            if st in (None, "", "OK", "running"):
                continue
            errors.append({
                "time": start,
                "node": "pbs",
                "type": t.get("worker_type") or t.get("type"),
                "vmid": t.get("worker_id"),
                "user": t.get("user"),
                "status": st,
                "upid": t.get("upid"),
            })
        errors.sort(key=lambda x: x["time"], reverse=True)
        return errors
