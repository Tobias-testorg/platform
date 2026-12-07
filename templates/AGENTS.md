# Regeln fuer Coding-Agenten

Diese Regeln gelten fuer jedes Repository dieser Organisation.

1. Nie direkt auf `main` pushen. Arbeite auf einem Branch `agent/<thema>`.
2. Oeffne einen Pull Request und beschreibe, was sich aendert und warum.
3. Ein Mensch gibt den PR frei. Genehmige oder merge nie selbst.
4. Aenderungen unter `.github/`, an `CODEOWNERS` oder an Regeln im Repo `platform`
   nennst du im PR-Text ausdruecklich in der ersten Zeile.
5. Keine Zugangsdaten, Tokens oder Schluessel in Dateien oder Commits.
6. Schlaegt der Check `ci` fehl, behebe die Ursache. Schalte keine Checks ab.
7. Neue Repositories entstehen ueber einen PR auf `platform/config/repos.json`.
