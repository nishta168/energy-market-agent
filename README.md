# German Energy Market Agent

An AI agent that answers questions about the German electricity market using live public data from SMARD (Bundesnetzagentur). It chooses which data to fetch, answers with figures, and states when the data does not explain something.

**Example**

> **Question:** How much did solar contribute during the peak price hour on 21 December 2026?
>
> **Answer:** During the peak price hour on 21 December 2026 (15:00, at 227.56 EUR/MWh), solar generated 1,028.85 MWh. That is 1.65% of demand in that hour (62,209.07 MWh).

**Results:** v0 passes 10 of 10 test questions with Claude Haiku 5.5. All answers are in [eval_results.md](eval_results.md).

## How it works

```mermaid
flowchart LR
    Q[Question] --> C[Claude]
    C -- "asks for a tool" --> T[Python runs the tool]
    T -- "sends the result back" --> C
    C -- "has what it needs" --> A[Answer]
```

| File | What it does |
|---|---|
| `smard.py` | Downloads hourly prices, demand and generation from SMARD |
| `tools.py` | Describes the tools to Claude, runs them, and works out the key figures |
| `agent.py` | The system prompt and the agent loop |
| `evals.py` | Asks 10 test questions and checks the answers |

The model is Claude Haiku 5.5, called through the Anthropic Python SDK.

## Design decisions

- **No agent framework.** The loop is about 20 lines of Python, so every step is visible and easy to debug.
- **Calculations run in Python, not in the model.** Each data tool returns the average, total, highest and lowest value, and a `calculate` tool handles percentages.
- **A step limit.** The agent stops after 10 model calls and says so, so it cannot loop forever.
- **Tool errors go back to the model.** If a tool fails, Claude sees the error and can correct its request. The program does not crash.
- **Missing data is never zero.** Hours that are not published yet are reported as missing.

## Failures found

The first version was asked how much solar contributed in the peak price hour on 21 December 2026. It found the right hour, price and solar output, but made two mistakes:

| Mistake | Cause | Change |
|---|---|---|
| It called 1,043 MWh "about 1%" of 8,980 MWh. The correct figure is 11.6%. | The model did the division itself. | Calculations moved into Python. |
| It did not give solar's share of demand. | The word "contribute" was never defined. | The system prompt now defines it. |

This was found by checking the first answer against the SMARD data by hand. The question is now number 2 in the evals, so a missing or wrong share of demand fails the test.

One known issue is still open. Answer 6 passes but contradicts itself: it first says solar exceeded demand in all negative-price hours (09:00 to 16:00), then says 10:00 to 15:00, which is correct. The check only looks for key phrases, so it did not notice.

## Evals

`evals.py` works out the expected figures directly from SMARD, without the model, and checks that they appear in the agent's answer. Three questions test honesty: one asks for a cause the data cannot prove, and two ask for data the agent does not have.

The expected figures are calculated on every run because SMARD can revise its numbers. For example, one solar value changed from 1,043 to 1,029 MWh within five days.

## Limits

- The agent covers day-ahead prices, demand, solar, wind, gas, lignite and hard coal. It has no data on nuclear, biomass, hydro, imports or exports.
- It uses hourly values, although prices have been set every 15 minutes since October 2025.
- The honesty checks look for key phrases, so the answers still need to be read by a person.
- The SMARD web addresses used here are not described in its official manual and could change.

## Run it yourself

You need Python 3.10 or newer and an [Anthropic API key](https://platform.claude.com).

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

On macOS or Linux, activate with `source .venv/bin/activate` instead.

Copy `.env.example` to `.env` and put your key in it. Then run:

```
python agent.py
python evals.py
```

## Data

Data: Bundesnetzagentur | SMARD.de, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Averages, totals and shares are calculated by this project.
