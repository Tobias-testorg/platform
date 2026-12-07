#!/usr/bin/env python3
"""Sammelt den Ist-Zustand der Organisation und aller Repositories.

Permissiv: was der Token nicht lesen darf, wird als None ("unbekannt")
gespeichert und nicht geraten. Die Bewertung macht verify.py.
"""
import datetime

from ghapi import api, load, save


def enabled(block, key):
    if not block or key not in block:
        return None
    return block[key].get("status") == "enabled"


def collect_org(org):
    result = {"login": org}
    st, data = api("orgs/%s" % org)
    if st == 200:
        result["plan"] = (data.get("plan") or {}).get("name")
        result["two_factor"] = data.get("two_factor_requirement_enabled")
        result["default_repository_permission"] = data.get("default_repository_permission")
    st, admins = api("orgs/%s/members?role=admin&per_page=100" % org)
    result["owners"] = [a["login"] for a in admins] if st == 200 else None
    st, wf = api("orgs/%s/actions/permissions/workflow" % org)
    result["actions_default_permissions"] = wf.get("default_workflow_permissions") if st == 200 else None
    result["actions_can_approve_prs"] = wf.get("can_approve_pull_request_reviews") if st == 200 else None
    st, pol = api("orgs/%s/actions/permissions" % org)
    result["actions_allowed"] = pol.get("allowed_actions") if st == 200 else None
    result["actions_sha_pinning"] = pol.get("sha_pinning_required") if st == 200 else None
    st, repos = api("orgs/%s/repos?per_page=100&type=all" % org)
    result["all_repos"] = sorted(r["name"] for r in repos) if st == 200 else None
    return result


def collect_repo(org, name):
    base = "repos/%s/%s" % (org, name)
    st, repo = api(base)
    if st != 200:
        return {"name": name, "reachable": False, "status": st}

    admin = bool((repo.get("permissions") or {}).get("admin"))
    branch = repo.get("default_branch")
    sa = repo.get("security_and_analysis")
    out = {
        "name": name,
        "reachable": True,
        "admin_view": admin,
        "visibility": repo.get("visibility"),
        "archived": repo.get("archived"),
        "default_branch": branch,
        "delete_branch_on_merge": repo.get("delete_branch_on_merge"),
        "secret_scanning": enabled(sa, "secret_scanning"),
        "push_protection": enabled(sa, "secret_scanning_push_protection"),
    }

    # Effektive Regeln auf dem Default-Branch (Org- und Repo-Rulesets zusammen).
    st, rules = api("%s/rules/branches/%s?per_page=100" % (base, branch))
    if st == 200:
        out["rule_types"] = sorted({r["type"] for r in rules})
        pr = next((r.get("parameters", {}) for r in rules if r["type"] == "pull_request"), {})
        out["pull_request"] = pr
        checks = []
        for r in rules:
            if r["type"] == "required_status_checks":
                checks += [c["context"] for c in r["parameters"].get("required_status_checks", [])]
        out["required_status_checks"] = sorted(set(checks))
    else:
        out["rule_types"] = None

    st, rulesets = api("%s/rulesets?per_page=100" % base)
    out["rulesets"] = (
        [{"name": r["name"], "enforcement": r["enforcement"]} for r in rulesets] if st == 200 else None
    )

    def has_file(*paths):
        return any(api("%s/contents/%s" % (base, p))[0] == 200 for p in paths)

    out["codeowners"] = has_file(".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
    out["dependabot_config"] = has_file(".github/dependabot.yml", ".github/dependabot.yaml")

    # Nur mit Admin-Sicht aussagekraeftig: 404 heisst sonst "nicht sichtbar".
    if admin:
        out["dependabot_alerts_enabled"] = api("%s/vulnerability-alerts" % base)[0] == 200
    else:
        out["dependabot_alerts_enabled"] = None

    st, alerts = api("%s/dependabot/alerts?state=open&per_page=100" % base)
    if st == 200:
        sev = [a.get("security_advisory", {}).get("severity") for a in alerts]
        out["open_dependabot_critical_high"] = sum(1 for s in sev if s in ("critical", "high"))
        out["open_dependabot_total"] = len(alerts)
    else:
        out["open_dependabot_critical_high"] = None
        out["open_dependabot_total"] = None

    st, secrets = api("%s/secret-scanning/alerts?state=open&per_page=100" % base)
    out["open_secret_alerts"] = len(secrets) if st == 200 else None

    st, wf = api("%s/actions/permissions/workflow" % base)
    out["actions_default_permissions"] = wf.get("default_workflow_permissions") if st == 200 else None
    out["actions_can_approve_prs"] = wf.get("can_approve_pull_request_reviews") if st == 200 else None

    st, props = api("%s/properties/values" % base)
    out["properties"] = {p["property_name"]: p["value"] for p in props} if st == 200 else None
    return out


def main():
    inventory = load("config/repos.json")
    org = inventory["org"]
    snapshot = {
        "collected_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "org": collect_org(org),
        "inventory": inventory["repos"],
        "repos": [collect_repo(org, name) for name in sorted(inventory["repos"])],
    }
    path = save("snapshot.json", snapshot)
    print("collect: %d Repos -> %s" % (len(snapshot["repos"]), path))


if __name__ == "__main__":
    main()
