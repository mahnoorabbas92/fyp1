# Mathlytic: error taxonomy, labelling guide and dataset statement (FYP-I)

## 1. Supported scope in FYP-I
Mistake-type diagnosis (the trained model) covers **basic rules**: constants, powers (including negative and fractional
exponents), constant multiples, and sums/differences. Other single-variable questions (product, quotient, chain, trig,
exponential, logarithmic) are still **checked by SymPy** (correct / incomplete / incorrect), but Mathlytic does not name
the mistake type. It says so instead of guessing.

## 2. Step outcomes
| Outcome | Meaning | Decided by |
|---|---|---|
| Correct | Equal to the reference derivative and fully differentiated | SymPy |
| Incomplete | Equal to the reference derivative but still contains d/dx | SymPy |
| Incorrect | Not equal to the reference derivative | SymPy |
| Uncertain | Equality could not be decided in time, or the model is below its confidence threshold for the mistake type | SymPy / model |

## 3. Error taxonomy (model labels)
| Label | Student-facing title | Typical example for y = 3x^4 - 2x + 7 | Proposal category it maps to |
|---|---|---|---|
| power_exponent | Exponent not reduced | 12x^4 - 2 | Power-rule errors |
| power_coefficient | Forgot to multiply by the exponent | 3x^3 - 2 | Power-rule errors |
| constant_term | Constant not turned into 0 | 12x^3 - 2 + 7 | Rule selection / constant rule |
| constant_multiple | Dropped the number in front | 4x^3 - 2 | Constant-multiple rule |
| sign_error | Sign error | 12x^3 + 2 | Sign mistakes |
| dropped_term | A term is missing | 12x^3 | Sum/difference rule |

Proposal categories **not yet modelled** (planned for FYP-II, together with the rules they belong to): missed chain-rule
factor, product/quotient-rule errors, trigonometric/logarithmic derivative errors, simplification errors, and
incorrect rule selection for combined rules.

## 4. Step-relation roles (first-error detection)
Every step is saved with the earlier steps it depends on (`link_type`, `depends_on`):
`same_value` (equal to earlier step(s): a restatement or simplification), `continues` (new work built on the previous
usable step), `start`. Uncertain steps and final answers are never used as a base.

| Role | Rule |
|---|---|
| first_error | Earliest incorrect step |
| propagated_error | Incorrect and equal to an earlier incorrect step: a consequence, not a new mistake |
| independent_error | Incorrect, built on a step that was not incorrect (the student had recovered): a new mistake |
| follow_on_error | Incorrect, built on an incorrect step but with a different value: may follow from it or be new; Mathlytic says it cannot tell |

## 5. Dataset: source, mapping and quality control
**Source (honest statement).** No external labelled dataset of student differentiation steps was used. Candidate public
datasets were not found/assessed in this phase, so the training data is **generated** by `ml/generate_dataset.py`:
700 generated problems (13,140 steps) plus the 30 problem-bank problems (383 steps) = 13,523 labelled steps. If a real
source is later found, it is mapped to the same structure (below) and assessed for coverage, label quality and
permission for academic use before it is added.

**Record structure** (`ml/data/steps_basic_rules.csv`): `example_id`, `group` (problem template, used to split), `source`
(generated or bank), `problem`, `reference`, `step`, `label`.

**Labelling rules**
1. A step labelled *correct* must equal the reference derivative and contain no d/dx.
2. A step labelled *incomplete* must equal the reference derivative and still contain d/dx.
3. A step labelled with a mistake type must be mathematically **different** from the reference (SymPy-verified).
4. A step that could carry two labels is thrown away rather than labelled.
5. The reference answer is never a prediction-time feature unless it only supports a comparison feature
   (see `app/step_features.py`).

**Splitting.** 70% / 15% / 15% train/validation/test, grouped by problem so steps from one problem never sit on both sides.
The 30 bank problems are an extra check.

## 6. Limitations to state in the report and demo
- The data are generated from templates, so the held-out score (macro-F1 about 0.99) measures how well the model learns
  these templates. It is **not** evidence of accuracy on real student writing.
- Real students write messier steps (missing brackets, mixed notation); those can fall to Uncertain.
- The hand-written benchmark (`ml/benchmark/benchmark_v1.json`, report in `ml/reports/benchmark.md`) is a regression
  test written by the team, not an independent test set.
- No real-student pilot was run. A pilot would need university approval and participant consent (proposal, section 7.2).
- First-error detection recognises a repeated wrong value only when it is mathematically equal to the earlier wrong step.

## 7. Diagrams
`docs/diagrams/`: `er-diagram.png`, `use-case.png`, `activity-solve.png`, `activity-share.png` (Mermaid sources `.mmd` beside them).
Problems live in `backend/app/data/problems_basic_rules.json`, not in the database.
