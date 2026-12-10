# Hardening-Dashboard

Organisation **Tobias-testorg** (Plan: unbekannt) · Stand 2026-12-10T20:58:24Z

| ✅ Erfuellt | ❌ Abweichung | ❔ Unbekannt | ⏸️ Ausnahme |
|---:|---:|---:|---:|
| 18 | 1 | 17 | 1 |

❔ bedeutet: der Token des Collectors durfte den Wert nicht lesen.

## Organisation

| Check | Status | Hinweis |
|---|:---:|---|
| O1 2FA-Pflicht aktiv | ❔ |  |
| O2 Basisberechtigung hoechstens Read | ❔ |  |
| O3 Actions darf keine PRs genehmigen (Org) | ❔ |  |
| O4 Mindestens zwei Owner | ⏸️ | Test-Org mit nur einem Konto. In der Kunden-Org ist ein zweites Owner-Konto Pflicht. (bis 2027-03-31) |
| O5 Keine Repos ausserhalb des Inventars | ❌ | Nicht im Inventar: repo-template |

## Repositories

| Repo | Tier | R1 | R2 | R3 | R4 | R5 | R6 | R7 | F1 | F2 | S1 | S2 | S3 | S4 | S5 | A1 | A2 |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| demo-app | standard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❔ | ❔ | ❔ | ❔ | ❔ | ❔ | ❔ |
| platform | critical | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❔ | ❔ | ❔ | ❔ | ❔ | ❔ | ❔ |

### Legende

- **R1** PR-Pflicht auf Default-Branch
- **R2** Mindestanzahl Approvals
- **R3** Code-Owner-Review Pflicht
- **R4** Approval nach letztem Push
- **R5** Kein Force-Push
- **R6** Branch nicht loeschbar
- **R7** Pflicht-Checks gesetzt
- **F1** CODEOWNERS vorhanden
- **F2** dependabot.yml vorhanden
- **S1** Secret Scanning aktiv
- **S2** Push Protection aktiv
- **S3** Dependabot-Alerts aktiv
- **S4** Keine offenen Critical/High-Alerts
- **S5** Keine offenen Secret-Alerts
- **A1** Workflow-Token nur lesend
- **A2** Actions darf keine PRs genehmigen

## Abweichungen

- [ ] **Organisation** O5 Keine Repos ausserhalb des Inventars Nicht im Inventar: repo-template
