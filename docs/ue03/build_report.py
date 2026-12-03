"""Build the UE03 PDF from captured screenshots and actual Docker/CI results."""
from pathlib import Path
import json
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, Preformatted

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / 'docs/ue03/evidence'
R = json.loads((E/'results.json').read_text())
LOCAL = json.loads((E/'local-image.json').read_text())
CI = json.loads((E/'ci-image.json').read_text())
OUT = ROOT / 'output/pdf/UE03-Bericht-Bello.pdf'
styles = getSampleStyleSheet()
styles['Normal'].fontSize = 10
styles['Normal'].leading = 14
styles['Normal'].spaceAfter = 7
styles['Title'].textColor = colors.HexColor('#163b57')
styles['Heading1'].textColor = colors.HexColor('#163b57')
styles['Heading2'].textColor = colors.HexColor('#163b57')
styles.add(ParagraphStyle(name='SmallText',fontSize=9,leading=12,spaceAfter=6))
styles.add(ParagraphStyle(name='CodeBlock',fontName='Courier',fontSize=8,leading=11,spaceAfter=10))
story=[]
def p(text,style='Normal'): story.append(Paragraph(text,styles[style]))
def link(text,url): p(f'<a href="{escape(url)}" color="#17679c">{escape(text)}</a>','SmallText')
def pic(name,maxh=140*mm):
 obj=Image(str(E/name));scale=min(174*mm/obj.imageWidth,maxh/obj.imageHeight)
 obj.drawWidth=obj.imageWidth*scale;obj.drawHeight=obj.imageHeight*scale
 story.append(obj);story.append(Spacer(1,3*mm))
def code(text):story.append(Preformatted(text,styles['CodeBlock']))
def table(rows,widths):
 t=Table(rows,colWidths=widths,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163b57')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf3f7'),colors.white])]))
 story.append(t);story.append(Spacer(1,3*mm))
def footer(c,d):
 c.setStrokeColor(colors.HexColor('#d3dde5'));c.line(18*mm,16*mm,192*mm,16*mm)
 c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#536575'))
 c.drawString(18*mm,11*mm,'Ademola Kevin Bello | CI/CD - UE03 | 03.12.2026')
 c.drawRightString(192*mm,11*mm,str(d.page))

p('CI/CD - Übung 3','Title')
p('Docker lokal, CI-Integration und Image-Artefakt','Heading2')
p('Ademola Kevin Bello · MC.ba VZ (WS26)','SmallText')
link('GitHub-Repository','https://github.com/AdemolaBTheG/ci-cd-uebung-Bello')
p('1. Lokaler Multi-Stage-Build und Lauf','Heading1')
p('Die Build-Stufe verwendet Maven 3.9.11 und Temurin JDK 17. Alle 18 Tests werden mit -DskipTests=false ausgeführt. Nur das erzeugte JAR gelangt in die Laufzeit-Stufe mit Temurin JRE 17; Maven, Testklassen und Quellcode bleiben außerhalb des Runtime-Images.')
p('Die Anwendung startet über java -cp /app/app.jar com.example.cicd.App. Sie benötigt keinen Port und beendet sich nach fünf Konsolenausgaben mit Exit-Code 0. Die Runtime verwendet UID/GID 10001:10001 statt root.')
pic('local-build-run.jpg',147*mm)
p('Abbildung 1: Aus den tatsächlichen lokalen CLI-Läufen erstellte Protokollansicht. Die Formatierung wurde für die Lesbarkeit vereinheitlicht; vollständige Original-Logs liegen im Repository unter docs/ue03/evidence/.','SmallText')
p(f'Lokales Image: linux/{LOCAL["architecture"]}, Benutzer {LOCAL["user"]}, {LOCAL["size_bytes"]/1024**2:.1f} MiB. Der Docker-Kontext betrug beim ersten Build nur 10,32 kB.','SmallText')

story.append(PageBreak());p('2. CI-Abhängigkeiten und TAR-Artefakt','Heading1')
table([['Prüfung','Ergebnis / Bedingung'],['Ubuntu Java 17 / 21; Windows Java 21','Alle drei Matrix-Jobs erfolgreich'],['SonarQube Cloud','Nach der Matrix; Quality Gate bestanden'],['Docker Buildx','Nach Matrix und Sonar; linux/amd64'],['Smoke-Test und Export','Ausgabe geprüft; TAR + SHA-256 hochgeladen']],[82*mm,92*mm])
p('ci.yml ruft sonar.yml als wiederverwendbaren Workflow auf. Sonar hat keinen zusätzlichen Push-Trigger; die Automatic Analysis bleibt deaktiviert. Der Docker-Job benötigt die erfolgreichen Test- und Sonar-Jobs per needs.','SmallText')
pic('ci-pipeline.jpg',86*mm)
p('Abbildung 2: Tatsächlicher Main-Lauf mit Testmatrix, anschließend Sonar und danach Docker.','SmallText')
pic('ci-artifacts.jpg',79*mm)
p(f'Abbildung 3: Das Image-Artefakt heißt docker-image-{R["short_sha"]}; es enthält image-{R["short_sha"]}.tar und die zugehörige SHA-256-Prüfsumme. Aufbewahrung: 14 Tage.','SmallText')
link('Verifizierter GitHub-Actions-Lauf',R['run_url'])

story.append(PageBreak());p('3. CI-Image herunterladen, laden und starten','Heading1')
p(f'Das Artefakt docker-image-{R["short_sha"]} wurde über GitHub Actions heruntergeladen und entpackt. Die Prüfsumme des TAR stimmt. docker load importierte den im CI-Lauf erzeugten Tag; docker images und docker image inspect bestätigten das geladene Image.')
code(f'docker load -i image-{R["short_sha"]}.tar\ndocker images ademolabtheg/ci-cd-uebung\nbash scripts/verify-container.sh \\\n  ademolabtheg/ci-cd-uebung:{R["short_sha"]} linux/amd64')
pic('artifact-consume.jpg',136*mm)
p('Abbildung 4: Originalausgabe des tatsächlichen Downloads, der Prüfsummenprüfung, des lokalen Imports und des Containerlaufs, als lesbare Protokollansicht.','SmallText')
p(f'Das CI-Image ist linux/{CI["architecture"]} und läuft ebenfalls als {CI["user"]}. Auf diesem Apple-Silicon-Mac wird es ausdrücklich mit --platform linux/amd64 emuliert. Der lokale native ARM64-Build und das heruntergeladene AMD64-Image liefern identische fünf Ausgabezeilen und Exit-Code 0.','SmallText')
link('GitHub-Artefakt zum geprüften Image',R['artifact_url'])

story.append(PageBreak());p('4. Reproduzierbarkeit, Probleme und Optimierungen','Heading1')
p('Commit und Image eindeutig zuordnen','Heading2')
p(f'Gebauter Commit: <font face="Courier" size="8">{R["commit"]}</font>','SmallText')
p(f'Image-Tag: <font face="Courier" size="8">ademolabtheg/ci-cd-uebung:{R["short_sha"]}</font>','SmallText')
p(f'TAR-Prüfsumme SHA-256:<br/><font face="Courier" size="8">{R["tar_sha256"]}</font>','SmallText')
p('Der Runner baut und lädt genau eine Architektur (load: true, push: false). docker save erzeugt das TAR, upload-artifact verpackt es als ZIP. Der Commit-Tag macht den Anwendungsstand nachvollziehbar; die zusätzlich geprüfte TAR-Prüfsumme schützt den konkreten Download vor unbemerkter Veränderung.')
p('Tatsächliche Probleme und Lösungen','Heading2')
p('<b>Docker Engine nicht gestartet:</b> Docker Desktop war installiert, aber der Socket war anfangs nicht erreichbar. Nach docker desktop start stand die Linux/ARM64-Engine zur Verfügung.','SmallText')
p('<b>Quality Gate blockierte den Docker-Job:</b> Der erste Main-Lauf meldete zweimal githubactions:S7637 für bewegliche Docker-Action-Tags. Docker wurde wegen needs korrekt nicht ausgeführt. Beide Actions sind jetzt auf die geprüften vollständigen Commit-SHAs ihrer v4-/v7-Versionen fixiert; der erneute Gate-Check bestand.','SmallText')
code('docker/setup-buildx-action v4\n  Commit: f87e5991a6d7451dcb8d9637bfbc97413f497069  # v4\ndocker/build-push-action v7\n  Commit: c3c9e263c25d99ce0380d002d59b67737d91b0dc  # v7')
p('<b>JAR-Einstiegspunkt:</b> Das Projekt besitzt kein Main-Class-Manifest. Der Docker-ENTRYPOINT verwendet deshalb den Klassenpfad und den tatsächlichen Paketnamen com.example.cicd.App.','SmallText')
p('<b>Plattformunterschied:</b> Der lokale Build ist ARM64, der CI-Export absichtlich AMD64. Der importierte CI-Container wurde mit expliziter Plattform und Emulation erfolgreich geprüft.','SmallText')
p('Optimierung und Trigger','Heading2')
p('Die Docker-Allowlist hält .git, target, Reports, IDE-Dateien und die unabhängigen LaTeX-Aufgaben aus dem Kontext. Getrennte COPY-Schritte und ein Maven-Cache vermeiden unnötige lokale Downloads; Buildx speichert CI-Build-Layer zusätzlich im GitHub-Actions-Cache. Als weitere Verbesserung lassen sich die Basis-Image-Tags auf überprüfte Digests fixieren und kontrolliert aktualisieren.','SmallText')
p('Sonar analysiert weiterhin jeden Main-Commit. Docker-relevante Pfade werden separat erkannt; eine reine Dokumentationsänderung baut kein neues Image. Main-Läufe haben nach Commit getrennte Concurrency-Gruppen, überholte PR-Läufe werden abgebrochen.','SmallText')
link('Aufgabenstellung und Bewertung','https://github.com/mrckurz/cicd-BA-uebung01/blob/main/README-UE03.md')
link('Implementierung (PR #3)','https://github.com/AdemolaBTheG/ci-cd-uebung-Bello/pull/3')
p('Abgabe: dieser PDF-Bericht und der Repository-Link in eLearning. Veröffentlichte Frist: 04.12.2026, 23:55.','SmallText')
OUT.parent.mkdir(parents=True,exist_ok=True)
SimpleDocTemplate(str(OUT),pagesize=(210*mm,297*mm),rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=22*mm,title='CI/CD Übung 3 - Ademola Kevin Bello',author='Ademola Kevin Bello').build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
