#!/usr/bin/env python3
"""Spielt die Org-Einstellungen aus config/org-settings.json ein und setzt die
Custom Properties der Repos aus config/repos.json.

Ohne --apply nur Vorschau. Braucht einen Token mit Org-Admin-Rechten.
"""
import sys

from apply import subset_differs
from ghapi import api, load


def main():
    do_apply = "--apply" in sys.argv
    cfg = load("config/org-settings.json")
    inventory = load("config/repos.json")
    org = "orgs/%s" % inventory["org"]
    failed = False

    def step(label, changed, method, path, body=None):
        nonlocal failed
        if not changed:
            print("  = %s" % label)
            return
        if not do_apply:
            print("  ~ %s (wuerde geaendert)" % label)
            return
        st, data = api(path, method, body)
        ok = st == 200
        failed = failed or not ok
        msg = "" if ok else " -> HTTP %s %s" % (st, data.get("message", "") if isinstance(data, dict) else data)
        print("  %s %s%s" % ("+" if ok else "!", label, msg))

    def current(path):
        st, data = api(path)
        return data if st == 200 else None

    print(inventory["org"])
    step("Organisation", subset_differs(cfg["organization"], current(org)), "PATCH", org, cfg["organization"])
    step("Actions-Richtlinie", subset_differs(cfg["actions"], current(org + "/actions/permissions")),
         "PUT", org + "/actions/permissions", cfg["actions"])
    if cfg["actions"].get("allowed_actions") == "selected":
        path = org + "/actions/permissions/selected-actions"
        step("Erlaubte Actions", subset_differs(cfg["selected_actions"], current(path)), "PUT", path, cfg["selected_actions"])
    path = org + "/actions/permissions/workflow"
    step("Workflow-Berechtigungen", subset_differs(cfg["workflow_permissions"], current(path)), "PUT", path, cfg["workflow_permissions"])

    name = cfg.get("security_configuration_for_new_repos")
    if name:
        configs = current(org + "/code-security/configurations") or []
        match = next((c for c in configs if c["name"] == name), None)
        if not match:
            print("  ! Sicherheitskonfiguration '%s' nicht gefunden" % name)
            failed = True
        else:
            defaults = current(org + "/code-security/configurations/defaults") or []
            is_default = any(d["configuration"]["id"] == match["id"] and d["default_for_new_repos"] == "all" for d in defaults)
            step("Sicherheitskonfiguration fuer neue Repos", not is_default, "PUT",
                 "%s/code-security/configurations/%s/defaults" % (org, match["id"]), {"default_for_new_repos": "all"})

    # Ein PUT je Property: der Sammel-Endpunkt (PATCH .../schema) antwortete im Test mit HTTP 500.
    schema = {p["property_name"]: p for p in (current(org + "/properties/schema") or [])}
    wanted = cfg.get("custom_properties", [])
    for prop in wanted:
        body = {k: v for k, v in prop.items() if k != "property_name"}
        step("Custom Property %s" % prop["property_name"], subset_differs(body, schema.get(prop["property_name"])),
             "PUT", "%s/properties/schema/%s" % (org, prop["property_name"]), body)

    names = {p["property_name"] for p in wanted}
    for repo, meta in sorted(inventory["repos"].items()):
        values = current("repos/%s/%s/properties/values" % (inventory["org"], repo)) or []
        have = {v["property_name"]: v["value"] for v in values}
        want = {k: v for k, v in meta.items() if k in names}
        step("Properties %s" % repo, any(have.get(k) != v for k, v in want.items()), "PATCH", org + "/properties/values",
             {"repository_names": [repo], "properties": [{"property_name": k, "value": v} for k, v in want.items()]})

    if not do_apply:
        print("\nNur Vorschau. Mit --apply ausfuehren.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
