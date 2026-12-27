import json

from smard import GENERATION_IDS, get_demand, get_generation, get_prices

MAX_HOURLY_VALUES = 8 * 24

DATES = {
    "start_date": {"type": "string", "description": "First day, YYYY-MM-DD"},
    "end_date": {"type": "string", "description": "Last day, included, YYYY-MM-DD"},
}

TOOLS = [
    {
        "name": "get_prices",
        "description": "Day-ahead electricity prices for Germany in EUR/MWh: summary and hourly values.",
        "input_schema": {
            "type": "object",
            "properties": DATES,
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "get_demand",
        "description": "Electricity demand in Germany in MWh: summary and hourly values.",
        "input_schema": {
            "type": "object",
            "properties": DATES,
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "get_generation",
        "description": "Electricity generation in Germany in MWh for one source: summary and hourly values.",
        "input_schema": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "enum": list(GENERATION_IDS)},
                **DATES,
            },
            "required": ["source", "start_date", "end_date"],
        },
    },
    {
        "name": "calculate",
        "description": (
            "Do one calculation with two numbers. Use it for every sum, difference, "
            "ratio or percentage. share_percent is a as a percentage of b."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["add", "subtract", "divide", "share_percent"],
                },
                "a": {"type": "number"},
                "b": {"type": "number"},
            },
            "required": ["operation", "a", "b"],
        },
    },
]


def summarize(values, unit):
    """Work out the key figures in Python, so the model does not have to."""
    known = [(time, value) for time, value in values if value is not None]
    if not known:
        return {"unit": unit, "note": "No data published for these dates."}

    numbers = [value for time, value in known]
    highest = max(known, key=lambda pair: pair[1])
    lowest = min(known, key=lambda pair: pair[1])
    summary = {
        "unit": unit,
        "hours_with_data": len(known),
        "hours_missing": len(values) - len(known),
        "average": round(sum(numbers) / len(numbers), 2),
        "highest": {"time": highest[0], "value": highest[1]},
        "lowest": {"time": lowest[0], "value": lowest[1]},
    }
    if unit == "MWh":
        summary["total"] = round(sum(numbers), 2)
    else:
        summary["hours_below_zero"] = sum(number < 0 for number in numbers)

    if len(values) <= MAX_HOURLY_VALUES:
        summary["hourly"] = values
    else:
        summary["note"] = "Hourly values left out. Ask for 8 days or fewer to see them."
    return summary


def calculate(operation, a, b):
    if operation == "add":
        result = a + b
    elif operation == "subtract":
        result = a - b
    elif operation == "divide":
        result = a / b
    elif operation == "share_percent":
        result = a / b * 100
    else:
        raise ValueError(f"Unknown operation: {operation}")
    return round(result, 2)


FUNCTIONS = {
    "get_prices": lambda **dates: summarize(get_prices(**dates), "EUR/MWh"),
    "get_demand": lambda **dates: summarize(get_demand(**dates), "MWh"),
    "get_generation": lambda **inputs: summarize(get_generation(**inputs), "MWh"),
    "calculate": calculate,
}


def run_tool(call):
    """Run the tool Claude asked for and pack the result for the next message."""
    print("  tool:", call.name, call.input)
    result = {"type": "tool_result", "tool_use_id": call.id}
    try:
        result["content"] = json.dumps(FUNCTIONS[call.name](**call.input))
    except Exception as error:
        result["content"] = f"Tool failed: {error!r}"
        result["is_error"] = True
    return result
