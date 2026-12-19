from core.base_module import HealthModule


class ClusterFirewall(HealthModule):
    name = "cluster_firewall"
    category = "Firewall Clúster"

    def collect(self):
        items, alerts = [], []
        try:
            # Opciones del firewall del clúster
            try:
                opts = self.pve.api.cluster.firewall.options.get()
                items.append(self.item(
                    "Cluster firewall enabled",
                    opts.get("enable", "?"),
                    "warn" if not opts.get("enable") else "ok"
                ))
                items.append(self.item(
                    "Política INPUT por defecto",
                    opts.get("policy_in", "?")
                ))
                items.append(self.item(
                    "Política OUTPUT por defecto",
                    opts.get("policy_out", "?")
                ))
            except Exception as e:
                items.append(self.item("Cluster firewall options", f"Error: {e}", "warn"))

            # Reglas del clúster
            try:
                rules = self.pve.api.cluster.firewall.rules.get()
                items.append(self.item("Reglas firewall clúster", len(rules)))
                for r in rules[:30]:
                    items.append(self.item(
                        f"Regla clúster #{r.get('pos', '?')}",
                        f"{r.get('action', '?')} {r.get('proto', 'any')} "
                        f"{r.get('source', '')}→{r.get('dest', '')} "
                        f"dport {r.get('dport', 'any')}",
                        "ok"
                    ))
            except Exception:
                pass

            # Aliases y IP sets
            for kind, path in (
                ("alias", lambda: self.pve.api.cluster.firewall.aliases.get()),
                ("ipset", lambda: self.pve.api.cluster.firewall.ipset.get()),
            ):
                try:
                    data = path()
                    items.append(self.item(f"{kind} clúster", len(data)))
                except Exception:
                    pass

            # Firewall por nodo
            for node in self.pve.nodes():
                try:
                    opts = self.pve.api.nodes(node).firewall.options.get()
                    items.append(self.item(
                        f"Nodo {node} firewall",
                        f"enable={opts.get('enable', '?')} in={opts.get('policy_in', '?')} out={opts.get('policy_out', '?')}",
                        "ok"
                    ))
                except Exception:
                    pass

                try:
                    nrules = self.pve.api.nodes(node).firewall.rules.get()
                    items.append(self.item(
                        f"Reglas nodo {node}",
                        len(nrules)
                    ))
                except Exception:
                    pass

            return {"ok": True, "items": items, "alerts": alerts, "error": None}
        except Exception as e:
            return {"ok": False, "items": [], "alerts": [], "error": str(e)}
