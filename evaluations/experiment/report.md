## claude-haiku

| Strategy | Solved | Cost per trial | Cost per solved task | Seconds per solved task | Median seconds | Calls | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 57/60 (95%) | $0.00200 | $0.00210 | 17 | 13.5 | 1.0 | 0 |
| direct + tests | 59/60 (98%) | $0.00203 | $0.00207 | 17 | 14.3 | 1.0 | 0 |
| spec first | 59/60 (98%) | $0.00539 | $0.00548 | 44 | 40.0 | 2.0 | 0 |
| multi-agent | 58/60 (97%) | $0.01451 | $0.01501 | 114 | 101.6 | 6.0 | 0 |

| Comparison | Solved, points | 95% interval by task |
|---|---:|---:|
| direct + tests vs direct | +3 | -3 to +10 |
| spec first vs direct | +3 | -3 to +10 |
| multi-agent vs direct | +2 | -3 to +7 |
| spec first vs direct + tests | +0 | -5 to +5 |
| multi-agent vs direct + tests | -2 | -7 to +3 |

| Task type | direct | direct + tests | spec first | multi-agent |
|---|---:|---:|---:|---:|
| clear | 15/15 (100%) | 15/15 (100%) | 15/15 (100%) | 15/15 (100%) |
| ambiguous | 14/15 (93%) | 15/15 (100%) | 14/15 (93%) | 14/15 (93%) |
| bugfix | 15/15 (100%) | 14/15 (93%) | 15/15 (100%) | 15/15 (100%) |
| stateful | 13/15 (87%) | 15/15 (100%) | 15/15 (100%) | 14/15 (93%) |

direct + tests accepted a wrong result: 1/60 (2%).

multi-agent accepted a wrong result: 2/60 (3%).

Reviewer approved wrong code: 2/3 (67%). Reviewer did not approve correct code: 0/58 (0%).

## claude-haiku-no-thinking

| Strategy | Solved | Cost per trial | Cost per solved task | Seconds per solved task | Median seconds | Calls | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 45/60 (75%) | $0.00069 | $0.00092 | 7 | 4.6 | 1.0 | 0 |
| direct + tests | 42/60 (70%) | $0.00077 | $0.00110 | 8 | 4.2 | 1.1 | 0 |
| spec first | 53/60 (88%) | $0.00220 | $0.00249 | 18 | 14.9 | 2.0 | 0 |
| multi-agent | 54/60 (90%) | $0.00670 | $0.00745 | 48 | 42.7 | 6.1 | 0 |

| Comparison | Solved, points | 95% interval by task |
|---|---:|---:|
| direct + tests vs direct | -5 | -18 to +8 |
| spec first vs direct | +13 | -2 to +28 |
| multi-agent vs direct | +15 | +5 to +27 |
| spec first vs direct + tests | +18 | +3 to +33 |
| multi-agent vs direct + tests | +20 | +5 to +38 |

| Task type | direct | direct + tests | spec first | multi-agent |
|---|---:|---:|---:|---:|
| clear | 10/15 (67%) | 11/15 (73%) | 14/15 (93%) | 14/15 (93%) |
| ambiguous | 13/15 (87%) | 13/15 (87%) | 14/15 (93%) | 14/15 (93%) |
| bugfix | 12/15 (80%) | 11/15 (73%) | 13/15 (87%) | 13/15 (87%) |
| stateful | 10/15 (67%) | 7/15 (47%) | 12/15 (80%) | 13/15 (87%) |

direct + tests accepted a wrong result: 16/58 (28%).

multi-agent accepted a wrong result: 6/59 (10%).

Reviewer approved wrong code: 6/6 (100%). Reviewer did not approve correct code: 5/58 (9%).
