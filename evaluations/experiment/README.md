# Does a multi-agent workflow pay for itself?

This is the plan for the first evaluation on real models. The first version was written before the task set was seen and before any paid call. [One change](#what-the-difficulty-check-changed) followed the difficulty check. Results will be added here whatever they show.

## Question

For small Python changes, when do a written specification and separate agent roles solve more tasks than one direct request, and what does each solved task cost? Does the answer depend on how strong the model is?

| Strategy | Model calls |
|---|---|
| **direct** | Write the code from the request. |
| **direct + tests** | The same, then one correction if an open example fails. |
| **spec first** | Write a specification, then the code. |
| **multi-agent** | Analyst, specification author, architect, planner, implementer and reviewer. One correction and a second review after a rejection. |

*Direct + tests* is the important baseline. It gets a second attempt too, so a multi-agent win cannot come from the extra attempt alone. All roles in a trial use the same model.

## Setup

- **Models.** Claude Haiku 5.5 with medium effort and up to 16,000 output tokens per call, and one local Qwen2.5 Coder model with up to 4,096. Both go through the gateway.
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

## What the difficulty check changed

The plan first compared Claude Haiku 5.5 and Claude Sonnet 5.5. A difficulty check ran every task once with *direct* only, on 24 December 2026.

| Model | Solved | Cost per task | Median seconds |
|---|---:|---:|---:|
| Claude Haiku 5.5 | 12/12 | $0.0020 | 14.5 |
| Claude Sonnet 5.5 | 12/12 | $0.0151 | 9.3 |

All 24 solutions also matched the references on extra random inputs. With nothing left to solve, extra roles could only add cost, so the planned run was stopped after $0.21.

The tasks, prompts and strategies stay the same. The models change:

- **Haiku** shows what the extra steps cost when one request is already enough, and whether they break correct solutions.
- **A weaker local model** leaves room to improve. It replaces Sonnet.

The local model is chosen with *direct* only, one trial per task. Start with 7B. Move to 3B if it solves more than 9 tasks, or to 14B if it solves fewer than 3. If no size lands between 3 and 9, use the one closest to 6. These trials are not part of the results, and *direct* is run again in the main run.

## Limits

- Twelve small functions can reveal only large differences. They say nothing about work in a large repository.
- Two models are not a trend. They differ in vendor, size and reasoning, so a difference between them cannot be pinned on strength alone.
- Human effort is not measured. The share of unsolved trials shows only how often a person would have to step in.

## Run it

Enable Anthropic with `./setup.sh --live --ollama`, and set a limit with the provider too. For Ollama on the host, add `PLATFORM_OLLAMA_URL=http://host.docker.internal:11434` to `.env`. Recreate the gateway, put the task set in `.local/experiment/tasks.json`, then run:

```bash
python3 scripts/experiment.py check
python3 scripts/experiment.py key --budget 25
python3 scripts/experiment.py run --models qwen-coder-7b-local --strategies direct --reps 1 --out .local/experiment/local-7b
python3 scripts/experiment.py run --budget 5
python3 scripts/experiment.py run --models qwen-coder-7b-local
python3 scripts/experiment.py report
```

The third command chooses the local model. The fourth is the only paid one. `check` confirms that every reference passes and every wrong solution fails. `run` reserves the worst-case cost of each paid call, stops before the budget and can be resumed.
