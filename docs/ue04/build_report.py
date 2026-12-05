"""Generate UE04 report using captured scanner reports and browser screenshots."""
from pathlib import Path
import json, sys
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, Preformatted
ROOT=Path(__file__).resolve().parents[2]
import importlib.util
spec=importlib.util.spec_from_file_location('summary', ROOT/'scripts/security-summary.py')
summary=importlib.util.module_from_spec(spec);spec.loader.exec_module(summary)
summarize=summary.summarize
E=ROOT/'docs/ue04/evidence'; L=E/'local'; C=E/'ci'
local=summarize(L);ci=summarize(C)
measure=json.loads((L/'measurements.json').read_text())
M={x['name']:x for x in measure}
run=json.loads((C/'run.json').read_text())
styles=getSampleStyleSheet()
for key in ['Normal','BodyText']:
 styles[key].fontSize=9.5;styles[key].leading=13;styles[key].spaceAfter=7
for key in ['Title','Heading1','Heading2']:styles[key].textColor=colors.HexColor('#163b57')
styles.add(ParagraphStyle(name='Small',fontSize=8,leading=10.5,spaceAfter=6))
styles.add(ParagraphStyle(name='CodeBlockUE04',fontName='Courier',fontSize=7.5,leading=10,spaceAfter=7))
story=[]
def p(text,style='Normal'):story.append(Paragraph(text,styles[style]))
def link(text,url):p(f'<a href="{escape(url)}" color="#17679c">{escape(text)}</a>','Small')
def page(title):story.append(PageBreak());p(title,'Heading1')
def pic(name,maxh=90*mm):
 obj=Image(str(E/name));scale=min(174*mm/obj.imageWidth,maxh/obj.imageHeight)
 obj.drawWidth=obj.imageWidth*scale;obj.drawHeight=obj.imageHeight*scale
 story.append(obj);story.append(Spacer(1,2*mm))
def table(rows,widths):
 data=[[Paragraph(escape(str(c)),styles['Small']) for c in row] for row in rows]
 t=Table(data,colWidths=[w*mm for w in widths],hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e4edf4')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#163b57')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f4f7f9')])]))
 story.append(t);story.append(Spacer(1,3*mm))
def code(text):story.append(Preformatted(text,styles['CodeBlockUE04']))
def footer(c,d):
 c.setStrokeColor(colors.HexColor('#d3dde5'));c.line(18*mm,16*mm,192*mm,16*mm)
 c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#536575'))
 c.drawString(18*mm,11*mm,'Ademola Kevin Bello | CI/CD - UE04 | 05.12.2026')
 c.drawRightString(192*mm,11*mm,str(d.page))
def sev(data):return ' / '.join(str(data['severity'].get(k,0)) for k in ['CRITICAL','HIGH','MEDIUM','LOW'])

p('CI/CD - Übung 4','Title');p('Security Scanning mit Trivy und Grype','Heading2')
p('Ademola Kevin Bello | MC.ba VZ, WS26 | 05.12.2026','Small')
link('Repository: AdemolaBTheG/ci-cd-uebung-Bello','https://github.com/AdemolaBTheG/ci-cd-uebung-Bello')
p('1. Lokale Scans und Ausgangsbasis','Heading1')
p('Beide Images wurden lokal mit Docker Desktop für linux/amd64 gebaut; der Mac verwendet ARM64 und emuliert die Laufzeit. Das Profil baseline enthält keine zusätzliche Runtime-Bibliothek. Beide Builds führen die bestehenden 18 Unit-Tests aus. Der Smoke-Test prüft die fünf erwarteten Konsolenausgaben für beide Images.')
p('Scanner: Trivy 0.77.0 und Grype 0.122.1. Die Datenbanken wurden vor den gemessenen Scans geladen. Wegen des knappen lokalen Speicherplatzes wurden die Scanner nacheinander ausgeführt.','Small')
p('Der vollständige Vergleich von Trefferzahlen, Schweregraden und Laufzeiten steht in Abschnitt 5. Grype weist zusätzlich die Kategorie NEGLIGIBLE aus.','Small')
pic('local-trivy.jpg',148*mm)
p('Abb. 1: Browser-Screenshot einer aus Original-Logs und JSON-Daten erstellten Protokollansicht. Vollständige lokale Originalberichte und Befehle: docs/ue04/evidence/local/.','Small')

page('2. Absichtlich eingeführte Schwachstellen')
p('Das Maven-Profil vulnerable-demo fügt log4j-core 2.14.1 sowie dessen transitive Abhängigkeit log4j-api hinzu. Dieses Profil ist der Standard im Dockerfile. dependency:copy-dependencies kopiert Runtime-Abhängigkeiten nach target/dependency; die Runtime-Stufe übernimmt sie nach /app/lib. Der Java-Classpath enthält /app/app.jar:/app/lib/*. Damit befinden sich die verwundbaren JARs tatsächlich im Image. Die Anwendung ruft Log4j nicht auf; ein Exploit wird nicht ausgeführt.')
code('docker build --platform linux/amd64 \\\n  --build-arg MAVEN_PROFILE=baseline -t local/app:baseline .\ndocker build --platform linux/amd64 -t local/app:vulnerable .')
rows=[['Zusätzliche CVE','Schweregrad','Nachweis']]
for cve,level in [('CVE-2021-44228','CRITICAL'),('CVE-2021-45046','CRITICAL'),('CVE-2021-45105','HIGH')]:
 assert all(cve in local[s+'-additional-high-critical'] for s in ['trivy','grype'])
 assert all(cve in ci[s+'-additional-high-critical'] for s in ['trivy','grype'])
 rows.append([cve,level,'Trivy + Grype, lokal + CI'])
table(rows,[54,35,85])
p('Diese drei IDs fehlen in den Basis-Berichten. Beide Scanner erkennen also mindestens zwei zusätzliche HIGH/CRITICAL-CVEs. Grype wird mit --by-cve beziehungsweise by-cve: true ausgeführt, damit die CVE-Aliase anstelle von GHSA-IDs vergleichbar dargestellt werden.','Small')
pic('local-grype.jpg',135*mm)
p('Abb. 2: Auszug der tatsächlichen lokalen Grype-Ergebnisse und Auswertung des vollständigen JSON-Berichts.','Small')

page('3. Quality Gates: bestanden und fehlgeschlagen')
p('Für beide Images wurde dieselbe strenge Schwelle verwendet. Trivy prüft HIGH und CRITICAL, ignoriert ungefixte Treffer und liefert mit --exit-code 1 bei einem passenden Treffer den Code 1. Grype verwendet --fail-on high und --only-fixed und liefert bei Überschreiten der Schwelle den Code 2.')
code('trivy image --scanners vuln --severity HIGH,CRITICAL \\\n  --ignore-unfixed --exit-code 1 IMAGE\ngrype docker:IMAGE --by-cve --fail-on high --only-fixed')
rows=[['Scanner / Image','Exit-Code','Ergebnis']]
for scanner in ['trivy','grype']:
 for variant in ['baseline','vulnerable']:
  x=M[f'{scanner}-gate-{variant}'];expected=0 if variant=='baseline' else (1 if scanner=='trivy' else 2)
  assert x['exit_code']==expected,(scanner,variant,x)
  rows.append([scanner+' / '+variant,x['exit_code'],'bestanden' if expected==0 else 'wegen CVEs abgelehnt'])
table(rows,[68,25,81])
pic('local-gates.jpg',110*mm)
p('Abb. 3: Auszüge der vier Original-Gate-Läufe mit Befehlen, Ergebnis und protokolliertem Exit-Code.','Small')
p('ignore-unfixed und only-fixed blenden Findings ohne verfügbare Korrektur aus. Ein bestandenes Gate bedeutet deshalb lediglich: keine passenden, behebbaren Findings ab der gewählten Schwelle. Es beweist keine vollständige Sicherheit. Ein Download- oder Analysefehler wäre separat zu behandeln; die hier gemessenen Codes 1 und 2 treten bei tatsächlich gefundenen CVEs auf.','Small')

page('4. GitHub Actions und herunterladbare Berichte')
p('Der Docker-Job baut das Übungsimage, prüft dessen Ausgabe und exportiert das TAR. Anschließend baut er das Basis-Image und scannt beide lokalen Docker-Tags mit beiden Scannern. Auf main wartet der Job auf die Testmatrix und das SonarQube-Cloud-Quality-Gate. Bei Pull Requests entfällt ausschließlich der Main-Sonar-Lauf. Drittanbieter-Actions sind auf vollständige Commit-SHAs festgelegt.')
link('Verifizierter Main-Lauf',run['html_url'])
p('Geprüfter Main-Commit: '+run['head_sha'][:7]+'; Plattform linux/amd64.','Small')
pic('ci-pipeline.jpg',86*mm)
pic('ci-artifacts.jpg',87*mm)
p('Abb. 4 und 5: Erfolgreicher Main-Lauf und security-reports-Artefakt. Es enthält trivy-baseline-report.json, trivy-image-report.json, grype-baseline-report.json, grype-image-report.json, comparison.json und Trivys Versions-/DB-Metadaten. Die Berichte wurden heruntergeladen und erneut ausgewertet.','Small')
p('Abgabestand: Die Schwachstellen bleiben im Default-Image enthalten. Trivy verwendet exit-code: 0, Grype fail-build: false, damit das Übungsimage einen vollständigen Bericht erzeugt. Uploads verwenden if: always(). Eine zusätzliche Vergleichsprüfung schlägt fehl, falls einer der Scanner weniger als zwei neue HIGH/CRITICAL-IDs erkennt. Die strengen Gates wurden separat lokal verifiziert. Grypes sichtbare Warnannotation meldet den gewollten HIGH/CRITICAL-Fund; der Job bleibt im Report-Modus erfolgreich.','Small')

page('5. Vergleich, Datenbankstand und Fazit')
rows=[['Scanner / Variante','Treffer lokal / CI','C / H / M / L (lokal = CI)','Sekunden lokal / CI']]
jobs=json.loads((C/'jobs.json').read_text())['jobs']
import datetime
steps={s['name']:s for j in jobs for s in j['steps']}
for scanner in ['trivy','grype']:
 for variant,label in [('baseline','baseline'),('vulnerable','image')]:
  step=steps[f'{scanner.title()} {label} scan']
  elapsed=(datetime.datetime.fromisoformat(step['completed_at'].replace('Z','+00:00'))-datetime.datetime.fromisoformat(step['started_at'].replace('Z','+00:00'))).total_seconds()
  rows.append([scanner+' '+label,f"{local[f'{scanner}-{label}-report.json']['findings']} / {ci[f'{scanner}-{label}-report.json']['findings']}",sev(local[f'{scanner}-{label}-report.json']),f"{M[scanner+'-'+variant]['seconds']:.1f} / {elapsed:.0f}"])
table(rows,[43,35,58,38])
p('Zeiten sind unterschiedlich abgegrenzt: lokal die vollständige CLI-Ausführung mit vorgeladenen Datenbanken; CI die Dauer des jeweiligen Action-Schritts einschließlich Installation, eventueller Downloads und Report-Ausgabe. Sie sind keine reine Leistungsrangliste. Alle Scans betreffen linux/amd64.','Small')
p('Grype meldet zusätzlich jeweils 9 NEGLIGIBLE-Treffer, die in der C/H/M/L-Spalte fehlen. Die Gesamtsummen und Schweregrade stimmen bei diesen Messungen zwischen lokal und CI überein.','Small')
p('Scanner- und Datenbankstand (UTC)','Heading2')
metadata=[['Messung','Scanner-Version','Vulnerability-DB / Java-Index']]
for title,path in [('Trivy lokal',L/'trivy-version.log'),('Trivy CI',C/'trivy-version.txt')]:
 lines=path.read_text().splitlines();updates=[x.split('UpdatedAt:',1)[1].strip()[:19] for x in lines if 'UpdatedAt:' in x]
 metadata.append([title,'0.77.0','Vuln: '+updates[0]+' UTC; Java: '+updates[1]+' UTC'])
for title,path in [('Grype lokal',L/'grype-image-report.json'),('Grype CI',C/'grype-image-report.json')]:
 d=json.loads(path.read_text())['descriptor'];db=d['db']['status']
 metadata.append([title,d['version'],db['built']+'; Schema '+db['schemaVersion']])
table(metadata,[32,31,111])
p('Vollständige Versionsausgaben, Download-Zeitpunkte und DB-Metadaten liegen neben den Originalberichten im Repository. Die Trivy-Datenbankstände sowie Grypes DB-Build sind in dieser Messung lokal und in CI identisch.','Small')

p('Fazit','Heading2')
p('Beide Scanner melden bereits im Basis-Image Schwachstellen aus Betriebssystempaketen. Das Hinzufügen von Log4j 2.14.1 erzeugt bei beiden Scannern drei zusätzliche HIGH/CRITICAL-CVEs. Entscheidend ist das Kopieren der JARs in die Runtime-Stufe. Trivy und Grype können unterschiedliche Trefferzahlen liefern, weil sie Pakete, Advisories und Schweregrade unterschiedlich zuordnen. Auch Datenbankdatum und Image-Digest müssen bei jedem Vergleich berücksichtigt werden. Die Basis besteht beide strengen lokalen Gates, während das Übungsimage mit den erwarteten Codes 1 und 2 abgelehnt wird. Filter für verfügbare Fixes verringern die sichtbaren Findings und müssen bewusst gewählt werden. Die finale Pipeline bleibt für diese Übung im Report-Modus und stellt sämtliche JSON-Berichte als Artefakt bereit.')
link('Aufgabenstellung und aktuelle Anleitung','https://github.com/mrckurz/cicd-BA-uebung01/blob/main/README-UE04.md')
link('Trivy: Datenbanken und Aktualisierung','https://trivy.dev/docs/latest/configuration/db/')
OUT=ROOT/'output/pdf/UE04-Bericht-Bello.pdf';OUT.parent.mkdir(parents=True,exist_ok=True)
SimpleDocTemplate(str(OUT),pagesize=(210*mm,297*mm),rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=22*mm,title='CI/CD Übung 4 - Trivy und Grype',author='Ademola Kevin Bello').build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
