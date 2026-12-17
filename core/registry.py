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
]
