from core.base_module import HealthModule
import time


class ProyeccionCapacidad(HealthModule):
    name = "proyeccion_capacidad"
    category = "Proyección Capacidad"

    def _linear_projection_days(self, used_points, total):
        """used_points: lista de (timestamp, bytes_usados). Estima días hasta llenar."""
        if len(used_points) < 2 or total <= 0:
            return None
        # Regresión lineal simple sobre los puntos
        n = len(used_points)
        xs = [p[0] for p in used_points]
        ys = [p[1] for p in used_points]
        x_mean = sum(xs) / n
        y_mean = sum(ys) / n
        num = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys))
        den = sum((x - x_mean) ** 2 for x in xs)
        if den == 0:
            return None
        slope = num / den  # bytes por segundo
        if slope <= 0:
            return None
        remaining = total - ys[-1]
        if remaining <= 0:
            return 0
        seconds = remaining / slope
        return seconds / 86400.0

    def collect(self):
        items, alerts = [], []
        try:
            for node in self.pve.nodes():
                # RRD a 7 días para tendencia (si la versión soporta timeframe=week)
                try:
                    rrd = self.pve.node_rrd(node, "week")
                except Exception:
                    try:
                        rrd = self.pve.node_rrd(node, "day")
                    except Exception:
                        rrd = []

                if not rrd:
                    continue

                # Puntos (time, disk_used_bytes) si el RRD los trae
                pts = []
                for p in rrd:
                    t = p.get("time")
                    used = p.get("disk_used")
                    if t is not None and used is not None:
                        pts.append((int(t), float(used)))

                # Buscar storages y estimar proyección con datos actuales
                for s in self.pve.node_storage(node):
                    total = float(s.get("total") or 0)
                    used = float(s.get("used") or 0)
                    if total <= 0:
                        continue
                    pct = round(used / total * 100, 1)
                    st = self.pct_status(pct)

                    days = None
                    if len(pts) >= 3:
                        days = self._linear_projection_days(pts, total)

                    if days is not None:
                        detail = f"{pct}% usado | llenado estimado en {days:.1f} días"
                        if days < 30:
                            alerts.append(self.alert(
                                "critical",
                                f"Storage {node}/{s.get('storage')} se llenará en ~{days:.1f} días"
                            ))
                        elif days < 90:
                            alerts.append(self.alert(
                                "warning",
                                f"Storage {node}/{s.get('storage')} se llenará en ~{days:.1f} días"
                            ))
                    else:
                        detail = f"{pct}% usado | sin tendencia suficiente"

                    items.append(self.item(
                        f"Storage {node}/{s.get('storage')}",
                        detail,
                        st
                    ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
