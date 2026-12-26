# Does a multi-agent workflow pay for itself?

**On these tasks, not once the model may think.** One request to Claude Haiku 5.5 with thinking solved 57 of 60 trials at $0.0021 per solved task. A specification or six agent roles did not measurably improve on that, and cost 2.6 to 7 times more. With thinking turned off the extra steps did help, but they only caught up with that single request.

![Share of solved tasks against cost per solved task](../../docs/images/experiment.svg)

| Strategy | With thinking | Cost per solved task | Without thinking | Cost per solved task |
|---|---:|---:|---:|---:|
| direct | 57/60 (95%) | $0.0021 | 45/60 (75%) | $0.0009 |
| direct + tests | 59/60 (98%) | $0.0021 | 42/60 (70%) | $0.0011 |
| spec first | 59/60 (98%) | $0.0055 | 53/60 (88%) | $0.0025 |
| multi-agent | 58/60 (97%) | $0.0150 | 54/60 (90%) | $0.0075 |

The run took 480 trials and $2.08 on 24 December 2026. See the [full report](report.md), [tasks](tasks.json), [every solution](trials.jsonl) and [prompts](prompts.toml).

## Findings

1. **With thinking, nothing beat one request.** Every interval between strategies includes zero. Multi-agent took a median of 102 seconds against 14.
2. **Without thinking, planning before coding helped.** Against *direct + tests*, multi-agent solved 20 points more (95% interval +5 to +38) and spec first 18 points more (+3 to +33). Against *direct*, multi-agent still wins (+15, +5 to +27), while spec first is inconclusive (+13, −2 to +28).
3. **Six roles were not measurably better than one specification.** 54 against 53 solved, at three times the cost.
4. **The reviewer added almost nothing.** It saw nine wrong first drafts across both modes and approved eight. Without thinking it caught none of six, and asked for changes to correct code in four other trials. Any gain came from the steps before the code.
5. **Open examples were a weak safety net.** Without thinking, 16 of the 18 failures in *direct + tests* passed every open example, so the correction step never started. In 55 of 60 trials this strategy was the same as *direct*. The gap between those two is mostly luck, and shows how noisy a few points are.

### One failure worth reading

In one multi-agent trial with thinking (`lease-queue`, repeat 1), four planning steps produced a detailed design. The implementer then started a counter at 1 and also incremented it before first use. The code failed **all three open examples**. The reviewer wrote that it had traced the same three examples, that each one "matches", and approved. One direct request solved this task in all five repeats.

A test run uses no tokens and would have caught it. The platform's own [workflow](../../examples/) runs tests as a separate gate for this reason.

## What I would do with this

1. Turn on thinking before adding agents.
2. Run tests. Do not ask a model whether they would pass.
3. If thinking is not available, start with one specification step. Add roles only if they win on your own tasks.

## Limits

- Twelve small, precisely described functions show only large differences. They say nothing about work in a large repository, where planning and review may matter more.
- One model from one provider, in two modes. Other models may behave differently.
- Hidden tests are not proof. A one-off check with random inputs found defects in 5 of the 427 accepted solutions, all without thinking and none from multi-agent. Counting them as failures leaves the comparisons with *direct + tests* unchanged in direction, and their intervals still exclude zero.
- Comparing strategies across the two modes was decided after the run. The rest follows the plan below.
- Human effort was not measured. The share of unsolved trials shows only how often a person would have to step in.

## Next: harder tasks

With thinking, almost every trial succeeded, so this run could not show whether extra steps help when a strong model struggles. A follow-up tests that. This plan was written before its first run.

- **Tasks.** Four new functions, two of them much harder than the set above. They stay private until the run ends. GPT-6.1 Terra was used to select them, so it is not compared here. A brute-force solution agreed with each reference on 6,000 random inputs.
- **Models.** Up to three, at most one per provider, named before the run. Medium effort where the gateway accepts it, up to 32,000 output tokens per call.
- **Trials.** The same four strategies and prompts, three repeats, 48 trials per model.
- **Decision.** Results are read per model. With four tasks, only a large and consistent difference counts. Anything else is reported as inconclusive.

**A simpler model on the original tasks.** The local model was too weak for the 12 published tasks, and Haiku with thinking was too strong. One simpler hosted model will be tried on them. It is checked first with *direct* only, one trial per task, under the same rule as before: 3 to 9 solved means it is used. At most three models are checked, named in advance and in a fixed order, and the first that fits is taken. It then runs all four strategies with three repeats, 144 trials. The check itself is not part of the results.

## Plan

The first version was written before the task set was seen and before any paid call. [The models changed](#how-the-models-were-chosen) after free and low-cost checks. The tasks, prompts and strategies did not.

### Question

For small Python changes, when do a written specification and separate agent roles solve more tasks than one direct request, and what does each solved task cost? Can those steps replace the model's own reasoning?

| Strategy | Model calls |
|---|---|
| **direct** | Write the code from the request. |
| **direct + tests** | The same, then one correction if an open example fails. |
| **spec first** | Write a specification, then the code. |
| **multi-agent** | Analyst, specification author, architect, planner, implementer and reviewer. One correction and a second review after a rejection. |

*Direct + tests* is the important baseline. It gets a second attempt too, so a multi-agent win cannot come from the extra attempt alone. All roles in a trial use the same model.

### Setup

- **Models.** Claude Haiku 5.5 through the gateway, once with medium effort and once with thinking turned off. Up to 16,000 output tokens per call.
- **Tasks.** Twelve functions, three each of clear, ambiguous, bugfix and stateful. A separate agent wrote them, together with hidden tests, a reference solution and a plausible wrong solution.
- **Trials.** Five repeats of every combination, 480 in total, in a shuffled order.
- **Prompts.** [Every prompt](prompts.toml) is fixed. Each run stores a fingerprint of tasks, prompts and settings, and refuses to mix versions.
- **Grading.** Code runs in a container without network, mounts or credentials. A task is solved only when every open example and hidden test passes. Expected results never enter the container or a prompt.

### What is reported

1. Share of solved tasks and cost per solved task, including the cost of failures.
2. Differences between strategies with 95% intervals. Whole tasks are resampled, because repeats of one task are not independent.
3. Model time, number of calls, and results by task type.
4. How often the reviewer approved wrong code or held back correct code.

A strategy counts as better only if its interval against *direct + tests* excludes zero. Otherwise the result is reported as inconclusive. A reply cut off by the token limit counts as unsolved and is also shown separately. Platform errors are retried and never count against a model.

### How the models were chosen

**Difficulty check.** The plan first compared Claude Haiku 5.5 and Claude Sonnet 5.5. A difficulty check ran every task once with *direct* only, on 24 December 2026.

| Model | Solved | Cost per task | Median seconds |
|---|---:|---:|---:|
| Claude Haiku 5.5 | 12/12 | $0.0020 | 14.5 |
| Claude Sonnet 5.5 | 12/12 | $0.0151 | 9.3 |

All 24 solutions also matched the references on extra random inputs. With nothing left to solve, extra roles could only add cost, so the planned run was stopped after $0.21.

**Local model.** The next plan paired Haiku with a weaker local model, to leave room for improvement. Qwen2.5 Coder 7B solved 0/12 with *direct*, passing 46 of 180 hidden tests. The 14B version did not finish its first reply within 10 minutes on the available laptop, so local models were dropped.

**Thinking on and off.** The experiment now uses one model in two modes. With thinking, one request was enough, so that mode shows what the extra steps cost and whether they break correct solutions. Without thinking there may be room to improve. That was checked first, with *direct* only and one trial per task, under a rule set in advance:

- **3 to 9 solved.** Run everything.
- **More than 9.** Stop. One request without thinking is already enough for these tasks.
- **Fewer than 3.** Use low effort in place of no thinking, under the same rule.

Haiku without thinking solved 9/12 at $0.0008 per task, so everything runs. This is the upper edge of the range, which leaves little room to improve. Repeats were raised from three to five for that reason, before the main run.

These trials are not part of the results, and *direct* is run again in the main run.

## Run it

Paid. Set a limit with the provider too. Enable Anthropic with `./setup.sh --live`, recreate the gateway, then run:

```bash
python3 scripts/experiment.py check
python3 scripts/experiment.py key --budget 25
python3 scripts/experiment.py run --models claude-haiku-no-thinking --strategies direct --reps 1 --budget 1 --out .local/experiment/no-thinking
python3 scripts/experiment.py run --budget 5
python3 scripts/experiment.py report
```

`check` is free. It confirms that every reference passes and every wrong solution fails. The first `run` checks the room to improve. `run` reserves the worst-case cost of each call, stops before the budget and can be resumed.

Each new run writes to `.local/experiment/main`. Three requests timed out in the published run and were retried. The $2.08 total counts them at their worst-case cost. The trials themselves add up to $2.06.
