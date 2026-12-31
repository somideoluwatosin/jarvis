from types import SimpleNamespace

from jarvis.agent import Agent


class FakeClient:
    """Plays back scripted model responses and records what the agent sent."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def reply(*blocks, stop="end_turn"):
    return SimpleNamespace(content=list(blocks), stop_reason=stop)


def test_plain_answer():
    agent = Agent(client=FakeClient([reply({"type": "text", "text": "Hello Olu."})]))
    assert agent.ask("hi") == "Hello Olu."


def test_tool_call_then_answer():
    client = FakeClient([
        reply({"type": "text", "text": "Let me work that out."},
              {"type": "tool_use", "id": "t1", "name": "calculate", "input": {"expression": "21000 * 1.1"}}, stop="tool_use"),
        reply({"type": "text", "text": "A 10% rise takes it to 23,100."}),
    ])
    agent = Agent(client=client)
    assert agent.ask("What is 21000 plus 10%?") == "A 10% rise takes it to 23,100."
    tool_result = client.calls[1]["messages"][-1]["content"][0]
    assert tool_result == {"type": "tool_result", "tool_use_id": "t1", "content": "23100.0"}
    assert agent.trace == ["calculate({'expression': '21000 * 1.1'})"]
    assert {t["name"] for t in client.calls[0]["tools"]} >= {"calculate", "get_time", "get_weather", "add_note"}


def test_tool_errors_are_reported_not_raised():
    client = FakeClient([
        reply({"type": "tool_use", "id": "t1", "name": "calculate", "input": {"expression": "import os"}}, stop="tool_use"),
        reply({"type": "text", "text": "That isn't a sum I can do."}),
    ])
    Agent(client=client).ask("run import os")
    assert client.calls[1]["messages"][-1]["content"][0]["content"].startswith("Error")


def test_step_limit():
    loop = reply({"type": "tool_use", "id": "t", "name": "get_time", "input": {}}, stop="tool_use")
    agent = Agent(client=FakeClient([loop] * 3), max_steps=3)
    assert "step limit" in agent.ask("loop forever")


def test_history_keeps_context_between_questions():
    client = FakeClient([reply({"type": "text", "text": "Noted."}), reply({"type": "text", "text": "You said Tilbury."})])
    agent = Agent(client=client)
    agent.ask("I work in Tilbury")
    agent.ask("Where do I work?")
    assert [m["role"] for m in client.calls[1]["messages"]] == ["user", "assistant", "user"]
