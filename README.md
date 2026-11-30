# Tattoo Artist Finder

A Claude-powered agent that answers questions about Austin tattoo artists and shops by calling tools over a curated dataset, instead of answering from the model's general knowledge.

## Problem

People looking for a tattoo artist ask questions like "Who does fine line work in Austin?" or "How much does a small flash tattoo cost?" General-purpose chatbots answer these from training data, which goes stale: shops close, artists move, and prices change. The answers also can't be traced back to a source.

This project grounds every answer in a maintained dataset drawn from [tattoosaustintx.com](https://tattoosaustintx.com), an Austin tattoo guide. The model decides which lookups to run, and the data decides what the answer says.

## How it works

The agent runs a standard tool-use loop with the Anthropic API:

1. The user's question is sent to Claude along with a system prompt and four tool definitions.
2. When Claude responds with `stop_reason: "tool_use"`, the agent runs the requested tool in Python and sends the result back as a `tool_result` block.
3. The loop repeats until Claude returns a final text answer, with a `MAX_STEPS` limit to prevent runaway loops.

### Tools

| Tool | What it does |
|---|---|
| `search_artists` | Finds artists by style, shop or name |
| `search_shops` | Finds shops by name or area, excluding closed shops |
| `get_shop` | Returns full details for one shop |
| `get_faq` | Returns curated answers to common questions, such as pricing and aftercare |

### Data

All data lives in YAML files under `data/`:

- `styles.yaml`: 10 tattoo styles, including fine line, blackwork, color and gothic
- `shops.yaml`: 10 shops (8 open, 2 marked closed so the agent can say so instead of recommending them)
- `artists.yaml`: 11 artists, each linked to a shop and one or more styles
- `faqs.yaml`: 7 FAQs, including price ranges by tattoo size and style

`validate.py` checks the dataset before the agent uses it: every artist must point to a real shop, every style must exist in `styles.yaml`, and required fields must be present. The current dataset passes with 0 errors and 15 warnings (mostly optional fields left blank).

## Design decisions

- **Tools over a big prompt.** The dataset could be pasted into the system prompt, but tools keep the prompt small, scale as the data grows and make each answer traceable to the lookup that produced it.
- **Closed shops stay in the data.** Removing them would leave the model free to recommend them from its own training data. Keeping them with a `closed` flag lets the agent correct the user.
- **Helpful tool errors.** When a lookup finds nothing, the tool returns a message explaining why (for example, an unknown style name) so Claude can retry with a different query instead of guessing.
- **Validation before generation.** Bad data produces confident wrong answers, so the data is checked separately from the agent.

## Known limitations

Found during manual testing:

- **Missed a fine line suggestion.** One artist known for fine line work was not suggested, because the style was not tagged in their data. This is a data coverage issue, not a model issue.
- **Artist results don't include shop links.** The agent names the shop but does not return its website or booking link. `search_artists` should join in shop details.
- **Unsupported search offered.** The agent offered to search for flash tattoos, which the data cannot answer because flash availability is not tracked. The system prompt should list what the tools can and cannot answer.

## Roadmap

- An eval set of questions paired with the expected tool calls and answers, scored on each change, as in the [event-listings-agent](https://github.com/dianahandler/event-listings-agent)
- Shop links in artist results
- Flash availability tracking, or a clear "not supported" response

## Running it

```bash
conda create -n artist-finder python=3.11
conda activate artist-finder
pip install -r requirements.txt
```

Create a `.env` file with your API key (this file is gitignored):

```
ANTHROPIC_API_KEY=your-key-here
```

Then validate the data and start the agent:

```bash
python validate.py
python agent.py
```
