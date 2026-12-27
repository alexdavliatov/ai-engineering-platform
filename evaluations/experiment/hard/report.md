## anthropic/claude-haiku-5-5:medium

| Strategy | Solved | Cost per trial | Cost per solved task | Seconds per solved task | Median seconds | Calls | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 7/12 (58%) | $0.01750 | $0.03000 | 267 | 153.1 | 1.0 | 0 |
| direct + tests | 9/12 (75%) | $0.01712 | $0.02282 | 200 | 135.8 | 1.0 | 0 |
| spec first | 9/12 (75%) | $0.02063 | $0.02751 | 238 | 168.0 | 2.0 | 0 |
| multi-agent | 12/12 (100%) | $0.04251 | $0.04251 | 367 | 328.8 | 6.3 | 0 |

| Comparison | Solved, points | 95% interval by task |
|---|---:|---:|
| direct + tests vs direct | +17 | +0 to +33 |
| spec first vs direct | +17 | +0 to +33 |
| multi-agent vs direct | +42 | +17 to +67 |
| spec first vs direct + tests | +0 | -25 to +25 |
| multi-agent vs direct + tests | +25 | +0 to +50 |

| Task type | direct | direct + tests | spec first | multi-agent |
|---|---:|---:|---:|---:|
| clear | 1/3 (33%) | 2/3 (67%) | 1/3 (33%) | 3/3 (100%) |
| ambiguous | 1/3 (33%) | 1/3 (33%) | 2/3 (67%) | 3/3 (100%) |
| bugfix | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |
| stateful | 2/3 (67%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |

direct + tests accepted a wrong result: 3/12 (25%).

multi-agent accepted a wrong result: 0/12 (0%).

Reviewer approved wrong code: 0/1 (0%). Reviewer did not approve correct code: 1/13 (8%).

## chatgpt/gpt-6-luna:medium

| Strategy | Solved | Cost per trial | Cost per solved task | Seconds per solved task | Median seconds | Calls | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 0/12 (0%) | $0.00000 | — | — | 38.0 | 1.0 | 0 |
| direct + tests | 0/12 (0%) | $0.00000 | — | — | 64.2 | 1.7 | 0 |
| spec first | 1/12 (8%) | $0.00000 | $0.00000 | 629 | 52.1 | 2.0 | 0 |
| multi-agent | 0/12 (0%) | $0.00000 | — | — | 155.1 | 7.8 | 0 |

| Comparison | Solved, points | 95% interval by task |
|---|---:|---:|
| direct + tests vs direct | +0 | +0 to +0 |
| spec first vs direct | +8 | +0 to +25 |
| multi-agent vs direct | +0 | +0 to +0 |
| spec first vs direct + tests | +8 | +0 to +25 |
| multi-agent vs direct + tests | +0 | +0 to +0 |

| Task type | direct | direct + tests | spec first | multi-agent |
|---|---:|---:|---:|---:|
| clear | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) |
| ambiguous | 0/3 (0%) | 0/3 (0%) | 1/3 (33%) | 0/3 (0%) |
| bugfix | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) |
| stateful | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) |

direct + tests accepted a wrong result: 5/5 (100%).

multi-agent accepted a wrong result: 4/4 (100%).

Reviewer approved wrong code: 4/23 (17%). Reviewer did not approve correct code: —.

## chatgpt/gpt-6-luna:xhigh

| Strategy | Solved | Cost per trial | Cost per solved task | Seconds per solved task | Median seconds | Calls | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 8/12 (67%) | $0.00000 | $0.00000 | 382 | 233.7 | 1.0 | 0 |
| direct + tests | 11/12 (92%) | $0.00000 | $0.00000 | 327 | 294.9 | 1.2 | 0 |
| spec first | 6/12 (50%) | $0.00000 | $0.00000 | 599 | 296.3 | 2.0 | 0 |
| multi-agent | 12/12 (100%) | $0.00000 | $0.00000 | 683 | 662.6 | 6.0 | 0 |

| Comparison | Solved, points | 95% interval by task |
|---|---:|---:|
| direct + tests vs direct | +25 | +8 to +33 |
| spec first vs direct | -17 | -33 to +0 |
| multi-agent vs direct | +33 | +8 to +58 |
| spec first vs direct + tests | -42 | -58 to -33 |
| multi-agent vs direct + tests | +8 | +0 to +25 |

| Task type | direct | direct + tests | spec first | multi-agent |
|---|---:|---:|---:|---:|
| clear | 2/3 (67%) | 3/3 (100%) | 1/3 (33%) | 3/3 (100%) |
| ambiguous | 1/3 (33%) | 2/3 (67%) | 1/3 (33%) | 3/3 (100%) |
| bugfix | 3/3 (100%) | 3/3 (100%) | 2/3 (67%) | 3/3 (100%) |
| stateful | 2/3 (67%) | 3/3 (100%) | 2/3 (67%) | 3/3 (100%) |

direct + tests accepted a wrong result: 1/12 (8%).

multi-agent accepted a wrong result: 0/12 (0%).

Reviewer approved wrong code: —. Reviewer did not approve correct code: 0/12 (0%).

## deepseek/deepseek-v4-flash:medium

| Strategy | Solved | Cost per trial | Cost per solved task | Seconds per solved task | Median seconds | Calls | Truncated |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 10/12 (83%) | $0.04976 | $0.05972 | 215 | 184.5 | 1.0 | 0 |
| direct + tests | 11/12 (92%) | $0.04800 | $0.05236 | 183 | 125.2 | 1.0 | 0 |
| spec first | 11/12 (92%) | $0.04587 | $0.05004 | 200 | 136.8 | 2.0 | 0 |
| multi-agent | 11/12 (92%) | $0.10778 | $0.11757 | 423 | 342.8 | 6.2 | 0 |

| Comparison | Solved, points | 95% interval by task |
|---|---:|---:|
| direct + tests vs direct | +8 | +0 to +25 |
| spec first vs direct | +8 | +0 to +25 |
| multi-agent vs direct | +8 | +0 to +25 |
| spec first vs direct + tests | +0 | +0 to +0 |
| multi-agent vs direct + tests | +0 | +0 to +0 |

| Task type | direct | direct + tests | spec first | multi-agent |
|---|---:|---:|---:|---:|
| clear | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |
| ambiguous | 1/3 (33%) | 2/3 (67%) | 2/3 (67%) | 2/3 (67%) |
| bugfix | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |
| stateful | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |

direct + tests accepted a wrong result: 1/12 (8%).

multi-agent accepted a wrong result: 1/12 (8%).

Reviewer approved wrong code: 1/2 (50%). Reviewer did not approve correct code: 0/11 (0%).
