# platform

Zentrales Repository der Organisation: steuert die Regeln aller Repositories und
zeigt, ob sie eingehalten werden.

## Aufbau

| Pfad | Zweck |
|---|---|
| `config/repos.json` | Inventar: welche Repos verwaltet werden, mit Tier und Owner |
| `config/repo-settings.json` | Einstellungen, die jedes Repo bekommt |
| `config/baseline.json` | Soll-Zustand fuer die Pruefung, inklusive befristeter Ausnahmen |
| `rulesets/*.json` | Rulesets im GitHub-Format, werden auf jedes Repo eingespielt |
| `config/org-settings.json` | Org-Einstellungen, Actions-Richtlinie, Custom Properties |
| `scripts/apply.py` | Spielt Repo-Einstellungen und Rulesets ein (ohne `--apply` nur Vorschau) |
| `scripts/apply_org.py` | Spielt Org-Einstellungen und Custom Properties ein (ohne `--apply` nur Vorschau) |
| `scripts/collect.py` → `verify.py` → `render.py` | Ist-Zustand lesen, gegen Baseline pruefen, Dashboard erzeugen |
| `templates/` | Startdateien fuer neue Repos |

## Dashboard

Der Workflow `collect` laeuft taeglich und schreibt das Ergebnis auf den Branch
[`dashboard`](../../tree/dashboard). Abweichungen landen in einem Issue mit dem
Label `drift`.

## Lokal ausfuehren

```bash
python3 scripts/apply.py            # Vorschau
python3 scripts/apply.py --apply    # einspielen
python3 scripts/collect.py && python3 scripts/verify.py && python3 scripts/render.py
```

Voraussetzung ist ein angemeldetes `gh` mit Admin-Rechten auf den Repos.

## Neues Repo aufnehmen

1. Repo anlegen und die Dateien aus `templates/` hineinkopieren.
2. Eintrag in `config/repos.json` per Pull Request ergaenzen.
3. Nach dem Merge spielt der Workflow `apply` die Regeln ein.
