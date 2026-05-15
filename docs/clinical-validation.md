# Clinical Validation & Regulatory Roadmap

> NUREN is currently a **Clinical Decision Support (CDS) tool**, not a
> diagnostic medical device. It must be marketed and used accordingly.

## Current legal positioning

- USA — Software functions excluded from FDA medical device definition under
  21 CFR 820 when used only for clinician decision support and the clinician
  can independently review the basis for the recommendation. NUREN meets this
  test thanks to the ValidationAgent + visible RAG sources + human-in-the-loop
  enforcement.
- EU — Article 2(1) of MDR 2017/745: NUREN's outputs are not "specifically
  intended for a medical purpose" in the regulatory sense as long as they
  remain advisory.
- Colombia — Decreto 4725 / Resolución 2229 categoriza este uso como apoyo
  clínico no-diagnóstico.

## Pre-clearance product safeguards (already implemented)

- Every diagnostic suggestion is graded E1-E4 by `ValidationAgent`.
- E4-graded outputs are auto-blocked before reaching the physician.
- Definitive diagnostic language (e.g. "the patient has X") is flagged by
  the Lobster Trap `diagnostic_assertion_guard` policy.
- All AI suggestions and physician actions are logged in `ai_decision_log`
  with a 7-year retention (Colombia Resolución 1995/1999 minimum).

## Roadmap to certification

| Path | Estimated cost | Timeline |
|---|---|---|
| FDA 510(k) (USA) | USD 100K-300K | 12-18 months |
| FDA De Novo (novel category) | USD 200K-500K | 18-36 months |
| MDR Class IIa (EU) | EUR 150K-400K | 18-30 months |
| INVIMA dispositivo médico (Colombia) | USD 30K-80K | 6-12 months |

## Required prospective studies

- 200+ patients per country before submitting any certification.
- Independent validation against board-certified ER physician judgement.
- Bias audits stratified by age, sex, and ethnicity.
