# IT Help Desk Test Results

**Run date:** December 18, 2026  
**Scope:** Backend and frontend automated tests, frontend production build, and live application health checks.

## Summary

The automated tests and frontend build passed. On the follow-up live check, both the Flask API and PostgreSQL were connected and responding successfully.

## Automated test results

| Test group | Result | Command |
| --- | --- | --- |
| Backend unit tests | **PASS — 24 tests** | `py -m unittest discover -s backend\tests -t .` |
| Frontend-serving tests | **PASS — 4 tests** | `py -m unittest discover -s frontend\tests` |
| Frontend input-validation tests | **PASS — 9 tests** | `py -m pytest frontend\test_authentication.py frontend\test_tickets.py` |
| Frontend production build | **PASS** | From `frontend`: `npm.cmd run build` |

**Automated tests passed:** 37.

The raw command output, including exit codes and live endpoint responses, is in [test-run.log](./test-run.log). The backend tests intentionally simulate a failed database connection to verify the API returns the expected error; that test logs an error message but passes.

## Live health checks

| Check | Result | Details |
| --- | --- | --- |
| Flask API (`GET /api/health`) | **PASS** | HTTP 200; `{"status":"ok"}` |
| PostgreSQL (`GET /api/health/database`) | **PASS** | HTTP 200; `{"database":"connected","status":"ok"}`. The check runs `SELECT 1`. |
| Help Desk UI | **PASS** | Loaded in the browser and displayed the infrastructure health panel. |

The refreshed UI showed **2/2 services online** and recorded successful checks for both services. The screenshot records the live dashboard and response-time history: [Live health-check screenshot](./live-health-check.png).

## Limitations

- The standalone Selenium browser test (`frontend/test_selenium.py`) was not run because Selenium and a configured browser driver are not installed.
- The checks verify health endpoints, unit-tested behaviors, and the production build; they do not represent a full manual test of every role-based ticket workflow.
