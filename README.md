# Proxmox Health GUI

Aplicación de escritorio y servidor web ligero para monitorizar el estado de salud de un clúster de **Proxmox VE 9.x** y un servidor **Proxmox Backup Server (PBS)**.

Inspirada en la filosofía de *VMware-HealthGUI*: sondeo activo de la API REST, agregación de estados, alertas por umbral y visualización centralizada con un **menú lateral por temas** y módulos independientes.

## Características principales

- **Doble modo de ejecución** con el mismo backend y la misma interfaz:
  - **Modo escritorio**: ventana nativa con PyWebView + Qt/WebView2 (`python main.py`).
  - **Modo web**: servidor FastAPI accesible desde navegador (`python web_server.py`), con protección opcional por **API Key** (`X-API-Key`).
- **50+ módulos de monitorización** agrupados en **8 temas** desplegables en un menú lateral acordeón:
  - **Resumen y Salud**: quórum, nodos online, VMs en ejecución, alertas globales.
  - **Inventario y Recursos**: versión PVE, nodos, uptime, temperaturas (PVE-mods), storages, inventario de VMs/CT, plantillas, agente QEMU, máquinas arrancadas (VMs y CT separados), salud LXC, pools/tags, consistencia de versiones.
  - **Almacenamiento y ZFS**: uso por storage, ZFS pools, PBS datastores, SMART detallado, ZFS ARC, snapshots obsoletos, proyección de capacidad, derechosizing, salud Ceph (si aplica).
  - **Red y Conectividad**: bridges, bonds, VLANs, interfaces `vmbr*`/`bond*`, tráfico RRD, latencia malla (ICMP/TCP), latencia Corosync, quórum y votos, duplicados IP, firewall del clúster, aislamiento de red de invitados, estado SDN (si aplica).
  - **Rendimiento y Presión**: CPU, RAM, swap, load, uptime, IO delay, PSI por invitado, PSI de nodo, latencia E/S de VMs/CT, tendencias de capacidad, consumo energético RAPL (W y kWh).
  - **Seguridad y Auditoría**: usuarios, roles, API Tokens, ACL, realms, firewall por nodo, certificados con caducidad, actualizaciones pendientes, repositorios, auditoría SSH, auditoría de cambios, reloj/NTP, deriva de inventario.
  - **Operaciones y Backup**: jobs de backup, backups recientes, tareas fallidas, PBS mantenimiento (GC/Prune/Verify), replicación, tareas programadas, VMs sin backup, cobertura real de backups, locks en invitados, deduplicación PBS, sync jobs PBS, updates PBS, consola de eventos 24h, migraciones, tiempo de arranque.
  - **Alta Disponibilidad y Servicios**: recursos HA detallados, fencing/watchdog, servicios críticos por nodo, estado UPS (NUT, preparado para futuro).
- **Sondeo automático** cada 30 segundos del módulo activo.
- **Alertas por umbral** configurables (`storage_warn`, `storage_crit`, `backup_stale_days`).
- **Ventana maximizada** en modo escritorio respetando la barra de título del sistema.
- **Autenticación por API Token** con privilegios mínimos (`PVEAuditor`, `Audit`/`DatastoreAudit`).
- **Versión centralizada** en `core/version.py`.

## Requisitos

- **Python 3.10+**
- **Linux**: `libxcb-cursor0`, `libxcb-xinerama0` (para el backend Qt)
- **Windows**: WebView2 (incluido en Windows 10/11)
- **Proxmox VE 9.x** accesible por API (puerto 8006)
- **Proxmox Backup Server** accesible por API (puerto 8007)
- **Opcional (módulos SSH)**: `paramiko` y acceso SSH a los nodos
- **Opcional (temperaturas)**: PVE-mods + `lm-sensors` en los nodos
- **Opcional (modo web)**: `fastapi`, `uvicorn[standard]`

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/proxmox-health-gui.git
cd proxmox-health-gui
