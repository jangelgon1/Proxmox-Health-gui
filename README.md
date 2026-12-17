# Proxmox Health GUI

Aplicación de escritorio multiplataforma (Linux / Windows) para monitorizar el estado de salud de un clúster de **Proxmox VE 9.x** y un servidor **Proxmox Backup Server (PBS)**.

Basada en la filosofía de *VMware-HealthGUI*: sondeo activo de la API REST, agregación de estados y visualización centralizada en un panel con pestañas modulares.

## Características

- **25 módulos de monitorización** agrupados en categorías:
  - Resumen y Salud
  - Inventario (con temperaturas vía PVE-mods)
  - Inventario VMs (agente QEMU, plantillas, snapshots)
  - Máquinas Arrancadas (VMs QEMU y CT LXC separados, uso real de CPU)
  - Almacenamiento (PVE + PBS + ZFS)
  - Red y DRS (`vmbr*`, `bond*`, tráfico RRD)
  - Capacidad y Rendimiento
  - Seguridad y Cumplimiento
  - Operaciones y Backup
  - Consola de Eventos (errores 24h PVE + PBS)
  - Replicación
  - SMART Discos
  - HA Detalle
  - PBS Mantenimiento (GC, Prune, Verify)
  - Corosync Quórum
  - Tendencias de Capacidad
  - Auditoría de Cambios
  - Salud de Servicios
  - Presión PSI
  - Proyección de Capacidad
  - Snapshots Obsoletos
  - ZFS ARC
  - Derechosizing
  - Consistencia de Versiones
  - Deriva de Inventario
- **Sondeo automático** cada 30 segundos.
- **Alertas por umbral** configurables (`storage_warn`, `storage_crit`, `backup_stale_days`).
- **Interfaz maximizada** respetando la barra de título del sistema operativo.
- **Autenticación por API Token** con privilegios mínimos (`PVEAuditor`, `Audit`/`DatastoreAudit`).

## Requisitos

- **Python 3.10+**
- **Linux**: `libxcb-cursor0`, `libxcb-xinerama0` (para el backend Qt)
- **Windows**: WebView2 (incluido en Windows 10/11)
- **Proxmox VE 9.x** accesible por API (puerto 8006)
- **Proxmox Backup Server** accesible por API (puerto 8007)

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/proxmox-health-gui.git
cd proxmox-health-gui
