# Mathlytic benchmark report (benchmark-v1)

A small hand-written benchmark of student attempts (correct steps, equivalent answer forms, edge cases and injected errors). It tests the whole checking chain: SymPy maths check, mistake-type model, step links and first-error detection. It is a regression test, not a claim about real students: the cases were written by the team, so a high score shows the checks work on these cases only.

- Cases: 24
- Step outcome accuracy: **33/33 (100%)**
- First-error identification: **24/24 (100%)** of attempts
- Error relation (first / propagated / independent / follow-on) accuracy: **33/33 (100%)** of steps
- Mistake-type accuracy on basic-rules injected errors: **7/7 (100%)** (0 left as Uncertain because the model was not confident)

## Step outcome accuracy by case type

| Tag | Steps right |
|---|---|
| chain_rule | 3/3 (100%) |
| constant_multiple | 1/1 (100%) |
| correct | 5/5 (100%) |
| correct_after_error | 2/2 (100%) |
| dropped_term | 1/1 (100%) |
| equivalent_form | 5/5 (100%) |
| exponential | 2/2 (100%) |
| factored | 1/1 (100%) |
| follow_on | 2/2 (100%) |
| incomplete | 4/4 (100%) |
| independent | 3/3 (100%) |
| injected_error | 10/10 (100%) |
| missed_inner_derivative | 1/1 (100%) |
| power_coefficient | 1/1 (100%) |
| power_exponent | 1/1 (100%) |
| product_rule | 4/4 (100%) |
| propagation | 2/2 (100%) |
| quotient_rule | 3/3 (100%) |
| radical | 2/2 (100%) |
| recovery | 3/3 (100%) |
| rewrite | 3/3 (100%) |
| sign | 2/2 (100%) |

## Misses

None.

## Limits

- Only single-variable differentiation; mistake-type naming only for basic rules.
- A restated wrong value is only recognised when it is mathematically equal to the earlier wrong step.
- First-error detection never claims more than the links show: a different wrong value after a wrong step is reported as "may follow from it or be new".
