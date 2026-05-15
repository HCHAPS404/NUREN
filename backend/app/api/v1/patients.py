"""Patients endpoints — create, fetch, list with country_code resolution."""

from __future__ import annotations

import re
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


class PatientCreate(BaseModel):
    document_id: str = Field(description="Government ID or document number (used for country detection)")
    age_range: str = Field(description="Age bucket e.g. '60-70'", examples=["60-70"])
    biological_sex: Literal["M", "F", "O", "U"]
    country_code_override: str | None = Field(None, max_length=2)
    comorbidity_score: int = 0


class PatientRead(BaseModel):
    patient_token: str
    country_code: str
    age_range: str | None
    biological_sex: str | None
    comorbidity_score: int


def resolve_country_code(document_id: str, override: str | None) -> str:
    """Determines country_code from document patterns; falls back to default."""
    if override and len(override) == 2:
        return override.upper()
    doc = document_id.strip()
    if re.match(r"^\d{8,10}$", doc):
        return "CO"
    if re.match(r"^\d{3}-\d{2}-\d{4}$", doc):
        return "US"
    if re.match(r"^\d{3}\.\d{3}\.\d{3}-\d{2}$", doc):
        return "BR"
    if re.match(r"^[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]{2}$", doc):
        return "MX"
    return settings.DEFAULT_COUNTRY_CODE


@router.post("/", response_model=PatientRead, status_code=201)
async def create_patient(
    body: PatientCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["paramedic", "nurse", "doctor"])),
) -> PatientRead:
    country = resolve_country_code(body.document_id, body.country_code_override)
    encrypted = body.document_id.encode("utf-8")  # NOTE: real impl uses AES-256-GCM
    token = str(uuid.uuid4())
    await db.execute(
        text(
            """
            INSERT INTO patients
                (patient_token, country_code, encrypted_identity, age_range,
                 biological_sex, comorbidity_score)
            VALUES (:t, :c, :e, :a, :s, :cs)
            """
        ),
        {
            "t": token,
            "c": country,
            "e": encrypted,
            "a": body.age_range,
            "s": body.biological_sex,
            "cs": body.comorbidity_score,
        },
    )
    await db.commit()
    return PatientRead(
        patient_token=token,
        country_code=country,
        age_range=body.age_range,
        biological_sex=body.biological_sex,
        comorbidity_score=body.comorbidity_score,
    )


@router.get("/{patient_token}", response_model=PatientRead)
async def get_patient(
    patient_token: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["paramedic", "nurse", "doctor"])),
) -> PatientRead:
    row = (
        await db.execute(
            text(
                "SELECT patient_token, country_code, age_range, biological_sex, comorbidity_score "
                "FROM patients WHERE patient_token = :t"
            ),
            {"t": patient_token},
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return PatientRead(
        patient_token=str(row.patient_token),
        country_code=row.country_code,
        age_range=row.age_range,
        biological_sex=row.biological_sex,
        comorbidity_score=row.comorbidity_score or 0,
    )


@router.get("/")
async def list_patients(
    country_code: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["nurse", "doctor", "admin"])),
) -> list[PatientRead]:
    q = (
        "SELECT patient_token, country_code, age_range, biological_sex, comorbidity_score "
        "FROM patients "
    )
    params: dict[str, object] = {"l": min(limit, 200)}
    if country_code:
        q += "WHERE country_code = :c ORDER BY created_at DESC LIMIT :l"
        params["c"] = country_code.upper()
    else:
        q += "ORDER BY created_at DESC LIMIT :l"
    rows = (await db.execute(text(q), params)).fetchall()
    return [
        PatientRead(
            patient_token=str(r.patient_token),
            country_code=r.country_code,
            age_range=r.age_range,
            biological_sex=r.biological_sex,
            comorbidity_score=r.comorbidity_score or 0,
        )
        for r in rows
    ]
