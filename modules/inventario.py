import json
from core.base_module import HealthModule


class Inventario(HealthModule):
    name = "inventario"
    category = "Inventario"

    def _temp_status(self, temp):
        if temp >= 65:
            return "crit"
        if temp >= 55:
            return "warn"
        return "ok"

    @staticmethod
    def _parse_sensors_json(raw):
        """
        Convierte la salida de `sensors -j` en una lista de (nombre, temp_c).
        El JSON de lm-sensors tiene la forma:
        {
          "coretemp-isa-0000": {
            "Adapter": "ISA adapter",
            "Package id 0": {"temp1_input": 47.0},
            "Core 0": {"temp2_input": 47.0, ...}
          },
          "nvme-pci-0100": {
            "Adapter": "PCI adapter",
            "Composite": {"temp1_input": 62.9}
          }
        }
        """
        temps = []
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except Exception:
                return temps

        if not isinstance(raw, dict):
            return temps

        for chip, entries in raw.items():
            if not isinstance(entries, dict):
                continue
            chip_short = chip.split("-isa")[0].split("-pci")[0].split("-acpi")[0]
            for label, fields in entries.items():
                if not isinstance(fields, dict):
                    continue
                for key, val in fields.items():
                    if not key.endswith("_input"):
                        continue
                    if not ("temp" in key or "Temp" in key):
                        continue
                    if isinstance(val, (int, float)):
                        temps.append((f"{chip_short}/{label}", float(val)))
        return temps

    def collect(self):
        items, alerts = [], []
        try:
            version = self.pve.api.version.get()
            nodes = self.pve.cluster_status()
            node_list = [n for n in nodes if n.get("type") == "node"]

            items.append(self.item("Versión PVE", f"{version.get('version')} ({version.get('release')})"))
            items.append(self.item("Nodos en clúster", len(node_list)))

            for n in node_list:
                name = n.get("name")
                st = self.pve.node_status(name)

                pvever = st.get("pveversion") or st.get("info", {}).get("version") or "?"
                uptime = int(float(st.get("uptime") or 0))
                items.append(self.item(
                    f"Nodo {name}",
                    f"PVE {pvever} | uptime {uptime // 3600}h"
                ))

                # Temperaturas inyectadas por PVE-mods
                raw_sensors = (
                    st.get("PveMod_JsonSensorInfo")
                    or st.get("sensorsOutput")
                    or st.get("pve_mod_sensors")
                )

                temps = self._parse_sensors_json(raw_sensors) if raw_sensors else []

                if not temps:
                    items.append(self.item(
                        f"Temperaturas {name}",
                        "no disponibles (verifica PVE-mods y lm-sensors)",
                        "warn"
                    ))
                    alerts.append(self.alert(
                        "warning",
                        f"Nodo {name}: sin lecturas de sensores (PVE-mods no devuelve datos)"
                    ))
                else:
                    max_name, max_temp = max(temps, key=lambda x: x[1])
                    st_max = self._temp_status(max_temp)
                    items.append(self.item(
                        f"Temp máx {name}",
                        f"{max_temp:.1f}°C ({max_name})",
                        st_max
                    ))

                    if st_max == "crit":
                        alerts.append(self.alert(
                            "critical",
                            f"Nodo {name} temperatura crítica: {max_temp:.1f}°C en {max_name}"
                        ))
                    elif st_max == "warn":
                        alerts.append(self.alert(
                            "warning",
                            f"Nodo {name} temperatura elevada: {max_temp:.1f}°C en {max_name}"
                        ))

                    # Resumen de CPU y NVMe (si existen)
                    cpu_temps = [t for n_, t in temps if "coretemp" in n_.lower() or "k10temp" in n_.lower() or "cpu" in n_.lower()]
                    nvme_temps = [t for n_, t in temps if "nvme" in n_.lower()]

                    if cpu_temps:
                        items.append(self.item(
                            f"CPU {name}",
                            f"máx {max(cpu_temps):.1f}°C | mín {min(cpu_temps):.1f}°C",
                            self._temp_status(max(cpu_temps))
                        ))
                    if nvme_temps:
                        items.append(self.item(
                            f"NVMe {name}",
                            f"máx {max(nvme_temps):.1f}°C",
                            self._temp_status(max(nvme_temps))
                        ))

                    # Top 10 sensores individuales
                    for tname, tval in sorted(temps, key=lambda x: x[1], reverse=True)[:10]:
                        items.append(self.item(
                            f"Sensor {name}/{tname}",
                            f"{tval:.1f}°C",
                            self._temp_status(tval)
                        ))

            # Almacenamiento por nodo
            for n in node_list:
                name = n.get("name")
                storages = self.pve.node_storage(name)
                items.append(self.item(
                    f"Storages {name}",
                    ", ".join(s.get("storage", "?") for s in storages[:10])
                ))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
