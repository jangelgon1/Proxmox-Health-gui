import socket
from core.base_module import HealthModule


class UPSEstado(HealthModule):
    name = "ups_estado"
    category = "Estado UPS"

    def _read_nut_tcp(self, host, port, ups_name):
        """Lee variables del UPS por el protocolo de texto de NUT (puerto 3493)."""
        vars_out = {}
        with socket.create_connection((host, port), timeout=5) as sock:
            sock.sendall(f"LIST VAR {ups_name}\n".encode())
            data = b""
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                data += chunk
                if b"END LIST VAR" in data:
                    break
        for line in data.decode(errors="ignore").splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0] == "VAR":
                # VAR <ups> <var.name> "<value>"
                name = parts[2]
                val = line.split(parts[2], 1)[1].strip().strip('"')
                vars_out[name] = val
        return vars_out

    def collect(self):
        items, alerts = [], []
        try:
            ups_cfg = self.ups_cfg or {}
            if not ups_cfg or not ups_cfg.get("enabled"):
                items.append(self.item(
                    "UPS",
                    "no configurado (añade el bloque 'ups' en config.yaml para activarlo)",
                    "ok"
                ))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            name = ups_cfg.get("name", "ups")
            host = ups_cfg.get("host", "localhost")
            port = int(ups_cfg.get("port", 3493))
            warn_batt = float(ups_cfg.get("warn_battery", 50))
            crit_batt = float(ups_cfg.get("crit_battery", 20))
            warn_runtime_min = float(ups_cfg.get("warn_runtime_min", 10))

            try:
                vars_ups = self._read_nut_tcp(host, port, name)
            except Exception as e:
                items.append(self.item("UPS", f"sin conexión NUT en {host}:{port} ({e})", "warn"))
                alerts.append(self.alert("warning", f"No se pudo consultar el UPS '{name}' en {host}:{port}"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            if not vars_ups:
                items.append(self.item("UPS", "NUT respondió vacío", "warn"))
                return {"ok": True, "items": items, "alerts": alerts, "error": None}

            status = vars_ups.get("ups.status", "?")
            battery_charge = vars_ups.get("battery.charge")
            runtime = vars_ups.get("battery.runtime")
            load = vars_ups.get("ups.load")
            voltage = vars_ups.get("input.voltage")
            temp = vars_ups.get("ups.temperature")

            # Estado OL / OB / LB
            tokens = status.split()
            on_battery = "OB" in tokens
            low_battery = "LB" in tokens
            online = "OL" in tokens

            if low_battery:
                st_status = "crit"
                alerts.append(self.alert("critical", f"UPS {name} en batería baja ({status})"))
            elif on_battery:
                st_status = "warn"
                alerts.append(self.alert("warning", f"UPS {name} alimentando desde batería ({status})"))
            else:
                st_status = "ok"

            items.append(self.item("UPS status", status, st_status))

            if battery_charge is not None:
                try:
                    bc = float(battery_charge)
                except ValueError:
                    bc = None
                if bc is not None:
                    st_bc = "ok"
                    if bc <= crit_batt:
                        st_bc = "crit"
                        alerts.append(self.alert("critical", f"Batería UPS {bc:.0f}% (crítico)"))
                    elif bc <= warn_batt:
                        st_bc = "warn"
                        alerts.append(self.alert("warning", f"Batería UPS {bc:.0f}% (baja)"))
                    items.append(self.item("Batería UPS", f"{bc:.0f}%", st_bc))

            if runtime is not None:
                try:
                    rt_min = float(runtime) / 60.0
                except ValueError:
                    rt_min = None
                if rt_min is not None:
                    st_rt = "ok" if rt_min >= warn_runtime_min else "warn"
                    items.append(self.item("Autonomía UPS", f"{rt_min:.1f} min", st_rt))
                    if st_rt == "warn":
                        alerts.append(self.alert("warning", f"Autonomía UPS baja: {rt_min:.1f} min"))

            if load is not None:
                items.append(self.item("Carga UPS", f"{load}%"))
            if voltage is not None:
                items.append(self.item("Voltaje entrada", f"{voltage} V"))
            if temp is not None:
                items.append(self.item("Temperatura UPS", f"{temp} °C"))

            # Datos extra útiles si existen
            for k_label, k_var in (
                ("Fabricante", "ups.mfr"),
                ("Modelo", "ups.model"),
                ("Serial", "ups.serial"),
            ):
                if vars_ups.get(k_var):
                    items.append(self.item(k_label, vars_ups[k_var]))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
