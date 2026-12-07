#!/usr/bin/env python3
"""Spielt Repo-Einstellungen und Rulesets auf alle Repos aus config/repos.json ein.

Ohne --apply wird nur angezeigt, was sich aendern wuerde.
Optional: Reponamen als Argumente, um nur diese zu behandeln.
"""
import glob
import json
import os
import sys

from ghapi import ROOT, api, load


def subset_differs(want, have):
    """True, wenn ein gewuenschter Wert im Ist-Zustand fehlt oder abweicht."""
    if isinstance(want, dict):
        return not isinstance(have, dict) or any(subset_differs(v, have.get(k)) for k, v in want.items())
    return want != have


def ruleset_differs(want, have):
    """GitHub ergaenzt Standardwerte in den Regel-Parametern. Verglichen wird
    deshalb: gleiche Regel-Typen, und jeder gewuenschte Parameter stimmt."""
    def by_type(rules):
        return {r["type"]: r.get("parameters", {}) for r in rules}

    want_rules, have_rules = by_type(want["rules"]), by_type(have.get("rules") or [])
    return (
        want["enforcement"] != have.get("enforcement")
        or want["conditions"] != have.get("conditions")
        or want["bypass_actors"] != (have.get("bypass_actors") or [])
        or set(want_rules) != set(have_rules)
        or subset_differs(want_rules, have_rules)
    )


def main():
    do_apply = "--apply" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    inventory = load("config/repos.json")
    settings = load("config/repo-settings.json")
    rulesets = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(ROOT, "rulesets", "*.json")))]
    org = inventory["org"]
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
        msg = "" if ok else " -> HTTP %s %s" % (st, (data or {}).get("message", "") if isinstance(data, dict) else data)
        print("  %s %s%s" % ("+" if ok else "!", label, msg))

    for name in sorted(inventory["repos"]):
        if only and name not in only:
            continue
        base = "repos/%s/%s" % (org, name)
        print("%s/%s" % (org, name))
        st, repo = api(base)
        if st != 200:
            print("  ! nicht erreichbar (HTTP %s)" % st)
            failed = True
            continue

        step("Repo-Einstellungen", subset_differs(settings["repository"], repo), "PATCH", base, settings["repository"])

        if settings.get("dependabot_alerts"):
            step("Dependabot-Alerts", api(base + "/vulnerability-alerts")[0] != 200, "PUT", base + "/vulnerability-alerts")
        if settings.get("dependabot_security_updates"):
            st, cur = api(base + "/automated-security-fixes")
            step("Dependabot-Security-Updates", not (st == 200 and cur and cur.get("enabled")), "PUT", base + "/automated-security-fixes")

        st, cur = api(base + "/actions/permissions/workflow")
        step("Workflow-Berechtigungen", st != 200 or subset_differs(settings["workflow_permissions"], cur),
             "PUT", base + "/actions/permissions/workflow", settings["workflow_permissions"])

        st, existing = api(base + "/rulesets?per_page=100&includes_parents=false")
        by_name = {r["name"]: r["id"] for r in existing} if st == 200 else {}
        for rs in rulesets:
            if rs["name"] in by_name:
                path = "%s/rulesets/%s" % (base, by_name[rs["name"]])
                st, cur = api(path)
                changed = st != 200 or ruleset_differs(rs, cur)
                step("Ruleset %s" % rs["name"], changed, "PUT", path, rs)
            else:
                step("Ruleset %s (neu)" % rs["name"], True, "POST", base + "/rulesets", rs)

    if not do_apply:
        print("\nNur Vorschau. Mit --apply ausfuehren.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
