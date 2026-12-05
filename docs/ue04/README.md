# UE04 - Security Scanning

Repository: https://github.com/AdemolaBTheG/ci-cd-uebung-Bello

The default Docker image deliberately includes Log4j 2.14.1 for Exercise 4.
It is an isolated teaching artifact; the application does not invoke Log4j.
The baseline uses the same Dockerfile and runtime base, without Log4j:

```sh
docker build --platform linux/amd64 --build-arg MAVEN_PROFILE=baseline -t local/app:baseline .
docker build --platform linux/amd64 -t local/app:vulnerable .
python3 scripts/local-security-scans.py
```

Both builds execute the existing unit tests. Runtime dependencies are copied to
`/app/lib` and included on the classpath. A POM entry alone would not put Log4j
into the runtime image. The application's output remains verified separately.

## Pipeline policy

CI builds and scans both variants on pull requests, main image changes and
manual runs. On main it additionally waits for the SonarQube Cloud quality gate.
Both scanners report all severities, including findings without a fix. Reports
are uploaded using `if: always()` so a failed scan or comparison retains available
evidence. The comparison fails if either scanner detects fewer than two new
HIGH/CRITICAL IDs versus the baseline.

The final scanner thresholds are report-only (`exit-code: 0`, `fail-build: false`)
so the intentionally vulnerable exercise image produces downloadable artifacts.
Strict local gates are tested independently:

```sh
trivy image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 local/app:baseline
trivy image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 local/app:vulnerable
grype docker:local/app:baseline --fail-on high --only-fixed
grype docker:local/app:vulnerable --fail-on high --only-fixed
```

Trivy returns 1 for a matching finding; Grype returns 2. Operational errors must
be distinguished from successful report-only scans and expected gate failures.
The local capture script records the actual command, timestamps, elapsed times
and exit codes in `evidence/local/measurements.json`. Full scanner-native JSON
is retained locally and in the CI artifact. Counts are finding records; unique
IDs are reported separately because the same CVE may affect multiple packages.

Tool versions and database timestamps must accompany comparisons. Equal scanner
versions do not guarantee equal findings if databases or image digests differ.
