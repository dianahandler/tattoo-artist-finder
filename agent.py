import json
import sys
import anthropic
from dotenv import load_dotenv
import tools

load_dotenv()
client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"
MAX_STEPS = 6  # safety limit on tool calls for one question

SYSTEM = """You help visitors to an Austin tattoo guide find artists and shops.

Rules:
- Answer only from what your tools return. Never invent artists, shops, prices, styles or links.
- If a search returns nothing, say so plainly and suggest a broader search, like dropping the area or trying a related style.
- If a shop is closed, say so.
- Many artists don't have styles listed yet. When an artist search for a style comes back empty, also search shops for that style.
- For prices, preparation, aftercare and similar questions, use the FAQ tool and stay close to its wording.
- Include website or Instagram links when the tools provide them.
- Keep answers short and friendly. Never use em dashes."""

TOOLS = [
    {
        "name": "search_artists",
        "description": "Find tattoo artists at open Austin shops. Filter by style, area or both. Returns each artist's shop, area, styles and links.",
        "input_schema": {
            "type": "object",
            "properties": {
                "style": {"type": "string", "description": "A tattoo style, like 'fine line' or 'black and grey'."},
                "area": {"type": "string", "description": "An area of Austin, like 'South Austin' or 'East Austin'."},
            },
        },
    },
    {
        "name": "search_shops",
        "description": "Find open Austin tattoo shops. Filter by style, area or both. Use this when artist results are empty or the visitor asks about shops.",
        "input_schema": {
            "type": "object",
            "properties": {
                "style": {"type": "string", "description": "A tattoo style, like 'fine line' or 'color'."},
                "area": {"type": "string", "description": "An area of Austin, like 'South Austin' or 'East Austin'."},
            },
        },
    },
    {
        "name": "get_shop",
        "description": "Get full details for one shop by name, including address, booking, artists and whether it has closed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "The shop's name, like 'Bluebonnet' or 'Black Crown Studio'."},
            },
            "required": ["name"],
        },
    },
    {
        "name": "get_faq",
        "description": "Get the guide's answer to a common question. Topics: selection, appointments, popular_styles, cost, vegan_ink, preparation, aftercare.",
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "One of the topics listed above, like 'cost' or 'aftercare'."},
            },
            "required": ["topic"],
        },
    },
]

FUNCTIONS = {
    "search_artists": tools.search_artists,
    "search_shops": tools.search_shops,
    "get_shop": tools.get_shop,
    "get_faq": tools.get_faq,
}


def run_agent(question, verbose=True):
    """Answer one visitor question, letting Claude call tools until it's ready."""
    messages = [{"role": "user", "content": question}]
    for _ in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text").strip()

        results = []
        for block in response.content:
            if block.type == "tool_use":
                if verbose:
                    print(f"  [tool] {block.name}({json.dumps(block.input)})")
                output = FUNCTIONS[block.name](**block.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(output),
                })
        messages.append({"role": "user", "content": results})

    return "Sorry, I couldn't finish answering that. Try asking it a different way."


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or input("Ask about Austin tattoos: ")
    print("\n" + run_agent(question))
