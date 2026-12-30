# Mathlytic step classifier: evaluation report

- Model version: `basic-rules-20261102-0944`
- Trained: 2026-11-02 09:46 UTC on Python 3.13.17, scikit-learn 1.9.1
- Scope: basic rules (constant, power incl. negative and fractional exponents, constant multiple, sum/difference)
- Dataset: 13523 labelled steps (13140 from 700 generated problems, 383 from the 30 problem-bank problems)
- Split (generated problems, grouped by problem): train 9219, validation 1988, test 1933 steps

## Model selection (validation set)

| Features | Model | Validation macro-F1 | Validation accuracy |
|---|---|---|---|
| step + problem text only | Logistic Regression (C=1) | 0.582 | 0.607 |
| step + problem text only | Logistic Regression (C=16) | 0.682 | 0.683 |
| step + problem text only | Linear SVM (C=0.5) | 0.674 | 0.667 |
| step + problem text only | Linear SVM (C=2) | 0.689 | 0.685 |
| step + context | Logistic Regression (C=1) | 0.919 | 0.932 |
| step + context | Logistic Regression (C=16) | 0.941 | 0.953 |
| step + context | Linear SVM (C=0.5) | 0.931 | 0.940 |
| step + context | Linear SVM (C=2) | 0.938 | 0.949 |
| step + context + comparisons | Logistic Regression (C=1) | 0.991 | 0.992 |
| step + context + comparisons | Logistic Regression (C=16) | 0.992 | 0.993 |
| step + context + comparisons | Linear SVM (C=0.5) | 0.992 | 0.993 |
| step + context + comparisons | Linear SVM (C=2) | 0.993 | 0.994 |

**Chosen:** Linear SVM (C=2) with 'step + context + comparisons' features.
**Confidence threshold:** 0.80: the lowest threshold reaching 98% accuracy on confident validation predictions, with a safety floor of 0.80 because validation steps contain one mistake each while real steps can be messier. Below it the app shows *Uncertain* instead of a mistake type.

Trade-off on the validation set (higher threshold = fewer answers, but more of them right):

| Threshold | Steps the model answers | Accuracy on those |
|---|---|---|
| 0.3 | 100.0% | 99.4% |
| 0.5 | 100.0% | 99.4% |
| 0.6 | 99.4% | 99.7% |
| 0.7 | 98.6% | 99.8% |
| 0.8 | 98.1% | 99.9% |
| 0.9 | 97.4% | 99.9% |

## Results on the held-out test set (unseen generated problems)

- Accuracy: **0.991**, macro-F1: **0.990** (1933 steps)
- At the threshold: the model is confident on 98.1% of steps, and 99.9% of those are right

```
                   precision    recall  f1-score   support

          correct      1.000     1.000     1.000       420
       incomplete      1.000     1.000     1.000       268
   power_exponent      1.000     1.000     1.000       258
power_coefficient      0.962     0.953     0.957       212
    constant_term      1.000     1.000     1.000        68
constant_multiple      0.955     0.963     0.959       218
       sign_error      1.000     1.000     1.000       246
     dropped_term      1.000     1.000     1.000       243

         accuracy                          0.991      1933
        macro avg      0.990     0.990     0.990      1933
     weighted avg      0.991     0.991     0.991      1933
```

| true \ predicted | corr | incompl | p_exp | p_coef | const | c_mult | sign | drop |
|---|---|---|---|---|---|---|---|---|
| corr | 420 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| incompl | 0 | 268 | 0 | 0 | 0 | 0 | 0 | 0 |
| p_exp | 0 | 0 | 258 | 0 | 0 | 0 | 0 | 0 |
| p_coef | 0 | 0 | 0 | 202 | 0 | 10 | 0 | 0 |
| const | 0 | 0 | 0 | 0 | 68 | 0 | 0 | 0 |
| c_mult | 0 | 0 | 0 | 8 | 0 | 210 | 0 | 0 |
| sign | 0 | 0 | 0 | 0 | 0 | 0 | 246 | 0 |
| drop | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 243 |

## Results on the problem-bank problems (never used for training)

- Accuracy: **0.995**, macro-F1: **0.992** (383 steps)
- At the threshold: confident on 97.9% of steps, 100.0% of those right

```
                   precision    recall  f1-score   support

          correct      1.000     1.000     1.000       118
       incomplete      1.000     1.000     1.000        66
   power_exponent      1.000     1.000     1.000        47
power_coefficient      0.973     0.973     0.973        37
    constant_term      1.000     1.000     1.000        10
constant_multiple      0.966     0.966     0.966        29
       sign_error      1.000     1.000     1.000        44
     dropped_term      1.000     1.000     1.000        32

         accuracy                          0.995       383
        macro avg      0.992     0.992     0.992       383
     weighted avg      0.995     0.995     0.995       383
```

| true \ predicted | corr | incompl | p_exp | p_coef | const | c_mult | sign | drop |
|---|---|---|---|---|---|---|---|---|
| corr | 118 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| incompl | 0 | 66 | 0 | 0 | 0 | 0 | 0 | 0 |
| p_exp | 0 | 0 | 47 | 0 | 0 | 0 | 0 | 0 |
| p_coef | 0 | 0 | 0 | 36 | 0 | 1 | 0 | 0 |
| const | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 |
| c_mult | 0 | 0 | 0 | 1 | 0 | 28 | 0 | 0 |
| sign | 0 | 0 | 0 | 0 | 0 | 0 | 44 | 0 |
| drop | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 32 |

## Stress test (steps unlike the training data)

| Problem | Student step | What it is | Model's best guess | Confidence | Shown to student |
|---|---|---|---|---|---|
| 3x^4 - 2x + 7 | 12x^4 + 2 | two mistakes: exponent kept and sign | sign_error | 0.89 | sign_error |
| 3x^4 - 2x + 7 | 3x^3 + 2 + 7 | three mistakes | power_coefficient | 0.50 | Uncertain |
| 3x^2 - 4/x^3 | 6x^2 - 12x^(-3) | two mistakes | power_exponent | 0.98 | power_exponent |
| 3x^4 - 2x + 7 | 5x^2 + 9 | unrelated answer | dropped_term | 0.65 | Uncertain |
| sqrt(x) | 2sqrt(x) | two mistakes: exponent kept and wrong number in front | power_exponent | 1.00 | power_exponent |
| x^5 | x^4 | forgot to multiply by the exponent (single mistake, for comparison) | power_coefficient | 1.00 | power_coefficient |

## Limitations

- The steps are generated from templates with injected mistakes, checked by SymPy. Real student work may be
  written differently, so results on real, consented student steps are expected to be lower (planned for FYP-II).
- Only the basic rules are covered. Other topics are labelled Uncertain or checked by mathematical rules only.
- One mistake per step. Steps with several mistakes at once are not in the dataset.
