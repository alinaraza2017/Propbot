# Benchmark harness (QUA-1, QUA-2, QUA-3)

The harness only measures. The benchmark RFPs (at least 20 from at least three clients), the
section labels, the checklist answer keys and the QUA-3 cases are prepared by the team. Report
numbers only from the `run.json` of a results folder.

Run the commands in the backend image, where the local models and the rule files are available.
Mount a folder that holds the benchmark data. The results are written into the same folder:

```bash
docker compose run --rm --entrypoint python -v "$PWD/benchmark:/benchmark" backend \
    -m evaluation --results-dir /benchmark/results <command> ...
```

Each measurement creates `<results-dir>/<UTC timestamp>-qua1|qua2|qua3/`. Its `run.json` holds
the measure, the start and end time, the SHA-256 of every input file, the model names, the
downloaded Hugging Face revisions, the spaCy pipeline and package versions, a SHA-256 of every
rule file in `backend/config/`, the relevant settings and the summary.

## 1. Export sections for labelling (QUA-1 input)

```bash
python -m evaluation export-sections /benchmark/rfps/*.pdf /benchmark/rfps/*.docx --output /benchmark/sections.csv
```

This uses the production text extraction, client-format detection and splitter. Columns:
`rfp_file, position, page, heading, text, category`. `text` is cut to `classifier_input_chars`,
because the classifier never reads further. Fill `category` with one of `technical`,
`commercial`, `financial`, `legal` or `presales` (any letter case). Leave it empty to skip a row.

## 2. QUA-1 – section classification

```bash
python -m evaluation --results-dir /benchmark/results qua1 /benchmark/sections.csv
```

Classifies the labelled sections with the production zero-shot classifier (heading + text, as in
parsing). Writes `predictions.csv`, `confusion_matrix.csv` and `confusion_matrix.png`. The summary
gives sections and RFPs tested, accuracy, macro-F1 and precision/recall/F1/support per category,
compared with the targets (accuracy ≥ 0.85, macro-F1 ≥ 0.75). Macro-F1 averages over the
categories that occur in the labels or the predictions; a category with no correct prediction
scores 0.

## 3. QUA-2 – checklist extraction

```bash
python -m evaluation --results-dir /benchmark/results qua2 --rfp-dir /benchmark/rfps --answer-key /benchmark/answer_key.csv
```

`answer_key.csv` has the columns `rfp_file, document_name` and one row per required document.
An entry may list several accepted names separated by `|` (for example
`Company profile|Corporate profile`). Each RFP goes through parsing stage 1 (split and classify)
and the production checklist extractor (GPT-4o-mini, so `PROPBOT_OPENAI_API_KEY` must be set).

Matching rule: both names are reduced with `DocumentName.key()`, which lower-cases them and
replaces every run of characters other than letters and digits with one space. An extracted
item matches an entry when its key equals the key of the entry or of one of its alternatives.
Each entry and each item is used at most once, taking the entries in answer-key order.

Writes `per_rfp.csv` (recall, precision per RFP) and `items.csv` (matched, missed, extra). The
summary gives the mean and pooled recall and precision, the number of RFPs meeting the per-RFP
targets (recall ≥ 0.90, precision ≥ 0.80) and the OpenAI tokens used.

## 4. QUA-3 – rule-based ratings

```bash
python -m evaluation --results-dir /benchmark/results qua3 --cases /benchmark/qua3_cases.csv --specifications /benchmark/qua3_specs.csv
```

`qua3_cases.csv` has the columns `case_id, requirement_text, vendor, model_number,
expected_rating` (FC, PC or NC). The specifications use the same CSV or JSON format as
`python -m app.cli import-specifications`. Each requirement is parsed by the production
ConstraintParser and rated by `Constraint.evaluate` with `PROPBOT_PC_TOLERANCE`. A requirement
that does not parse into a constraint is not rule-evaluated: it is listed under
`not_parsed_as_constraint` and left out of the agreement. Writes `cases.csv` and the confusion
matrix (CSV and PNG). The summary gives the agreement against the target (≥ 0.90).

## 5. Benchmark data preparation

`python -m evaluation.benchmark_data <command>` prepares the files the commands above read. It needs
PyMuPDF, python-docx and the backend settings, but no model and no API key; the commands and the
labelling rules are described in `docs/implementation/chapter4_notes.md` (section 4) and
`docs/implementation/labelling_guide.md`. A labelling sheet written by `export-labelling-sections`
can be passed to `qua1` unchanged once its `category` column is filled.
