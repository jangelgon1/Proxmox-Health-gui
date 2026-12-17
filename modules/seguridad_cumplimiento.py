from core.base_module import HealthModule
from datetime import datetime, timezone
from urllib.parse import quote


class SeguridadCumplimiento(HealthModule):
    name = "seguridad_cumplimiento"
    category = "Seguridad y Cumplimiento"

    def collect(self):
        items, alerts = [], []
        try:
            # Usuarios y roles
            users = self.pve.api.access.users.get()
            roles = self.pve.api.access.roles.get()
            items.append(self.item("Usuarios", len(users)))
            items.append(self.item("Roles", len(roles)))

            # API Tokens activos
            token_count = 0
            for u in users:
                uid = u.get("userid")
                if not uid:
                    continue
                try:
                    uid_enc = quote(uid, safe="")
                    toks = self.pve.api.get(f"/access/users/{uid_enc}/token")
                    token_count += len(toks)
                except Exception:
                    pass
            items.append(self.item("API Tokens", token_count))

            # ACL
            try:
                acl = self.pve.api.access.acl.get()
                items.append(self.item("Entradas ACL", len(acl)))
            except Exception:
                pass

            # Dominios de autenticación
            domains = self.pve.api.access.domains.get()
            items.append(self.item(
                "Realm de autenticación",
                ", ".join(d.get("realm", "?") for d in domains)
            ))

            # Firewall nodo
            for node in self.pve.nodes():
                try:
                    fw = self.pve.api.nodes(node).firewall.rules.get()
                    items.append(self.item(f"Firewall reglas {node}", len(fw)))
                except Exception:
                    pass

            # Certificados (con fecha legible)
            for node in self.pve.nodes():
                try:
                    certs = self.pve.api.nodes(node).certificates.info.get()
                    for c in certs:
                        ts = c.get("notafter")
                        try:
                            fecha = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
                        except Exception:
                            fecha = str(ts)
                        items.append(self.item(
                            f"Cert {node} ({c.get('filename', 'cert')})",
                            f"expira {fecha}",
                            "ok"
                        ))
                except Exception as e:
                    items.append(self.item(f"Cert {node}", f"Error: {e}", "warn"))

            # Actualizaciones pendientes
            for node in self.pve.nodes():
                try:
                    upg = self.pve.api.nodes(node).apt.update.get()
                    n_upg = len(upg) if isinstance(upg, list) else 0
                    items.append(self.item(
                        f"Updates {node}", n_upg,
                        "ok" if n_upg == 0 else "warn"
                    ))
                except Exception:
                    pass

            # Repositorios
            for node in self.pve.nodes():
                try:
                    repos = self.pve.api.nodes(node).apt.repositories.get()
                    files = repos.get("files", []) if isinstance(repos, dict) else []
                    items.append(self.item(f"Repos {node}", len(files)))
                except Exception:
                    pass

            # Auditoría de tareas de administración
            try:
                first_node = self.pve.nodes()[0]
                tasks = self.pve.api.nodes(first_node).tasks.get(limit=50)
                admin_types = ("vzcreate", "qmcreate", "useradd", "sysmodify")
                admin_tasks = [t for t in tasks if t.get("type") in admin_types]
                items.append(self.item(
                    "Tareas admin recientes", len(admin_tasks),
                    "ok" if len(admin_tasks) < 20 else "warn"
                ))
            except Exception:
                pass

            # Último acceso / actividad reciente (en vez de "N/A")
            try:
                first_node = self.pve.nodes()[0]
                # Tareas recientes de tipo login / auth
                tasks = self.pve.api.nodes(first_node).tasks.get(limit=100)
                auth_tasks = [t for t in tasks if t.get("type") in ("login", "auth", "pveum")]
                items.append(self.item(
                    "Accesos/eventos auth recientes",
                    len(auth_tasks),
                    "ok"
                ))
                if auth_tasks:
                    last_auth = max(t.get("starttime", 0) for t in auth_tasks)
                    if last_auth:
                        fecha = datetime.fromtimestamp(last_auth, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
                        items.append(self.item("Último acceso registrado", fecha))
            except Exception:
                items.append(self.item("Accesos/eventos auth recientes", "N/A", "ok"))

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
