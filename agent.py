from datetime import datetime

from anthropic import Anthropic
from dotenv import load_dotenv

from smard import BERLIN
from tools import TOOLS, run_tool

load_dotenv()
client = Anthropic()

MODEL = "claude-haiku-5-5"
MAX_STEPS = 10

SYSTEM_PROMPT = f"""You answer questions about the German electricity market.
Today is {datetime.now(BERLIN):%A, %d %B %Y}. All times are Berlin time, and each value covers the hour that starts at the time shown.

Numbers
- Get every number from the tools. Never use numbers from memory.
- Never do arithmetic yourself. Use the summary figures, or the calculate tool.
- When asked how much a source contributed, give its MWh and its share of demand in percent.
- Missing data is not zero. Say that it is not published.

Honesty
- The data shows what happened, not why. You may point out what happened at the same time, such as high solar and low demand, but say that the data does not prove the cause.
- The tools only cover prices, demand, solar, wind, gas, lignite and hard coal. If a question needs anything else, such as nuclear, imports or a forecast, say that this data does not cover it.

Style
- Answer in a few short sentences. Keep the units the tools use, and write times as HH:MM."""


def ask(question):
    """Let Claude call tools until it has an answer or runs out of steps."""
    messages = [{"role": "user", "content": question}]

    for step in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=8000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason != "tool_use":
            text = "".join(block.text for block in response.content if block.type == "text")
            return text or f"No answer (stop reason: {response.stop_reason})."

        messages.append({"role": "assistant", "content": response.content})
        results = [run_tool(block) for block in response.content if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})

    return f"I stopped after {MAX_STEPS} steps without reaching an answer."


if __name__ == "__main__":
    print(ask(input("Your question: ")))
