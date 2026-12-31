"""
Tools the AI may use, and the rules for when the user must approve one.

A tool function either returns text, or returns an Action when it changes
something or reaches the outside world. An Action is only a description plus
the function that carries it out, so the user can be shown exactly what is
about to happen (the real address, the real message) before it does.
"""

from dataclasses import dataclass, field
from typing import Callable

from utils.logger import get_logger


# When an Action needs the user's approval:
ALWAYS = "always"
# ... only if this request already read emails, messages, files or web pages,
# because text in them could be trying to steer the AI.
AFTER_READING = "after_reading"
# ... only if this request already read the user's private data, because the
# action could leak it.
AFTER_PRIVATE = "after_private"

# What kind of content a tool puts in front of the AI:
PRIVATE = "private"
WEB = "web"

MAX_RESULT = 6000


class ToolError(Exception):
    """A tool could not do its job. The text is given to the AI and the user."""


@dataclass
class Action:

    title: str
    details: str
    execute: Callable[[], str]
    approval: str = ALWAYS
    # False for actions that must be approved by clicking, never by voice.
    voice_ok: bool = True


@dataclass
class Tool:

    name: str
    description: str
    run: Callable
    parameters: dict = field(default_factory=dict)
    required: tuple = ()
    reads: str | None = None

    def schema(self):

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": list(self.required),
                },
            },
        }


class ToolSession:
    """Runs the tools of one user request and remembers what has been read."""

    def __init__(self, tools, approve):

        self.tools = {tool.name: tool for tool in tools}
        self.approve = approve
        self.has_read = set()
        self.done = []
        self.logger = get_logger("Tools")

    # -----------------------------------------

    def _needs_approval(self, action):

        if action.approval == AFTER_READING:
            return bool(self.has_read)

        if action.approval == AFTER_PRIVATE:
            return PRIVATE in self.has_read

        return True

    # -----------------------------------------

    def call(self, name, arguments):
        """Run one tool. Problems come back as text so the AI can react."""

        tool = self.tools.get(name)

        if tool is None:
            return f"Error: there is no tool called {name}."

        if not isinstance(arguments, dict):
            return "Error: the arguments must be an object."

        # Small models like to add arguments that do not exist, or send null.
        arguments = {
            key: value for key, value in arguments.items()
            if key in tool.parameters and value is not None
        }

        missing = [key for key in tool.required if arguments.get(key) in ("", None)]

        if missing:
            return f"Error: missing {', '.join(missing)}. Ask the user for it."

        # Only the name is logged: arguments and results can be private.
        self.logger.info("Tool: %s", name)

        try:
            result = tool.run(**arguments)

            if isinstance(result, Action):

                if self._needs_approval(result) and not self.approve(result):
                    return "The user said no. It was NOT done. Do not try again."

                action, result = result, result.execute()

                if action.approval == ALWAYS or not tool.reads:
                    self.done.append(action.title)

        except ToolError as error:
            return f"Error: {error}"

        except Exception as error:
            self.logger.exception("Tool %s failed", name)
            return f"Error: {name} failed ({error})."

        if tool.reads:
            self.has_read.add(tool.reads)

        result = str(result)

        if len(result) > MAX_RESULT:
            result = result[:MAX_RESULT] + "\n[cut off]"

        return result
