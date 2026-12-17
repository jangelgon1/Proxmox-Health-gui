class AlertEngine:
    def __init__(self, thresholds):
        self.th = thresholds

    def from_module(self, mod_name, result):
        return result.get("alerts", [])

    def summarize(self, results):
        all_alerts = []
        for mod_name, res in results.items():
            for a in res.get("alerts", []):
                a2 = dict(a)
                a2["module"] = mod_name
                all_alerts.append(a2)
        return all_alerts
