from modules.resumen_salud import ResumenSalud
from modules.inventario import Inventario
from modules.inventario_vms import InventarioVMs
from modules.almacenamiento import Almacenamiento
from modules.red_drs import RedDRS
from modules.capacidad_rendimiento import CapacidadRendimiento
from modules.seguridad_cumplimiento import SeguridadCumplimiento
from modules.operaciones_backup import OperacionesBackup
from modules.maquinas_arrancadas import MaquinasArrancadas
from modules.consola_eventos import ConsolaEventos
from modules.replicacion import Replicacion
from modules.smart_discos import SMARTDiscos
from modules.ha_detalle import HADetalle
from modules.pbs_mantenimiento import PBSMantenimiento
from modules.corosync_quorum import CorosyncQuorum
from modules.tendencias_capacidad import TendenciasCapacidad
from modules.auditoria_cambios import AuditoriaCambios
from modules.salud_servicios import SaludServicios
from modules.psi_pressure import PSIPressure
from modules.proyeccion_capacidad import ProyeccionCapacidad
from modules.snapshots_obsoletos import SnapshotsObsoletos
from modules.zfs_arc import ZFSARC
from modules.derechosizing import Derechosizing
from modules.consistencia_versiones import ConsistenciaVersiones
from modules.auditoria_deriva import AuditoriaDeriva
from modules.reloj_y_ntp import RelojNTP
from modules.cluster_firewall import ClusterFirewall
from modules.expulsion_ips import DuplicadosIP
from modules.pools_y_tags import PoolsTags
from modules.migraciones_pendientes import MigracionesPendientes
from modules.consumo_energetico import ConsumoEnergetico
from modules.latencia_nodos import LatenciaNodos
from modules.tiempo_arranque import TiempoArranque
from modules.vms_sin_backup import VMsSinBackup
from modules.auditoria_ssh import AuditoriaSSH
from modules.latencia_corosync import LatenciaCorosync
from modules.io_latencia_vms import IOLatenciaVMs
from modules.caducidad_certificados import CaducidadCertificados
from modules.tareas_programadas import TareasProgramadas
from modules.salud_lxc import SaludLXC
from modules.aislamiento_red_invitados import AislamientoRedInvitados
from modules.cobertura_backups import CoberturaBackups
from modules.locks_invitados import LocksInvitados
from modules.ha_fencing import HAFencing
from modules.pbs_deduplicacion import PBSDeduplicacion
from modules.pbs_sync_jobs import PBSSyncJobs
from modules.ceph_salud import CephSalud
from modules.sdn_estado import SDNEstado
from modules.pbs_updates import PBSUpdates
from modules.ups_estado import UPSEstado

MODULES = [
    ResumenSalud,
    Inventario,
    InventarioVMs,
    MaquinasArrancadas,
    Almacenamiento,
    RedDRS,
    CapacidadRendimiento,
    SeguridadCumplimiento,
    OperacionesBackup,
    ConsolaEventos,
    Replicacion,
    SMARTDiscos,
    HADetalle,
    PBSMantenimiento,
    CorosyncQuorum,
    TendenciasCapacidad,
    AuditoriaCambios,
    SaludServicios,
    PSIPressure,
    ProyeccionCapacidad,
    SnapshotsObsoletos,
    ZFSARC,
    Derechosizing,
    ConsistenciaVersiones,
    AuditoriaDeriva,
    RelojNTP,
    ClusterFirewall,
    DuplicadosIP,
    PoolsTags,
    MigracionesPendientes,
    ConsumoEnergetico,
    LatenciaNodos,
    LatenciaCorosync,
    TiempoArranque,
    VMsSinBackup,
    AuditoriaSSH,
    IOLatenciaVMs,
    CaducidadCertificados,
    TareasProgramadas,
    SaludLXC,
    AislamientoRedInvitados,
    CoberturaBackups,
    LocksInvitados,
    HAFencing,
    PBSDeduplicacion,
    PBSSyncJobs,
    CephSalud,
    SDNEstado,
    PBSUpdates,
    UPSEstado,
]
