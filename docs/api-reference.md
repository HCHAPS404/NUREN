# NUREN — API Reference (summary)

Full interactive docs at <http://localhost:8000/api/docs> when the backend is running.

## Authentication

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/auth/login` | username + password → access + refresh tokens |
| POST | `/api/v1/auth/mfa/verify` | TOTP code → MFA-confirmed access token |
| POST | `/api/v1/auth/mfa/enroll` | Generate TOTP secret + provisioning URI |
| POST | `/api/v1/auth/refresh` | Refresh token → new access token |

## Patients

| Method | Path | Roles |
|---|---|---|
| POST | `/api/v1/patients/` | paramedic, nurse, doctor |
| GET | `/api/v1/patients/{token}` | paramedic, nurse, doctor |
| GET | `/api/v1/patients/` | nurse, doctor, admin |

## Triage (active, Stage 2)

| Method | Path | Roles |
|---|---|---|
| POST | `/api/v1/triage/analyze` | nurse, doctor, paramedic |
| GET | `/api/v1/triage/queue` | nurse, doctor |
| PATCH | `/api/v1/triage/{case_id}/priority` | nurse, doctor |
| WS | `/api/v1/triage/ws/queue` | nurse, doctor |

## Ambulance (pre-triage, Stage 1)

| Method | Path | Roles |
|---|---|---|
| POST | `/api/v1/ambulance/case` | paramedic |
| POST | `/api/v1/ambulance/sync` | paramedic |
| GET | `/api/v1/ambulance/routing` | (public during dev) |

## Ward (post-triage, Stage 3)

| Method | Path | Roles |
|---|---|---|
| GET | `/api/v1/ward/{token}/vitals` | nurse, doctor |
| GET | `/api/v1/ward/{token}/timeseries` | nurse, doctor |
| GET | `/api/v1/ward/{token}/news2` | nurse, doctor |
| POST | `/api/v1/ward/{token}/predict` | nurse, doctor |
| WS | `/api/v1/ward/ws/vitals/{token}` | (auth at handshake) |

## Agents (debug + direct invocation)

| Method | Path | Roles |
|---|---|---|
| POST | `/api/v1/agents/coordinator/run` | doctor, nurse, paramedic, admin |
| GET | `/api/v1/agents/list` | (open) |

## FHIR R4

| Method | Path | Roles |
|---|---|---|
| GET | `/api/v1/fhir/{resource_type}/{id}` | nurse, doctor, admin |
| POST | `/api/v1/fhir/{resource_type}` | doctor, nurse |
| GET | `/api/v1/fhir/Patient/{token}/$everything` | doctor, nurse |

## Voice

| Method | Path | Roles |
|---|---|---|
| POST | `/api/v1/voice/record` | doctor |
| POST | `/api/v1/voice/transcribe` | doctor |
| POST | `/api/v1/voice/soap` | doctor |

## Governance

| Method | Path | Roles |
|---|---|---|
| GET | `/api/v1/governance/metrics` | admin, auditor, doctor |
| GET | `/api/v1/governance/audit/recent` | admin, auditor |
| GET | `/api/v1/governance/decisions` | admin, auditor, doctor |

## Gamification

| Method | Path | Roles |
|---|---|---|
| GET | `/api/v1/gamification/me` | nurse, doctor, paramedic |
| GET | `/api/v1/gamification/team` | nurse, doctor |

## Admin

| Method | Path | Roles |
|---|---|---|
| POST | `/api/v1/admin/users` | admin |
| GET | `/api/v1/admin/users` | admin, auditor |
| GET | `/api/v1/admin/system/health` | admin |
