# MediSummarize AI

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

FYP I demonstrators and reviewers examining a medical-document summarization prototype. The source-review workflow is intended for people checking extracted medical text and summaries.

## Product Purpose

Bring together a patient's clinical documents, check the extracted text, and review a draft summary against its cited sources. The current release tests the workflow with sample records. Future use with patient data requires approval, privacy safeguards, and clinical validation.

## Operating Context

Existing React/TypeScript frontend and FastAPI backend. Users sign in, create isolated patient records, upload documents, inspect OCR text, generate summaries, and open cited source pages. Experiments are conducted externally and their results should be visible in the application.

## Capabilities and Constraints

Preserve authorization, upload validation, record isolation, source review, retry behavior, and exports. Tesseract handles printed scans, and an optional TrOCR checkpoint can process likely handwriting crops. Full-page handwriting still needs evaluation. The local demo labels mock results. The Kaggle studies supply the measured results.

## Brand Commitments

Keep the name MediSummarize AI. The user requested a frontend redesign, image mockups before implementation, and design options to choose from.

## Evidence on Hand

The FYP I package records the current workflow, the Kaggle summarization comparison, and the handwriting crop benchmark. Use the included sample records for development and demonstrations.

## Product Principles

- Keep sources visible and easy to check.
- Distinguish extracted text, generated summaries, and measured results.
- Report processing failures and unrun experiments honestly.
- Keep Kaggle training separate from everyday document review.

## Open Decisions

The user approved Clinical clarity (B), original split-review layout, then explicitly chose a code-led build with the image as a visual guide and no strict matching gates. The implemented Experiments view imports owner-scoped aggregate JSON, distinguishes validation/test splits, and displays planned models without invented scores. Real-model quality and whole-page handwriting recognition remain open research questions.
