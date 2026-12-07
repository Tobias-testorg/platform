#!/usr/bin/env python3
"""Prueft den Snapshot gegen config/baseline.json.

Jeder Check liefert pass, fail oder unknown (Token durfte es nicht lesen).
Befristete Ausnahmen aus der Baseline werden als "exception" ausgewiesen,
abgelaufene Ausnahmen zaehlen wieder als fail.
"""
import datetime
import sys

from ghapi import load, load_out, save

CHECKS = [
    ("O1", "org", "2FA-Pflicht aktiv"),
    ("O2", "org", "Basisberechtigung hoechstens Read"),
    ("O3", "org", "Actions darf keine PRs genehmigen (Org)"),
    ("O4", "org", "Mindestens zwei Owner"),
    ("O5", "org", "Keine Repos ausserhalb des Inventars"),
    ("O6", "org", "Nur freigegebene Actions erlaubt"),
    ("O7", "org", "Actions muessen per Commit-SHA gepinnt sein"),
    ("R1", "repo", "PR-Pflicht auf Default-Branch"),
    ("R2", "repo", "Mindestanzahl Approvals"),
    ("R3", "repo", "Code-Owner-Review Pflicht"),
    ("R4", "repo", "Approval nach letztem Push"),
    ("R5", "repo", "Kein Force-Push"),
    ("R6", "repo", "Branch nicht loeschbar"),
    ("R7", "repo", "Pflicht-Checks gesetzt"),
    ("F1", "repo", "CODEOWNERS vorhanden"),
    ("F2", "repo", "dependabot.yml vorhanden"),
    ("S1", "repo", "Secret Scanning aktiv"),
    ("S2", "repo", "Push Protection aktiv"),
    ("S3", "repo", "Dependabot-Alerts aktiv"),
    ("S4", "repo", "Keine offenen Critical/High-Alerts"),
    ("S5", "repo", "Keine offenen Secret-Alerts"),
    ("A1", "repo", "Workflow-Token nur lesend"),
    ("A2", "repo", "Actions darf keine PRs genehmigen"),
]


def tri(value, ok=lambda v: bool(v)):
    if value is None:
        return "unknown"
    return "pass" if ok(value) else "fail"


def check_org(org, inventory, base):
    extra = None
    if org.get("all_repos") is not None:
        extra = [r for r in org["all_repos"] if r not in inventory]
    return {
        "O1": tri(org.get("two_factor"), lambda v: v is True or not base["require_two_factor"]),
        "O2": tri(org.get("default_repository_permission"),
                  lambda v: v in base["allowed_default_repository_permission"]),
        "O3": tri(org.get("actions_can_approve_prs"), lambda v: v is False),
        "O4": tri(org.get("owners"), lambda v: len(v) >= base["min_owners"]),
        "O5": tri(extra, lambda v: len(v) == 0),
        "O6": tri(org.get("actions_allowed"), lambda v: v != "all"),
        "O7": tri(org.get("actions_sha_pinning"), lambda v: v is True),
    }, extra


def check_repo(repo, base):
    if not repo.get("reachable"):
        return {cid: "unknown" for cid, scope, _ in CHECKS if scope == "repo"}
    types = repo.get("rule_types")
    pr = repo.get("pull_request") or {}

    def rule(name):
        return tri(types, lambda v: name in v)

    def pr_flag(key):
        if types is None:
            return "unknown"
        return "pass" if pr.get(key) else "fail"

    approvals = "unknown" if types is None else (
        "pass" if pr.get("required_approving_review_count", 0) >= base["min_approvals"] else "fail")
    required = repo.get("required_status_checks")
    return {
        "R1": rule("pull_request"),
        "R2": approvals,
        "R3": pr_flag("require_code_owner_review"),
        "R4": pr_flag("require_last_push_approval"),
        "R5": rule("non_fast_forward"),
        "R6": rule("deletion"),
        "R7": tri(required, lambda v: all(c in v for c in base["required_status_checks"]))
        if types is not None else "unknown",
        "F1": tri(repo.get("codeowners")),
        "F2": tri(repo.get("dependabot_config")),
        "S1": tri(repo.get("secret_scanning")),
        "S2": tri(repo.get("push_protection")),
        "S3": tri(repo.get("dependabot_alerts_enabled")),
        "S4": tri(repo.get("open_dependabot_critical_high"), lambda v: v == 0),
        "S5": tri(repo.get("open_secret_alerts"), lambda v: v == 0),
        "A1": tri(repo.get("actions_default_permissions"), lambda v: v == "read"),
        "A2": tri(repo.get("actions_can_approve_prs"), lambda v: v is False),
    }


def apply_exceptions(target, results, exceptions, today):
    notes = {}
    for exc in exceptions:
        if exc["repo"] not in ("*", target):
            continue
        cid = exc["check"]
        if results.get(cid) != "fail":
            continue
        if exc["valid_until"] >= today:
            results[cid] = "exception"
            notes[cid] = "%s (bis %s)" % (exc["reason"], exc["valid_until"])
        else:
            notes[cid] = "Ausnahme abgelaufen am %s" % exc["valid_until"]
    return notes


def main():
    baseline = load("config/baseline.json")
    snap = load_out("snapshot.json")
    today = datetime.date.today().isoformat()
    exceptions = baseline.get("exceptions", [])

    org_results, unmanaged = check_org(snap["org"], snap["inventory"], baseline["org"])
    org_notes = apply_exceptions("@org", org_results, exceptions, today)
    if unmanaged:
        org_notes["O5"] = "Nicht im Inventar: " + ", ".join(unmanaged)

    repos = []
    for repo in snap["repos"]:
        results = check_repo(repo, baseline["repo"])
        notes = apply_exceptions(repo["name"], results, exceptions, today)
        repos.append({"name": repo["name"], "tier": snap["inventory"][repo["name"]].get("tier"),
                      "admin_view": repo.get("admin_view"), "results": results, "notes": notes})

    summary = {"pass": 0, "fail": 0, "unknown": 0, "exception": 0}
    for block in [org_results] + [r["results"] for r in repos]:
        for state in block.values():
            summary[state] += 1

    findings = {
        "collected_at": snap["collected_at"],
        "org": {"login": snap["org"]["login"], "plan": snap["org"].get("plan"),
                "results": org_results, "notes": org_notes},
        "repos": repos,
        "checks": [{"id": c, "scope": s, "title": t} for c, s, t in CHECKS],
        "summary": summary,
    }
    save("findings.json", findings)
    print("verify: %(pass)d ok, %(fail)d Abweichungen, %(unknown)d unbekannt, %(exception)d Ausnahmen" % summary)
    if "--strict" in sys.argv and summary["fail"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
