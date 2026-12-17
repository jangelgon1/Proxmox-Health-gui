# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

## [1.0.0] - 2026-12-17

### Añadido
- Aplicación principal con PyWebView + PySide6 (Linux/Windows).
- 25 módulos de monitorización para PVE 9.x y PBS.
- Autenticación por API Token con roles de solo lectura.
- Alertas configurables por umbrales (`storage_warn`, `storage_crit`, `backup_stale_days`).
- Consola de eventos de error de las últimas 24h (PVE + PBS).
- Panel de máquinas arrancadas separado en VMs QEMU y CT LXC con uso real de CPU.
- Soporte de temperaturas vía PVE-mods en Inventario.
- Cálculo de tráfico total por nodo desde RRD.
- Proyección de llenado de storage, snapshots obsoletos, derechosizing y deriva de inventario.
- Detección de agente QEMU vía `POST /agent/ping` (compatible con OpenWrt).
- Ventana maximizada respetando la barra de título del sistema.

### Corregido
- Autenticación de PBS usando `requests` directo para evitar el bug de rutas de `proxmoxer`.
- Rutas con guion en PBS (`/status/datastore-usage`).
- Filtro de tareas fallidas reales en PVE (ignora `running` y `WARNINGS`).
- Fechas de expiración de certificados formateadas como `YYYY-MM-DD`.
- Servicios críticos evaluados por `state == "running"` sin depender de `active`.
- Quórum y votos calculados a partir de nodos online en `/cluster/status`.
