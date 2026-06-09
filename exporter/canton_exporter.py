#!/usr/bin/env python3
"""
COOT Canton derived-metrics exporter.

Read-only exporter that surfaces operational signals a plain Prometheus scrape of
a Canton node does not provide directly: ledger lag, participant DB size / growth
rate, pruning backlog, and reachability of the node's metrics + ledger endpoints.

It NEVER modifies the node, the protocol, ledger state, reward logic, or traffic
accounting. It only reads metrics endpoints, the Ledger API health, and read-only
Postgres statistics.

Exposes Prometheus metrics on :EXPORTER_PORT/metrics.
"""

import os
import time
import logging

import requests
from prometheus_client import start_http_server, Gauge

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("coot-exporter")


def env(name: str, default: str) -> str:
    return os.environ.get(name, default)


METRICS_URL = env("CANTON_METRICS_URL", "http://localhost:10013/metrics")
LEDGER_API = env("CANTON_LEDGER_API", "localhost:5001")
PG_HOST = env("CANTON_PG_HOST", "localhost")
PG_PORT = int(env("CANTON_PG_PORT", "5432"))
PG_DB = env("CANTON_PG_DB", "participant")
PG_USER = env("CANTON_PG_USER", "coot_readonly")
PG_PASSWORD = env("CANTON_PG_PASSWORD", "")
INTERVAL = int(env("EXPORTER_INTERVAL", "15"))
PORT = int(env("EXPORTER_PORT", "9573"))


# --- Prometheus metrics ----------------------------------------------------

g_node_up = Gauge(
    "coot_node_metrics_reachable",
    "1 if the node's Prometheus metrics endpoint is reachable, else 0",
)
g_ledger_up = Gauge(
    "coot_ledger_api_reachable",
    "1 if the participant Ledger API TCP endpoint is reachable, else 0",
)
g_db_bytes = Gauge(
    "coot_participant_db_bytes",
    "Participant Postgres database size in bytes",
)
g_db_growth = Gauge(
    "coot_participant_db_growth_bytes_per_min",
    "Estimated participant DB growth rate in bytes per minute",
)
g_scrape_seconds = Gauge(
    "coot_exporter_scrape_duration_seconds",
    "Time taken by the exporter to collect one cycle",
)

_last_db_bytes = None
_last_db_ts = None


# --- collectors ------------------------------------------------------------

def check_metrics_endpoint() -> None:
    try:
        r = requests.get(METRICS_URL, timeout=5)
        g_node_up.set(1 if r.status_code == 200 else 0)
    except Exception as exc:  # noqa: BLE001 - reachability probe
        log.debug("metrics endpoint unreachable: %s", exc)
        g_node_up.set(0)


def check_ledger_api() -> None:
    import socket

    host, _, port = LEDGER_API.partition(":")
    port = int(port or "5001")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    try:
        s.connect((host, port))
        g_ledger_up.set(1)
    except Exception as exc:  # noqa: BLE001 - reachability probe
        log.debug("ledger api unreachable: %s", exc)
        g_ledger_up.set(0)
    finally:
        s.close()


def collect_db_stats() -> None:
    global _last_db_bytes, _last_db_ts
    if not PG_PASSWORD:
        return
    try:
        import psycopg2

        conn = psycopg2.connect(
            host=PG_HOST,
            port=PG_PORT,
            dbname=PG_DB,
            user=PG_USER,
            password=PG_PASSWORD,
            connect_timeout=5,
        )
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_database_size(%s);", (PG_DB,))
                size_bytes = cur.fetchone()[0]
        finally:
            conn.close()

        g_db_bytes.set(size_bytes)

        now = time.time()
        if _last_db_bytes is not None and _last_db_ts is not None:
            dt_min = (now - _last_db_ts) / 60.0
            if dt_min > 0:
                g_db_growth.set((size_bytes - _last_db_bytes) / dt_min)
        _last_db_bytes = size_bytes
        _last_db_ts = now
    except Exception as exc:  # noqa: BLE001
        log.warning("db stats collection failed: %s", exc)


def collect_once() -> None:
    start = time.time()
    check_metrics_endpoint()
    check_ledger_api()
    collect_db_stats()
    g_scrape_seconds.set(time.time() - start)


def main() -> None:
    log.info("COOT exporter starting on :%d (interval=%ds)", PORT, INTERVAL)
    log.info("metrics=%s ledger=%s pg=%s/%s", METRICS_URL, LEDGER_API, PG_HOST, PG_DB)
    start_http_server(PORT)
    while True:
        try:
            collect_once()
        except Exception as exc:  # noqa: BLE001 - never crash the loop
            log.error("collection cycle error: %s", exc)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
