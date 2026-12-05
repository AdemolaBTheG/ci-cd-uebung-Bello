"""Summarize scanner-native reports; count findings and distinct CVEs separately."""
import collections
import json
from pathlib import Path


def findings(path):
    report = json.loads(path.read_text())
    if path.name.startswith('trivy'):
        return [(v['VulnerabilityID'], v['Severity'].upper(), v.get('PkgName'), v.get('FixedVersion', ''))
                for r in report.get('Results', []) for v in r.get('Vulnerabilities', [])]
    return [(m['vulnerability']['id'], m['vulnerability']['severity'].upper(),
             m['artifact']['name'], ','.join(m['vulnerability'].get('fix', {}).get('versions', [])))
            for m in report.get('matches', [])]


def summarize(folder):
    data = {}
    for path in sorted(folder.glob('*-report.json')):
        rows = findings(path)
        data[path.name] = {'findings': len(rows), 'unique_ids': len({r[0] for r in rows}),
                           'severity': dict(collections.Counter(r[1] for r in rows)),
                           'log4j': sorted({r[0] for r in rows if r[2].split(':')[-1] == 'log4j-core'})}
    for scanner in ('trivy', 'grype'):
        base = folder / f'{scanner}-baseline-report.json'
        demo = folder / f'{scanner}-image-report.json'
        if base.exists() and demo.exists():
            baseline = {r[0] for r in findings(base)}
            extra = sorted({r[0] for r in findings(demo) if r[1] in ('HIGH', 'CRITICAL')} - baseline)
            data[scanner + '-additional-high-critical'] = extra
            if len(extra) < 2:
                raise RuntimeError(f'{scanner}: fewer than two additional HIGH/CRITICAL IDs: {extra}')
    return data


if __name__ == '__main__':
    import sys
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
