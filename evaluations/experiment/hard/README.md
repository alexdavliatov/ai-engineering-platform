# Do agent roles help on harder tasks?

**Possibly, but reasoning effort matters more.** Raising the effort of GPT-6 Luna from medium to xhigh took it from 1 to 37 solved trials of 48. No workflow came close to that effect. Six agent roles solved 35 of 36 trials on the models that could handle these tasks, against 31 for *direct + tests*. That lead is too small to prove with four tasks.

| Strategy | Claude Haiku 5.5, medium | DeepSeek V4 Flash, medium | GPT-6 Luna, medium | GPT-6 Luna, xhigh (added later) |
|---|---:|---:|---:|---:|
| direct | 7/12 | 10/12 | 0/12 | 8/12 |
| direct + tests | 9/12 | 11/12 | 0/12 | 11/12 |
| spec first | 9/12 | 11/12 | 1/12 | 6/12 |
| multi-agent | **12/12** | 11/12 | 0/12 | **12/12** |

192 trials on 26 December 2026. See the [full report](report.md), [tasks](tasks.json) and [every solution](trials.jsonl). Strategies and prompts are the same as in the [first experiment](../).

## Findings

1. **Effort came first.** At medium, Luna spent about 570 reasoning tokens per call and failed with every strategy. At xhigh it spent about 7,100 and solved most trials. The same setting name means different things: Haiku at medium spent about 16,000.
2. **Multi-agent beat a single request on two models.** The gain over *direct* was 42 points on Haiku (95% interval +17 to +67) and 33 on Luna xhigh (+8 to +58).
3. **It did not clearly beat *direct + tests*.** This is the comparison the plan relies on. The gain was 25 points on Haiku (0 to +50), 8 on Luna xhigh (0 to +25) and none on DeepSeek. Every interval includes zero, so the result is inconclusive.
4. **One specification was not enough.** *Spec first* never beat *direct + tests* on the capable models, and was 42 points worse on Luna xhigh (−58 to −33).
5. **The gain came before the review.** On the capable models, 33 of 36 multi-agent first drafts were already correct. Review fixed two of the other three and approved one wrong draft.
6. **Review cannot rescue a model that is out of its depth.** At medium, Luna's reviewer rejected 19 of 23 wrong versions, yet no correction was right.
7. **The extra cost was smaller than on easy tasks.** On Haiku, each solved task cost $0.043 with six roles and $0.023 with *direct + tests*: 1.9 times more, against 7 times in the first experiment. Median model time was 329 seconds against 136.

### How noisy this is

On Haiku and DeepSeek, *direct + tests* never needed its correction step, so it was the same single request as *direct*. Even so, Haiku solved 9 with one and 7 with the other. Differences of two trials mean nothing here.

## What I would do with this

1. Pick the model and its reasoning effort on your own tasks before designing a workflow.
2. Keep one request with tests as the default.
3. Try agent roles for hard tasks where a failure is expensive. Measure them against that default.

## Limits

- **Four tasks.** `quad-beacon` was solved in 35 of 36 trials by the capable models, so only three tasks separate the strategies. With so few tasks the intervals are rough and probably too narrow.
- **Task selection.** The tasks were selected with GPT-6.1 Terra, which failed all four. That may make them harder for models from the same family, such as Luna.
- **Hidden tests are not proof.** All 118 accepted solutions also passed 300 random small inputs each. Large inputs are covered only by the hidden tests.
- **Cost is not comparable across models.** Luna ran through a subscription without a price per token, so its cost shows as zero. For DeepSeek the report uses the listed price, $3.02 in total, while the gateway recorded $1.49. Haiku cost $1.17.

## What changed from the plan

The plan was [published](https://github.com/alexdavliatov/ai-engineering-platform/commit/53e5dc1) before the first run: up to three models named in advance, medium effort, up to 32,000 output tokens, three repeats.

- **Token limit raised to 100,000 for every model, after seeing partial results.** Replies were cut off in 6 of the first 11 Haiku trials and 3 of the first 6 DeepSeek trials. Both partial runs were stopped and left out, and both models started again. None of the 192 trials was cut off.
- **DeepSeek replaced Grok before the main run.** Grok did not answer the connection check within 15 minutes.
- **Luna at xhigh was added after its medium results were known.** Treat that column as exploratory. A stop rule was written before its first finished trial: stop if at most 1 of the first 12 was solved. It solved 11.
- **Interruptions.** A Docker restart aborted 27 Luna xhigh trials before they finished. All were run again.
- **The simpler model was not run.** The plan also included one on the original 12 tasks. Its provider rejected the requests, so there is no result.

## Check it

Free. The first command confirms that every reference passes and every wrong solution fails. The second rebuilds the report.

```bash
python3 scripts/experiment.py check --tasks evaluations/experiment/hard/tasks.json
python3 scripts/experiment.py report --out evaluations/experiment/hard
```
