# Does a multi-agent workflow pay for itself?

This is the plan for the first evaluation on real models. The first version was written before the task set was seen and before any paid call. [The models changed](#how-the-models-were-chosen) after free and low-cost checks. The tasks, prompts and strategies did not. Results will be added here whatever they show.

## Question

For small Python changes, when do a written specification and separate agent roles solve more tasks than one direct request, and what does each solved task cost? Can those steps replace the model's own reasoning?

| Strategy | Model calls |
|---|---|
| **direct** | Write the code from the request. |
| **direct + tests** | The same, then one correction if an open example fails. |
| **spec first** | Write a specification, then the code. |
| **multi-agent** | Analyst, specification author, architect, planner, implementer and reviewer. One correction and a second review after a rejection. |

*Direct + tests* is the important baseline. It gets a second attempt too, so a multi-agent win cannot come from the extra attempt alone. All roles in a trial use the same model.

## Setup

- **Models.** Claude Haiku 5.5 through the gateway, once with medium effort and once with thinking turned off. Up to 16,000 output tokens per call.
- **Tasks.** Twelve functions, three each of clear, ambiguous, bugfix and stateful. A separate agent writes them, together with hidden tests, a reference solution and a plausible wrong solution. The person running the experiment reviews them.
- **Trials.** Five repeats of every combination, 480 in total, in a shuffled order.
- **Prompts.** [Every prompt](prompts.toml) is fixed. Each run stores a fingerprint of tasks, prompts and settings, and refuses to mix versions.
- **Grading.** Code runs in a container without network, mounts or credentials. A task is solved only when every open example and hidden test passes. Expected results never enter the container or a prompt.

## What is reported

1. Share of solved tasks and cost per solved task, including the cost of failures.
2. Differences between strategies with 95% intervals. Whole tasks are resampled, because repeats of one task are not independent.
3. Model time, number of calls, and results by task type.
4. How often the reviewer approved wrong code or held back correct code.

A strategy counts as better only if its interval against *direct + tests* excludes zero. Otherwise the result is reported as inconclusive. A reply cut off by the token limit counts as unsolved and is also shown separately. Platform errors are retried and never count against a model.

## How the models were chosen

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

## Limits

- Twelve small functions can reveal only large differences. They say nothing about work in a large repository.
- One model from one provider, in two modes. Other models may behave differently.
- Human effort is not measured. The share of unsolved trials shows only how often a person would have to step in.

## Run it

Paid. Set a limit with the provider too. Enable Anthropic with `./setup.sh --live`, recreate the gateway, put the task set in `.local/experiment/tasks.json`, then run:

```bash
python3 scripts/experiment.py check
python3 scripts/experiment.py key --budget 25
python3 scripts/experiment.py run --models claude-haiku-no-thinking --strategies direct --reps 1 --budget 1 --out .local/experiment/no-thinking
python3 scripts/experiment.py run --budget 5
python3 scripts/experiment.py report
```

`check` is free. It confirms that every reference passes and every wrong solution fails. The first `run` checks the room to improve. `run` reserves the worst-case cost of each call, stops before the budget and can be resumed.
