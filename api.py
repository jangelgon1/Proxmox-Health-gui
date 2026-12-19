from datetime import datetime, timezone
from core.pve_client import PVEClient
from core.pbs_client import PBSClient
from core.alert_engine import AlertEngine
from core.registry import MODULES
from core.version import APP_VERSION   # o define la constante aquí mismo

THEME_MAP = {
    "Resumen y Salud": "Resumen y Salud",
    "Inventario": "Inventario y Recursos",
    "Inventario VMs": "Inventario y Recursos",
    "Máquinas Arrancadas": "Inventario y Recursos",
    "Salud LXC": "Inventario y Recursos",
    "Pools / Tags": "Inventario y Recursos",
    "Versiones": "Inventario y Recursos",

    "Almacenamiento": "Almacenamiento y ZFS",
    "ZFS ARC": "Almacenamiento y ZFS",
    "Snapshots Obsoletos": "Almacenamiento y ZFS",
    "Proyección Capacidad": "Almacenamiento y ZFS",
    "SMART Discos": "Almacenamiento y ZFS",
    "Derechosizing": "Almacenamiento y ZFS",
    "Salud Ceph": "Almacenamiento y ZFS",

    "Red y DRS": "Red y Conectividad",
    "Latencia Malla": "Red y Conectividad",
    "Latencia Corosync": "Red y Conectividad",
    "Corosync Quórum": "Red y Conectividad",
    "Duplicados IP": "Red y Conectividad",
    "Firewall Clúster": "Red y Conectividad",
    "Aislamiento Red": "Red y Conectividad",
    "Estado SDN": "Red y Conectividad",

    "Capacidad y Rendimiento": "Rendimiento y Presión",
    "Presión PSI": "Rendimiento y Presión",
    "Latencia E/S VMs": "Rendimiento y Presión",
    "Tendencias Capacidad": "Rendimiento y Presión",
    "Consumo Energético": "Rendimiento y Presión",

    "Seguridad y Cumplimiento": "Seguridad y Auditoría",
    "Caducidad Certs": "Seguridad y Auditoría",
    "Auditoría SSH": "Seguridad y Auditoría",
    "Auditoría Cambios": "Seguridad y Auditoría",
    "Reloj / NTP": "Seguridad y Auditoría",
    "Deriva Inventario": "Seguridad y Auditoría",

    "Operaciones y Backup": "Operaciones y Backup",
    "PBS Mantenimiento": "Operaciones y Backup",
    "Replicación": "Operaciones y Backup",
    "Tareas Programadas": "Operaciones y Backup",
    "VMs sin Backup": "Operaciones y Backup",
    "Consola de Eventos": "Operaciones y Backup",
    "Migraciones": "Operaciones y Backup",
    "Tiempo Arranque": "Operaciones y Backup",
    "Cobertura Backups": "Operaciones y Backup",
    "Locks Invitados": "Operaciones y Backup",
    "Deduplicación PBS": "Operaciones y Backup",
    "Sync Jobs PBS": "Operaciones y Backup",
    "Updates PBS": "Operaciones y Backup",

    "Fencing / Watchdog": "Alta Disponibilidad y Servicios",
    "HA Detalle": "Alta Disponibilidad y Servicios",
    "Salud Servicios": "Alta Disponibilidad y Servicios",
    "Estado UPS": "Alta Disponibilidad y Servicios",
}

THEME_ORDER = [
    "Resumen y Salud",
    "Inventario y Recursos",
    "Almacenamiento y ZFS",
    "Red y Conectividad",
    "Rendimiento y Presión",
    "Seguridad y Auditoría",
    "Operaciones y Backup",
    "Alta Disponibilidad y Servicios",
]

class Api:
    def __init__(self, config):
        self.config = config
        self.pve = PVEClient(config["pve"])
        self.pbs = PBSClient(config["pbs"])
        self.thresholds = config.get("thresholds", {})
        self.ssh_cfg = config.get("ssh", {})
        self.ups_cfg = config.get("ups", {})
        self.engine = AlertEngine(self.thresholds)

        # Instancia cada módulo pasando pve, pbs, thresholds y ssh_cfg.
        # Los módulos que no usan SSH ignoran el cuarto argumento.
        self.modules = {}
        for mod_cls in MODULES:
            try:
                self.modules[mod_cls.name] = mod_cls(
                    self.pve, self.pbs, self.thresholds,
                    self.ssh_cfg, self.ups_cfg
                )
            except TypeError:
                # Compatibilidad con módulos antiguos que solo aceptan 3 argumentos
                self.modules[mod_cls.name] = mod_cls(
                    self.pve, self.pbs, self.thresholds
                )

    def get_version(self):
        return APP_VERSION

    def get_tabs(self):
        grouped = {t: [] for t in THEME_ORDER}
        for m in self.modules.values():
            theme = THEME_MAP.get(m.category, "Otros")
            grouped.setdefault(theme, []).append({
                "name": m.name,
                "category": m.category,
            })
        return [
            {"theme": theme, "modules": grouped[theme]}
            for theme in THEME_ORDER
            if grouped.get(theme)
        ]

    def get_module(self, name):
        mod = self.modules.get(name)
        if not mod:
            return {
                "ok": False,
                "items": [],
                "alerts": [],
                "error": f"Módulo desconocido: {name}",
            }
        try:
            res = mod.collect()
        except Exception as e:
            res = {"ok": False, "items": [], "alerts": [], "error": str(e)}
        res["timestamp"] = datetime.now(timezone.utc).isoformat()
        return res

    def get_global_alerts(self):
        results = {}
        for name, mod in self.modules.items():
            try:
                results[name] = mod.collect()
            except Exception as e:
                results[name] = {
                    "alerts": [{"level": "critical", "msg": str(e)}]
                }
        return self.engine.summarize(results)
