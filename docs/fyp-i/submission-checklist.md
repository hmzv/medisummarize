# FYP I submission checklist

Project **CS-FYP-1019**, MediSummarize AI. Supervisor: **Dr. Muhammad Yaseen Khan**. No co-supervisor. Prepared 9 November 2026.

The supplied proposal defines the academic scope. The three supplied university templates define the report structure. This checklist distinguishes prepared deliverables from acceptance items that still require evidence or human approval.

| Deliverable | Location | Status |
|---|---|---|
| Protected web prototype | `frontend/`, `backend/` | Implemented; component/backend tests pass; full browser walkthrough pending |
| Final report | `output/fyp-i/MediSummarize_AI_FYP-I_Final_Report.docx` | Prepared in supplied template; supervisor review pending |
| Software requirements specification | `output/fyp-i/MediSummarize_AI_FYP-I_SRS.docx` | 16 FRs, 12 NFRs, 8 use cases and traceability |
| Software design specification | `output/fyp-i/MediSummarize_AI_FYP-I_SDS.docx` | Architecture, schema dictionary, 14 design figures and traceability |
| Updated implementation defense | `output/fyp-i/MediSummarize_AI_FYP-I_Defense.pptx` | Prepared with current implementation and research limits |
| Synthetic dataset | `data/synthetic/` | A–H, nine manifest entries including G1/G2; labeled fictional |
| Reproducible evaluation | `scripts/evaluate.py` | Corrected chunk retrieval versus full-text baseline |
| Evaluation evidence | `output/fyp-i/evaluation/` | Verified OCR, original summarization pilot, and follow-up on the same cases |
| Demo and configuration | README, `docs/demo-script.md`, `.env.example` | Included; real secrets excluded |
| FYP II plan | `docs/fyp-ii-roadmap.md` and final report | Documented |

Before declaring FYP I fully complete:

1. Follow the [GPU setup guide](gpu-demo.md) and rehearse register → record → browser file selection → extraction → live generation → citation → source page → text/JSON download. Verify desktop and mobile widths, keyboard navigation, and saved-output recovery.
2. Document the semantic embedding and clinical document-classification limitations. Current defaults are lexical hashing and exact NumPy cosine, with file-kind detection. Date and clinical-field normalization are incomplete.
3. Review the editable submission documents and refresh Word fields after edits (Ctrl+A, F9).

Follow the department's declaration, similarity check and sign-off requirements for formal submission.

PostgreSQL, FAISS, Docker, encrypted storage, production TLS, role-based permissions, audit events, durable jobs and model adaptation are not prerequisites for the current local mock demonstration. Their intended delivery and any changed FYP I expectations must follow the agreed scope.
