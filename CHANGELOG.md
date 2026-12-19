# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

## [1.2.0] - 2026-12-19

### Añadido
- **Modo servidor web** con FastAPI (`web_server.py`) reutilizando el mismo backend y la misma UI.
- Protección opcional por **API Key** (`web.api_key` en `config.yaml` o variable `PHG_API_KEY`, cabecera `X-API-Key`).
- Endpoint público `/api/health` para healthchecks.
- **Nuevos módulos**:
  - Cobertura real de backups por invitado (`cobertura_backups`)
  - Locks activos en invitados (`locks_invitados`)
  - Fencing y watchdog de HA (`ha_fencing`)
  - Deduplicación PBS (`pbs_deduplicacion`)
  - Sync jobs PBS (`pbs_sync_jobs`)
  - Salud Ceph (`ceph_salud`)
  - Estado SDN (`sdn_estado`)
  - Updates PBS (`pbs_updates`)
  - Estado UPS vía NUT (`ups_estado`, preparado para futuro)
- Soporte de shim JS para alternar transparentemente entre PyWebView y FastAPI.
- Paso de API Key por query `?key=...` la primera vez y persistencia en `localStorage`.
- Versión centralizada en `core/version.py`.
- `config.example.yaml` ampliado con bloques `ssh`, `ups` y `web`.

### Corregido
- Eliminada redeclaración de `const isPyWebView` en `ui/app.js`.
- Corregida la detección de entorno para arrancar `initApp()` tanto en PyWebView como en navegador.
- Eliminada línea redundante en `ups_estado.py` (`self.config` inexistente).

## [1.1.0] - 2026-12-18

### Añadido
- **Menú lateral por temas** con acordeón desplegable en lugar de barra horizontal de pestañas.
- Agrupación de módulos en 8 temas.
- Módulos: Reloj/NTP, Firewall Clúster, Duplicados IP, Pools/Tags, Migraciones, Consumo Energético, Latencia Malla, Latencia Corosync, Tiempo Arranque, VMs sin Backup, Auditoría SSH, Latencia E/S VMs, Caducidad Certs, Tareas Programadas, Salud LXC, Aislamiento Red.
- Soporte de `paramiko` y bloque `ssh` en `config.yaml`.
- Lectura real de `/proc/spl/kstat/zfs/arcstats` para ZFS ARC.
- Fuente única de versión y chip de versión en la UI.

### Corregido
- Escala de PSI IO en PVE 9 (`0..100`, no fracción `0..1`).
- Parseo de `corosync-cfgtool -s` para formato knet.
- Fallback TCP en latencia malla cuando ICMP está bloqueado por firewall.
- Ruido de GTK en Linux forzando backend Qt (`webview.start(gui="qt")`).
- `state_path` en `tiempo_arranque.py` y `auditoria_deriva.py`.

## [1.0.0] - 2026-12-17

### Añadido
- Aplicación principal con PyWebView + PySide6 (Linux/Windows).
- 25 módulos iniciales para PVE 9.x y PBS.
- Autenticación por API Token con roles de solo lectura.
- Alertas configurables por umbrales.
- Consola de eventos de error 24h.
- Panel de máquinas arrancadas separado en VMs QEMU y CT LXC.
- Soporte de temperaturas vía PVE-mods.
- Ventana maximizada respetando la barra de título.
