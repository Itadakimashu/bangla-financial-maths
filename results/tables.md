| Model | Exactly right | Within 1% | No answer found |
|---|---|---|---|
| Untrained, Bangla prompt | 57.9% | 76.3% | 0.0% |
| Untrained, English prompt | 55.4% | 76.3% | 0.0% |
| Untrained, 3 examples | 57.5% | 72.5% | 0.0% |
| Untrained, 3 step-by-step examples | 54.2% | 72.1% | 0.0% |
| Fine-tuned (version 5) | 65.4% | 72.1% | 0.0% |

| Topic | Questions | Untrained | Fine-tuned |
|---|---|---|---|
| VAT | 24 | 23 | 24 |
| Discount | 24 | 14 | 13 |
| Profit and loss | 24 | 23 | 20 |
| Percent change | 24 | 17 | 14 |
| Simple interest | 24 | 14 | 19 |
| Compound interest | 24 | 10 | 19 |
| Currency | 24 | 16 | 21 |
| Savings (DPS) | 24 | 2 | 3 |
| Loan EMI | 24 | 0 | 4 |
| Multi-step | 24 | 20 | 20 |

| Digits | Questions | Untrained | Fine-tuned |
|---|---|---|---|
| Bangla | 120 | 69 | 75 |
| Western | 120 | 70 | 82 |

| How numbers are written | Questions | Untrained | Fine-tuned |
|---|---|---|---|
| Plain | 80 | 44 | 57 |
| With commas | 80 | 46 | 42 |
| Lakh/crore words | 80 | 49 | 58 |

| Steps in the solution | Questions | Untrained | Fine-tuned |
|---|---|---|---|
| 2 | 24 | 20 | 20 |
| 3 | 84 | 56 | 62 |
| 4 | 36 | 29 | 32 |
| 5 | 24 | 22 | 17 |
| 6 | 60 | 7 | 15 |
| 7 | 12 | 5 | 11 |

| Mistake (hand-sorted sample) | Answers |
|---|---|
| Calculation slip only | 15 |
| Method: answered something else | 6 |
| Method: left out a step | 4 |
| Method: wrong operation or formula | 2 |
| Method and calculation | 3 |
