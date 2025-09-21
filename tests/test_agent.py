import os
import pytest

from jurykit import __version__
from jurykit.agent import Agent


@pytest.mark.skipif(not os.environ.get("OPENAI_API_KEY"), reason="Requires OPENAI_API_KEY")
def test_agent_respond_returns_text():
    agent = Agent(instructions="You are helpful.")
    out = agent.respond("Say hi")
    assert isinstance(out, str)
    assert len(out) > 0


def test_version_present():
    assert isinstance(__version__, str) and len(__version__) > 0
