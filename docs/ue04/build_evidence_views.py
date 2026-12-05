"""Readable browser views derived from real logs/JSON, explicitly labelled as such."""
from pathlib import Path
import json, html, importlib.util
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'docs/ue04/evidence/local';O=ROOT/'tmp/ue04-views';O.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('summary',ROOT/'scripts/security-summary.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
esc=html.escape
css='''body{font-family:system-ui;margin:28px;color:#142d40;background:#f4f7fa}h1{font-size:28px;margin:0 0 8px}h2{font-size:20px;margin:5px 0 12px}.note{font-size:14px;color:#526677;margin-bottom:18px}section{background:white;border:1px solid #d0dde8;padding:18px;border-radius:8px;margin:12px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:18px/1.45 monospace;margin:8px 0}table{border-collapse:collapse;font:18px/1.4 monospace;width:100%}td,th{text-align:left;padding:7px;border-bottom:1px solid #d7e0e8}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.result{font-weight:bold;font-size:18px}'''
def write(name,title,content):
 (O/(name+'.html')).write_text('<!doctype html><meta charset="utf-8"><title>'+title+'</title><style>'+css+'</style><h1>'+title+'</h1><div class="note">UE04 | Ademola Kevin Bello | Protokollansicht aus tatsächlich ausgeführten lokalen Scans, 05.12.2026.<br>Diese Ansicht formatiert Original-Logs und JSON-Daten; sie ist kein Terminal-Screenshot.</div>'+content)
for scanner in ['trivy','grype']:
 reports=[E/f'{scanner}-{v}-report.json' for v in ['baseline','image']]
 if not all(p.exists() for p in reports):continue
 data=s.summarize(E);content='<section><h2>Scanner und Datenbank</h2><pre>'
 version=(E/f'{scanner}-version.log').read_text()
 if scanner=='trivy':version='\n'.join(x for x in version.splitlines() if any(k in x for k in ['Version:','UpdatedAt:']))
 else:
  d=json.loads(reports[1].read_text())['descriptor'];version='Grype '+d['version']+'\nDB built: '+d['db']['status']['built']
 content+=esc(version)+'</pre></section><section><h2>Auswertung der nativen JSON-Berichte</h2><table><tr><th>Image</th><th>Treffer</th><th>CRITICAL</th><th>HIGH</th><th>MEDIUM</th><th>LOW</th></tr>'
 for v in ['baseline','image']:
  d=data[f'{scanner}-{v}-report.json'];content+='<tr>'+''.join('<td>'+str(c)+'</td>' for c in [v,d['findings'],*[d['severity'].get(k,0) for k in ['CRITICAL','HIGH','MEDIUM','LOW']]])+'</tr>'
 content+='</table></section><section><h2>Zusätzliche HIGH/CRITICAL-Treffer im Image</h2><table><tr><th>CVE</th><th>Severity</th><th>Paket</th><th>Fix-Version</th></tr>'
 extra=data[scanner+'-additional-high-critical']
 for row in s.findings(reports[1]):
  if row[0] in extra:content+='<tr>'+''.join('<td>'+esc(str(x))+'</td>' for x in row)+'</tr>'
 content+='</table></section><section><h2>Tatsächlich ausgeführter Scan-Befehl und Ergebnis</h2><pre>'+esc('\n'.join(x for x in (E/f'{scanner}-vulnerable.log').read_text().splitlines() if x.startswith(('$ ', 'Exit code:', 'Seconds:', 'UTC:'))))+'</pre></section>'
 write('local-'+scanner,scanner.title()+' - lokaler Image-Scan',content)
if all((E/f'{s}-gate-{v}.log').exists() for s in ['trivy','grype'] for v in ['baseline','vulnerable']):
 content='<div class="grid">'
 for scanner in ['trivy','grype']:
  for v in ['baseline','vulnerable']:
   lines=(E/f'{scanner}-gate-{v}.log').read_text().splitlines();chosen=[x for x in lines if x.startswith(('$ ','Exit code:','Seconds:','UTC:','Total:'))]
   content+='<section><h2>'+scanner.title()+' / '+v+'</h2><pre>'+esc('\n'.join(chosen))+'</pre></section>'
 content+='</div><section>Originalquellen: docs/ue04/evidence/local/*-gate-*.log. Die Befehle und Exit-Codes wurden unverändert übernommen. Die Schwelle ist für beide Images gleich; nur die verwundbare Bibliothek unterscheidet sich.</section>'
 write('local-gates','Quality Gates - tatsächliche Exit-Codes',content)
print(O)
