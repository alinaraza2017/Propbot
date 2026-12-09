# Labelling guide for the benchmark (QUA-1, QUA-2, QUA-3)

Everything in quotation marks is copied from `docs/requirements/PropBot_SRS_Ch1_Ch2.md`. Where the SRS says nothing, this guide says so and the team decides **once, before labelling starts**, and writes the decision at the end of this file. No rule below is invented.

Labelling workflow: two labellers fill their own copy (`…_A.csv`, `…_B.csv`), the agreement check lists the differences, the two resolve them, and the resolved file is the benchmark file (commands in `progress.md`). Labels are filled by the team only; the harness never writes them.

## 1. Section categories (QUA-1, file `data/labels/sections/<rfp_id>_sections.csv`)

**FR-1.3:** "The system shall classify every extracted section into one of five categories (technical, commercial, financial, legal, presales) using a zero-shot classification pipeline built on the facebook/bart-large-mnli model."
**Business rule:** "Exactly five fixed classification categories."
**QUA-1:** "RFP section classification shall achieve at least 85% accuracy and a macro-averaged F1 score of at least 0.75 across the five categories, reported together with the per-category recall and the number of sections tested (NFR-1.1). Misclassified sections are corrected by the engineer (FR-1.8)."
**FR-1.8:** "The engineer shall be able to manually correct or re-label any misclassified section through the UI."

Fill the `category` column with exactly one of `technical`, `commercial`, `financial`, `legal`, `presales` (any letter case). Leave it empty to skip a section; skipped sections are not counted.

The SRS gives no further definition of the five categories. Descriptive words used elsewhere in the SRS: "sorts every section into the right category (technical, commercial, financial, legal, or presales)" and "pulls out technical specifications, equipment requirements, and submission document requirements in one pass". The model's own label wording is in `backend/config/section_labels.json`; **do not use it as the definition of a correct label**, it is the thing being measured.

*Team decision needed (write below):* what to do with sections that mix categories, sections that are only a table-of-contents line or a page header, and sections with no body text.

Columns of the sheet: `section_id` (number of the section in the RFP), `heading`, `text_start` (first 300 characters), `page`, `category` (yours). The columns `rfp_file`, `position` and `text` after them are read by `qua1`; do not edit them.

## 2. Checklist answer key (QUA-2, file `data/labels/checklist/<rfp_id>_checklist.csv`)

One row per required submission document of the RFP; columns `document_name`, `mandatory`, `page`.

**FR-2.1:** "The system shall extract all submission document requirements from parsed RFP text using GPT-4o-mini with a structured JSON output prompt, returning document_name, mandatory (true/false), and responsible_team."
**FR-2.2:** "The system shall classify each item as mandatory or optional using modal verb detection via the spaCy en_core_web_trf dependency parser."
**Business rule of FR-2.2:** "'shall' / 'must' map to mandatory; 'may' maps to optional; 'should' maps to mandatory by default, because a missing expected document can cost marks or lead to rejection. The engineer can change the classification of any item."
**QUA-2:** "Submission checklist extraction shall find at least 90% of the documents listed in the answer key of each benchmark RFP (recall ≥ 0.90), and at least 80% of the items it extracts shall be genuine submission documents (precision ≥ 0.80) (BO-3)."

What counts as a submission document: the SRS only says "submission document requirements" (FR-2.1), "the required submission documents" (Manage Checklist, use-case table) and "genuine submission documents" (QUA-2). It gives no list and no test for borderline items.

*Team decision needed (write below):* whether to include items such as the bid security instrument, sample forms to be filled and returned, certificates, price schedules and the technical proposal itself; how to write two names for the same document (write them as one row; `qua2` accepts alternatives separated by `|`, e.g. `Company profile|Corporate profile`).

`mandatory`: write `true` or `false` following the FR-2.2 rule above, from the modal verb of the RFP sentence. `page`: the page of the RFP where the requirement is written (PDF page number).

## 3. Compliance ratings (QUA-3, file `data/labels/compliance_cases.csv`)

Columns `case_id`, `rfp_id`, `requirement_text`, `model_id`, `expected_rating`, `labeller_note`. One case is one numeric or boolean requirement of an RFP rated against one model whose specification is in `data/specs/specifications.csv` (use the rows marked `verified`). Write `FC`, `PC` or `NC`.

**FR-3.3:** "The system shall convert each numeric or boolean RFP requirement into a structured constraint (parameter, operator, value, unit) and evaluate it against the model's specification using rule-based comparison with unit normalisation, assigning FC, PC or NC."
**Business rule of FR-3.3:** "FC if the constraint is fully satisfied. PC if a numeric value falls short of the required value by no more than a tolerance (default 10%, configurable in system settings), or if the requirement is met only through an optional module or licence. NC if unsatisfied beyond the tolerance or if the parameter is missing from the specification."
**FR-3.4:** "The system shall calculate and display the overall compliance percentage for each proposed model as (FC count + 0.5 × PC count) / total compliance rows evaluated for that model × 100, where each evaluated requirement produces one compliance row." Business rule: "Fixed scoring formula; calculated separately for each compared model (FR-3.8)."
**QUA-3:** "For numeric and boolean requirements evaluated by rules (FR-3.3), at least 90% of FC/PC/NC ratings shall match the engineer-labelled answer key, given correct specification data (LI-9)."

How to apply the rules by hand:

- Compare the requirement with the **verified** specification value only, after converting both to the same unit (for example 1 Tbps = 1000 Gbps).
- FC: the model meets the requirement.
- PC: the model is short by at most the tolerance (default 10 %; the value in force is `PROPBOT_PC_TOLERANCE`, see `.env.example`), or the requirement is met only with an optional module or licence (the `condition` column of the specification says "optional …").
- NC: the model is short by more than the tolerance, or the parameter is not in the specification.
- Cases with a requirement that is neither numeric nor boolean are out of scope for QUA-3 (FR-3.3 covers "each numeric or boolean RFP requirement").

The SRS does not say how the tolerance is measured for "maximum" requirements (for example "latency at most 2 µs") nor how to rate a requirement that names several parameters at once.

*Team decision needed (write below):* the tolerance direction for "at most" requirements, and one parameter per case (recommended: split a requirement with two numbers into two cases).

## Decisions of the team (fill in before labelling)

| # | Question | Decision | Date |
|---|---|---|---|
| 1 | Mixed, table-of-contents, header-only and empty sections (section 1) | | |
| 2 | Borderline submission documents (section 2) | | |
| 3 | Tolerance for "at most" requirements; one parameter per case (section 3) | | |
