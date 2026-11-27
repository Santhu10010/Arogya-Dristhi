# AGENTS.md — Arogya Dristhi Project Rules

## Project summary

Arogya Dristhi is an educational and academic research prototype for health-risk estimation.
It has separate cardiovascular, diabetes, and lifestyle modules; it must not combine them into one score.
Users enter supported values manually or review and confirm values extracted from supported reports.
Outputs explain model behavior and limitations; they are not diagnoses, treatment advice, or causal claims.
This extracted demonstration uses a Streamlit client and a local Python/FastAPI service. Every displayed result is an **experimental academic-demo model score**, never a diagnosis, personal probability, future-risk estimate, treatment recommendation, or combined health score. The three modules remain independent.

## Source of truth

When documents conflict, use this priority order:

1. PRD.md
2. DESIGN.md
3. ARCHITECTURE.md
4. DATABASE.md
5. API.md

If a request conflicts with any source-of-truth file, stop and ask the user before proceeding.
Do not silently resolve conflicts by choosing a lower-priority document.

## DO

- Follow the documented folder structure in ARCHITECTURE.md.
- Follow the implementation roadmap in outputs/PLAN.md when it applies.
- Reuse existing UI components, styles, services, and utilities before adding new ones.
- Keep functions small and focused, with clear inputs and outputs.
- Add comments where logic is complex or where a safety, privacy, data-leakage, or model decision is not obvious.
- Handle loading, empty, validation, unavailable-model, and error states clearly.
- Keep cardiovascular, diabetes, and lifestyle schemas, preprocessing, models, and results separate.
- Validate user inputs against the active model's documented feature schema.
- Keep report parsing local and require the user to review and confirm extracted values.
- Keep user health inputs and uploaded reports temporary; do not log or persist them by default.
- Use only the colors, fonts, spacing, and component states defined in DESIGN.md.
- Keep model outputs, probabilities, explanations, and limitations aligned with the model contract.
- Make the app runnable after each implementation phase; missing evidence or artifacts must fail safely.
- Explain completed changes in a short final summary.

## DO NOT

- Do not change the approved technology stack without the user's approval.
- Do not add libraries or dependencies without asking the user first.
- Do not modify the database schema without updating outputs/DATABASE.md in the same change.
- Do not add routes without mapping each route to a PRD feature and a DATABASE.md table, or documenting an approved transient exception in outputs/API.md.
- Do not delete or rewrite working code unless the user explicitly asks.
- Do not hardcode secrets, credentials, tokens, or private data.
- Do not store user health inputs, uploaded reports, predictions, or explanations unless the PRD and privacy design are explicitly updated.
- Do not invent datasets, model metrics, citations, clinical claims, or user-facing predictions.
- Do not enable lifestyle prediction until its standalone target, suitable labeled dataset, leakage-safe evaluation, and release review are documented.
- Do not present an uncalibrated model score as a probability or a model output as a diagnosis.
- Do not combine domain outputs into a single health score.
- Do not add colors, fonts, or visual styles outside DESIGN.md.
- Do not add a database, HTTP API, accounts, remote hosting, or third-party runtime service to the MVP unless the source documents are updated and the user approves.

## Workflow

1. Read the applicable source-of-truth files and inspect the existing project structure.
2. Plan the change in small steps and identify dependencies or conflicts.
3. If the request conflicts with a source-of-truth file, stop and ask the user before coding.
4. Implement only the authorized scope, reusing existing patterns and keeping the app runnable.
5. Verify the changed behavior using the checks requested by the user or the relevant project plan.
6. Give a short summary of what changed and how it was verified.
