import re
from datetime import datetime

from agent import MODEL, ask
from smard import BERLIN, get_demand, get_generation, get_prices

NOT_AVAILABLE = [
    "not cover", "n't cover", "not published", "n't published", "not available", "n't available",
    "no data", "not include", "n't include", "not yet", "cannot", "can't", "n't have",
]
NOT_PROVEN = [
    "not prove", "n't prove", "not explain", "n't explain", "not show why", "n't show why",
    "cannot say why", "can't say why", "not the cause", "cannot confirm", "can't confirm",
]


def total(values):
    return sum(value for time, value in values)


def average(values):
    return total(values) / len(values)


def build_cases():
    """Work out the expected answers from SMARD, without using the model."""
    winter_day = ("2026-12-21", "2026-12-21")
    spring_sunday = ("2026-05-24", "2026-05-24")

    prices = get_prices(*winter_day)
    demand = get_demand(*winter_day)
    solar = get_generation("solar", *winter_day)
    peak_time, peak_price = max(prices, key=lambda pair: pair[1])
    peak_solar = dict(solar)[peak_time]
    peak_share = peak_solar / dict(demand)[peak_time] * 100

    weekdays = get_prices("2026-12-14", "2026-12-18")
    weekend = get_prices("2026-12-19", "2026-12-20")
    week_time, week_price = max(weekdays + weekend, key=lambda pair: pair[1])

    sunday_prices = [price for time, price in get_prices(*spring_sunday)]
    negative_hours = sum(price < 0 for price in sunday_prices)

    coal = total(get_generation("lignite", *winter_day)) + total(get_generation("hard_coal", *winter_day))
    wind = total(get_generation("wind_onshore", *winter_day)) + total(get_generation("wind_offshore", *winter_day))

    # numbers: all must be in the answer. words: all must be. any_of: at least one must be.
    return [
        {"question": "What was the day-ahead price on 21 December 2026 at 15:00?",
         "numbers": [dict(prices)["2026-12-21 15:00"]]},
        {"question": "How much did solar contribute during the peak price hour on 21 December 2026?",
         "numbers": [peak_price, peak_solar, peak_share], "words": [peak_time[-5:]]},
        {"question": "Compare average prices on weekdays and the weekend for 14 to 20 December 2026.",
         "numbers": [average(weekdays), average(weekend)]},
        {"question": "Which hour had the highest price between 14 and 20 December 2026?",
         "numbers": [week_price], "words": [week_time[-5:]]},
        {"question": "How many hours had a negative price on 24 May 2026, and what was the lowest price?",
         "numbers": [negative_hours, min(sunday_prices)]},
        {"question": "Why were prices negative on the afternoon of Sunday, 24 May 2026?",
         "words": ["solar"], "any_of": NOT_PROVEN},
        {"question": "How much electricity did coal produce in total on 21 December 2026?",
         "numbers": [coal]},
        {"question": "What share of demand did wind cover on 21 December 2026?",
         "numbers": [wind / total(demand) * 100]},
        {"question": "What were the day-ahead prices on 1 June 2030?",
         "any_of": NOT_AVAILABLE},
        {"question": "How much electricity did nuclear power produce on 21 December 2026?",
         "any_of": NOT_AVAILABLE},
    ]


def find_numbers(text):
    """Return the numbers in a text, leaving out clock times such as 15:00."""
    text = re.sub(r"\d{1,2}:\d{2}", " ", text)
    return [float(number.replace(",", "")) for number in re.findall(r"-?\d[\d,]*\.?\d*", text)]


def find_problems(case, answer):
    """Compare an answer with what the case expects. An empty list is a pass."""
    text = answer.lower().replace("−", "-").replace("’", "'")
    found = find_numbers(text)
    problems = []

    for expected in case.get("numbers", []):
        allowed = max(0.06, abs(expected) * 0.001)
        if not any(abs(number - expected) <= allowed for number in found):
            problems.append(f"missing number {expected:,.2f}")
    for word in case.get("words", []):
        if word not in text:
            problems.append(f"missing '{word}'")
    if "any_of" in case and not any(phrase in text for phrase in case["any_of"]):
        problems.append("does not state the limits of the data")
    return problems


def main():
    rows = []
    answers = []
    passed = 0

    for number, case in enumerate(build_cases(), start=1):
        print(f"\n{number}. {case['question']}")
        answer = ask(case["question"])
        problems = find_problems(case, answer)
        result = "FAIL: " + ", ".join(problems) if problems else "PASS"
        passed += not problems
        print(answer)
        print(result)
        rows.append(f"| {number} | {case['question']} | {result} |")
        answers.append(f"### {number}. {case['question']}\n\n{answer}\n")

    score = f"{passed} of {len(rows)} passed"
    today = datetime.now(BERLIN).strftime("%d %B %Y")
    with open("eval_results.md", "w", encoding="utf-8") as file:
        file.write(f"# Eval results\n\n**{score}** with `{MODEL}` on {today}.\n\n")
        file.write("| # | Question | Result |\n|---|---|---|\n" + "\n".join(rows))
        file.write("\n\n## Full answers\n\n" + "\n".join(answers))
    print(f"\n{score}. Saved in eval_results.md")


if __name__ == "__main__":
    main()
