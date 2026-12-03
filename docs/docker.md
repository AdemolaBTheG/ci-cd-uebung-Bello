# Übung 3: Docker lokal und in GitHub Actions

## Verifizierter Stand vom 03.12.2026

- Lokaler ARM64-Build: 18 Tests bestanden; tatsächliche Ausgabe und Exit-Code 0 geprüft.
- Main-Commit `ecd17bc3bf2c502e369e3a68e51eecfbd8035315`: Testmatrix, Sonar Quality Gate und Docker-Export erfolgreich.
- [CI-Lauf](https://github.com/AdemolaBTheG/ci-cd-uebung-Bello/actions/runs/47210135506) mit Artefakt `docker-image-ecd17bc`.
- Das heruntergeladene ZIP und das TAR wurden per SHA-256 geprüft. Das importierte `linux/amd64`-Image läuft auf dem Mac per Emulation und liefert dieselben fünf Zeilen wie der native ARM64-Build.
- Der erste Lauf wurde durch zwei Sonar-Findings `githubactions:S7637` angehalten. Nach Fixierung der Docker-Actions auf die vollständigen Commit-SHAs ihrer v4-/v7-Versionen sind beide Findings `CLOSED / FIXED`. Das Gate wurde nicht umgangen.

Der Abgabebericht liegt unter [output/pdf/UE03-Bericht-Bello.pdf](../output/pdf/UE03-Bericht-Bello.pdf). Vollständige Protokolle und Messdaten sind in `docs/ue03/evidence/` abgelegt.

## Image und Startverhalten

`Dockerfile` verwendet Maven 3.9.11 mit Temurin JDK 17 als Build-Stufe. `mvn -DskipTests=false clean package` führt sämtliche Tests aus. Der behobene Palindromtest aus Übung 2 ist weiterhin aktiv.

Die Laufzeit-Stufe enthält nur Temurin JRE 17 und das JAR. `java -cp /app/app.jar com.example.cicd.App` wählt den vorhandenen Einstiegspunkt explizit; ein Main-Class-Manifest ist nicht erforderlich. Es handelt sich um ein kurzlebiges Konsolenprogramm, nicht um einen Webserver. Ein Ende mit Exit-Code 0 nach fünf Ausgabezeilen ist deshalb korrekt.

Das Image läuft mit der numerischen, nicht privilegierten UID/GID `10001:10001`. Das JAR wird passend zugeordnet. Die Allowlist in `.dockerignore` schließt unter anderem Git-Historie, lokale Maven-Ausgaben, Berichte, IDE-Dateien und die unabhängigen LaTeX-Aufgaben aus dem Build-Kontext aus.

## CI-Abhängigkeiten

`ci.yml` hat folgende Jobs:

1. `changes`: bestimmt über `git diff` die Docker-relevanten Änderungen.
2. `test`: unveränderte UE02-Matrix (Ubuntu/17, Ubuntu/21, Windows/21) mit Surefire- und JaCoCo-Artefakten.
3. `sonar`: ruft `sonar.yml` über `workflow_call` auf und benötigt die erfolgreiche gesamte Testmatrix. Die bisherigen Repository-Variablen und das Secret `SONAR_TOKEN` werden weiterverwendet.
4. `docker`: benötigt `changes`, `test` und `sonar`. Ein fehlgeschlagener Test oder ein rotes Quality Gate verhindert den Docker-Job. Dieser Job läuft nur auf `main` und nur bei relevanten Eingaben oder einem manuellen CI-Start.

Pull Requests führen die Testmatrix aus; die Analyse mit dem gespeicherten Token und die Veröffentlichung des TAR-Artefakts erfolgen auf `main`. PR-Pfadfilter berücksichtigen `Dockerfile`, `.dockerignore`, `pom.xml`, `src/**`, `scripts/**` und Workflows. Pushes auf `main` bleiben ungefiltert, damit weiterhin jeder Commit analysiert wird; Dokumentationsänderungen bauen kein neues Docker-Image. Für Main-Läufe ist die Concurrency-Gruppe nach Commit getrennt, sodass verschiedene Commits nicht gegenseitig die Analyse abbrechen. Überholte PR-Läufe werden abgebrochen.

## Artefaktformat und Verbrauch

Buildx erstellt ein einzelnes `linux/amd64`-Image, lädt es in den Runner (`load: true`) und pusht es nicht in eine Registry. Der Tag lautet `ademolabtheg/ci-cd-uebung:<short-sha>`; der SHA gehört zum tatsächlich gebauten Main-Commit. Ein Smoke-Test prüft nicht nur den Exit-Code, sondern exakt die erwarteten fünf Ausgabezeilen.

`docker save` exportiert das Image als `image-<short-sha>.tar`. GitHub Actions verpackt dieses TAR zusammen mit seiner Prüfsumme in das herunterladbare ZIP-Artefakt `docker-image-<short-sha>`. Aufbewahrung: 14 Tage. Nach dem Entpacken, Prüfen und `docker load` ist derselbe Tag lokal verfügbar.

Auf Apple Silicon startet `bash scripts/verify-container.sh IMAGE linux/amd64` das CI-Image ausdrücklich per Emulation. Ein lokaler Build ohne Plattform-Override erzeugt dagegen ein natives ARM64-Image. Beide Ausgaben müssen identisch sein.

## Optimierungen und Grenzen

- Mehrstufiger Build: Maven, JDK, Testklassen und Quellcode gelangen nicht in das Laufzeit-Image.
- Kleiner Build-Kontext durch die Allowlist; getrennte COPY-Schritte und BuildKit-Maven-Cache beschleunigen lokale Wiederholungen. GitHub Actions speichert zusätzlich Build-Layer mit `type=gha`.
- Runtime als nicht privilegierter Benutzer; keine unnötigen Ports oder zusätzlichen Pakete.
- Für noch strengere Reproduzierbarkeit können die Basis-Image-Tags auf überprüfte Manifest-Digests fixiert und durch geplante Updates aktualisiert werden. Der SHA-Tag allein fixiert den Anwendungsstand, nicht zukünftige Änderungen an einem Basis-Tag.
