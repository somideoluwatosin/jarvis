"""Run Jarvis: `python -m jarvis` (text) or `python -m jarvis --voice`."""
import argparse
import os
import sys

from jarvis.agent import Agent


def main() -> None:
    ap = argparse.ArgumentParser(description="Jarvis personal assistant")
    ap.add_argument("--voice", action="store_true", help="talk instead of type")
    ap.add_argument("--show-tools", action="store_true", help="print each tool call")
    a = ap.parse_args()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY first (see README).")
    import anthropic

    agent = Agent(client=anthropic.Anthropic())
    voice = None
    if a.voice:
        from jarvis.voice import Voice
        voice = Voice()
        voice.say("Jarvis online.")
    print("Jarvis online. Type 'exit' to quit.")
    while True:
        text = (voice.listen() if voice else input("you> ")) or ""
        if voice:
            print(f"you> {text}")
        if text.strip().lower() in {"exit", "quit", "goodbye"}:
            break
        if not text.strip():
            continue
        before = len(agent.trace)
        answer = agent.ask(text)
        if a.show_tools:
            for t in agent.trace[before:]:
                print(f"  [tool] {t}")
        print(f"jarvis> {answer}")
        if voice:
            voice.say(answer)


if __name__ == "__main__":
    main()
