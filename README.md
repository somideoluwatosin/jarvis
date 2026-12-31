# Jarvis - personal AI assistant

![tests](https://github.com/somideoluwatosin/jarvis/actions/workflows/tests.yml/badge.svg)

A personal assistant in Python, inspired by Iron Man's J.A.R.V.I.S. You talk or type, and a large language model (Claude) **plans, calls tools, reads the results and answers**. It's an AI agent built from scratch on the tool-calling loop, without an agent framework, so every step is visible and tested.

## How it works

```mermaid
flowchart LR
  U[You: text or voice] --> A[Agent loop]
  A -->|message + tool list| M[Claude]
  M -->|tool call| A
  A --> T{Tools}
  T --> T1[get_time]
  T --> T2[calculate]
  T --> T3[get_weather - Open-Meteo]
  T --> T4[add_note / list_notes]
  T -->|result| A
  M -->|final answer| A --> U
```

1. Your message goes to the model with a JSON schema for every tool.
2. If the model asks for a tool, Jarvis runs it and sends back the result.
3. This repeats (up to a step limit) until the model gives a final answer.
4. Conversation history is kept, so follow-up questions have context.

## Design choices

- **Tools are plain Python functions** registered with a decorator and a JSON schema, so adding a skill is a few lines
- **Tool failures never crash the agent** - errors are sent back to the model as text so it can recover or explain
- **Safe calculator** - parses the expression with `ast` and only allows arithmetic, instead of running `eval`
- **Step limit** stops runaway tool loops
- **No API key in the code** - read from the environment; the model name is configurable with `JARVIS_MODEL`

## Tests

15 tests run in CI with a **fake model client** that plays back scripted responses, so the agent loop is tested without an API key: plain answers, tool call then answer, tool errors, the step limit, conversation history, calculator safety, weather parsing and notes.

## Run it

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# set your Anthropic API key (never commit it)
#   PowerShell:  $env:ANTHROPIC_API_KEY="sk-ant-..."
#   bash:        export ANTHROPIC_API_KEY=sk-ant-...
python -m jarvis --show-tools
```

Voice mode (microphone in, speech out):

```bash
pip install -r requirements-voice.txt
python -m jarvis --voice
```

Example session (illustrative - real answers depend on the live weather):

```
you> What's the weather in Tilbury, and what's 21000 plus 10%?
  [tool] get_weather({'place': 'Tilbury'})
  [tool] calculate({'expression': '21000 * 1.1'})
jarvis> It's 6°C in Tilbury with a 40% chance of rain. 21,000 plus 10% is 23,100.
```

## Roadmap

- Calendar and email tools through official APIs
- Wake word ("Jarvis") and local speech-to-text
- Long-term memory of preferences
- Web search tool
