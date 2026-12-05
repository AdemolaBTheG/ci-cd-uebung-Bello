"""Capture real local image scans, timing, metadata and strict gate exit codes."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import time
import sys
SCANNER = sys.argv[1] if len(sys.argv) > 1 else "both"

OUT = Path('docs/ue04/evidence/local')
OUT.mkdir(parents=True, exist_ok=True)
os.environ['PATH'] = '/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:' + os.environ['PATH']
records = json.loads((OUT / "measurements.json").read_text()) if (OUT / "measurements.json").exists() else []


def run(name, args, expected=0):
    start = time.monotonic()
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    proc = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = round(time.monotonic() - start, 3)
    (OUT / (name + '.log')).write_text('$ ' + ' '.join(args) + '\n' + proc.stdout + f'\nExit code: {proc.returncode}\nSeconds: {elapsed}\nUTC: {stamp}\n')
    records.append(dict(name=name, command=args, exit_code=proc.returncode, seconds=elapsed, utc=stamp))
    (OUT / 'measurements.json').write_text(json.dumps(records, indent=2))
    print(name, 'exit', proc.returncode, 'seconds', elapsed, flush=True)
    if expected is not None and proc.returncode != expected:
        raise RuntimeError(f'{name}: unexpected exit {proc.returncode}, expected {expected}')


if SCANNER in ('both', 'trivy'):
    if SCANNER in ('both', 'trivy'):
        run('trivy-version', ['trivy', '--version'])
if SCANNER in ('both', 'grype'):
    if SCANNER in ('both', 'grype'):
        run('grype-version', ['grype', 'version'])
    if SCANNER in ('both', 'grype'):
        run('grype-db', ['grype', 'db', 'status'])
for variant, label in [('baseline', 'baseline'), ('vulnerable', 'image')]:
    image = 'local/app:' + variant
    run('verify-' + variant, ['bash', 'scripts/verify-container.sh', image, 'linux/amd64'])
    if SCANNER in ('both', 'trivy'):
        run('trivy-' + variant, ['trivy', 'image', '--scanners', 'vuln', '--skip-db-update', '--skip-java-db-update', '--offline-scan', '--format', 'json', '--output', str(OUT / f'trivy-{label}-report.json'), image])
    if SCANNER in ('both', 'grype'):
        run('grype-' + variant, ['grype', 'docker:' + image, '--by-cve', '-o', 'json', '--file', str(OUT / f'grype-{label}-report.json')])
    if SCANNER in ('both', 'trivy'):
        run('trivy-gate-' + variant, ['trivy', 'image', '--scanners', 'vuln', '--skip-db-update', '--skip-java-db-update', '--offline-scan', '--severity', 'HIGH,CRITICAL', '--ignore-unfixed', '--exit-code', '1', image], expected=None)
    if SCANNER in ('both', 'grype'):
        run('grype-gate-' + variant, ['grype', 'docker:' + image, '--by-cve', '--fail-on', 'high', '--only-fixed'], expected=None)
run('comparison', ['python3', 'scripts/security-summary.py', str(OUT)])
