# Synthetic evaluation · local run

Executed through LiteLLM and disposable Python containers. Each row summarizes three tasks. Prices, token usage and model behavior are synthetic. Times are measured on one machine.

| Author | Strategy | Correct | Tests passed | Review agreement | Rework | Total simulated USD | Median seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| demo | single direct | 3/3 | 16/16 | — | 0 | 0.000384 | 1.080 |
| demo | single spec | 3/3 | 16/16 | — | 0 | 0.000768 | 0.640 |
| demo | paired direct | 3/3 | 16/16 | 3/3 | 0 | 0.000768 | 0.690 |
| demo | multi spec | 3/3 | 16/16 | 3/3 | 0 | 0.002304 | 0.832 |
| demo-b | single direct | 0/3 | 10/16 | — | 3 | 0.000384 | 0.443 |
| demo-b | single spec | 3/3 | 16/16 | — | 0 | 0.000768 | 0.471 |
| demo-b | paired direct | 0/3 | 10/16 | 3/3 | 3 | 0.000768 | 0.803 |
| demo-b | multi spec | 3/3 | 16/16 | 3/3 | 0 | 0.002304 | 0.905 |

The second fixture deliberately omits an edge case on direct requests. The reviewer recognizes seeded defects. These results validate the harness only. Rework counts failed gates requiring intervention. No human time or approvals were simulated.
