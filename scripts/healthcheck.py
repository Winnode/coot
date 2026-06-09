#!/usr/bin/env python3
"""
COOT operational readiness check.

Produces a single pass/fail report for a Canton node by probing the same
read-only signals the exporter uses. Intended for pre-upgrade gates, post-restore
verification, and on-call quick triage.

Exit code 0 = all checks pass, 1 = at least one check failed.
"""

import os
import socket
import sys
import json
import urllib.request


def check_http(url: str, timeout: int = 5) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def check_tcp(host: str, port: int, timeout: int = 5) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def main() -> int:
    metrics_url = os.environ.get("CANTON_METRICS_URL", "http://localhost:10013/metrics")
    ledger = os.environ.get("CANTON_LEDGER_API", "localhost:5001")
    host, _, port = ledger.partition(":")
    port = int(port or "5001")

    checks = {
        "node_metrics_endpoint": check_http(metrics_url),
        "ledger_api_tcp": check_tcp(host, port),
    }

    passed = all(checks.values())
    report = {
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "remediation": {
            k: ("ok" if v else "endpoint unreachable — verify node is running and reachable")
            for k, v in checks.items()
        },
    }
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
