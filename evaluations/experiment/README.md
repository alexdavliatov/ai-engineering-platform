# Does a multi-agent workflow pay for itself?

This is the plan for the first evaluation on real models. It was written before the task set was seen and before any paid call. Results will be added here whatever they show.

## Question

For small Python changes, when do a written specification and separate agent roles solve more tasks than one direct request, and what does each solved task cost?

| Strategy | Model calls |
|---|---|
| **direct** | Write the code from the request. |
| **direct + tests** | The same, then one correction if an open example fails. |
| **spec first** | Write a specification, then the code. |
| **multi-agent** | Analyst, specification author, architect, planner, implementer and reviewer. One correction and a second review after a rejection. |

*Direct + tests* is the important baseline. It gets a second attempt too, so a multi-agent win cannot come from the extra attempt alone. All roles in a trial use the same model.

## Setup

- **Models.** Claude Haiku 5.5 and Claude Sonnet 5.5 through the gateway, medium effort, up to 16,000 output tokens per call.
- **Tasks.** Twelve functions, three each of clear, ambiguous, bugfix and stateful. A separate agent writes them, together with hidden tests, a reference solution and a plausible wrong solution. The person running the experiment reviews them.
- **Trials.** Three repeats of every combination, 288 in total, in a shuffled order.
- **Prompts.** [Every prompt](prompts.toml) is fixed. Each run stores a fingerprint of tasks, prompts and settings, and refuses to mix versions.
- **Grading.** Code runs in a container without network, mounts or credentials. A task is solved only when every open example and hidden test passes. Expected results never enter the container or a prompt.

## What is reported

1. Share of solved tasks and cost per solved task, including the cost of failures.
2. Differences between strategies with 95% intervals. Whole tasks are resampled, because repeats of one task are not independent.
3. Model time, number of calls, and results by task type.
4. How often the reviewer approved wrong code or held back correct code.

A strategy counts as better only if its interval against *direct + tests* excludes zero. Otherwise the result is reported as inconclusive. A reply cut off by the token limit counts as unsolved and is also shown separately. Platform errors are retried and never count against a model.

## Pilot

1. **Difficulty.** Every task once with *direct* only, on both models. If almost everything is solved, the tasks are too easy to show a difference and will be replaced before more is spent.
2. **All strategies.** Four tasks, one of each type, run once. This measures the real cost per call and checks the token limit.

The token limit may change after the pilot. Prompts will not. Pilot trials are not part of the results. The difficulty step was added after the task set arrived and before any paid call.

## Limits

- Twelve small functions can reveal only large differences. They say nothing about work in a large repository.
- Both models come from one provider.
- Human effort is not measured. The share of unsolved trials shows only how often a person would have to step in.

## Run it

Paid. Set a limit with the provider too. Enable the Anthropic routes with `./setup.sh --live`, put the task set in `.local/experiment/tasks.json`, then run:

```bash
python3 scripts/experiment.py check
python3 scripts/experiment.py key --budget 25
python3 scripts/experiment.py run --strategies direct --reps 1 --budget 2 --out .local/experiment/difficulty
python3 scripts/experiment.py run --budget 25
python3 scripts/experiment.py report
```

The first `run` is the difficulty step of the pilot. `check` is free. It confirms that every reference passes and every wrong solution fails. `run` reserves the worst-case cost of each call, stops before the budget and can be resumed.
