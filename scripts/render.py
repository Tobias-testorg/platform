#!/usr/bin/env python3
"""Erzeugt out/dashboard.md und out/drift.md aus out/findings.json."""
from ghapi import load_out, save

ICON = {"pass": "✅", "fail": "❌", "unknown": "❔", "exception": "⏸️"}


def main():
    f = load_out("findings.json")
    titles = {c["id"]: c["title"] for c in f["checks"]}
    org_ids = [c["id"] for c in f["checks"] if c["scope"] == "org"]
    repo_ids = [c["id"] for c in f["checks"] if c["scope"] == "repo"]
    s = f["summary"]
    org = f["org"]

    md = ["# Hardening-Dashboard", "",
          "Organisation **%s** (Plan: %s) · Stand %s" % (org["login"], org.get("plan") or "unbekannt", f["collected_at"]),
          "",
          "| ✅ Erfuellt | ❌ Abweichung | ❔ Unbekannt | ⏸️ Ausnahme |",
          "|---:|---:|---:|---:|",
          "| %d | %d | %d | %d |" % (s["pass"], s["fail"], s["unknown"], s["exception"]),
          "",
          "❔ bedeutet: der Token des Collectors durfte den Wert nicht lesen.",
          "", "## Organisation", "", "| Check | Status | Hinweis |", "|---|:---:|---|"]
    for cid in org_ids:
        md.append("| %s %s | %s | %s |" % (cid, titles[cid], ICON[org["results"][cid]], org["notes"].get(cid, "")))

    md += ["", "## Repositories", "",
           "| Repo | Tier | " + " | ".join(repo_ids) + " |",
           "|---|---|" + ":---:|" * len(repo_ids)]
    for r in f["repos"]:
        md.append("| %s | %s | %s |" % (r["name"], r.get("tier") or "", " | ".join(ICON[r["results"][c]] for c in repo_ids)))

    md += ["", "### Legende", ""]
    md += ["- **%s** %s" % (cid, titles[cid]) for cid in repo_ids]

    drift = []
    for cid in org_ids:
        if org["results"][cid] == "fail":
            drift.append("- [ ] **Organisation** %s %s %s" % (cid, titles[cid], org["notes"].get(cid, "")))
    for r in f["repos"]:
        for cid in repo_ids:
            if r["results"][cid] == "fail":
                drift.append("- [ ] **%s** %s %s %s" % (r["name"], cid, titles[cid], r["notes"].get(cid, "")))

    md += ["", "## Abweichungen", ""] + (drift or ["Keine."])
    save("dashboard.md", "\n".join(md) + "\n")
    save("drift.md", "Stand %s\n\n%s\n" % (f["collected_at"], "\n".join(drift) or "Keine Abweichungen."))
    print("render: out/dashboard.md, %d Abweichungen" % len(drift))


if __name__ == "__main__":
    main()
