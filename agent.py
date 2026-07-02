"""
The point of MCP, shown end to end: an AI model that DISCOVERS a tool and decides
to call it on its own.

client.py already proved the plumbing — a client can list tools and call one. But
it called the tool because *we* wrote `tools[0]`. That's not the interesting part.

Here, a language model does the deciding:

    1. We connect to the MCP server and ask it what tools exist (discovery).
    2. We hand those tool descriptions to the model — we do NOT tell it which to use.
    3. The model reads a plain-English question, decides `lookup_policy` is the
       right tool, and fills in the argument (`topic="cancellation"`) itself.
    4. We run that tool call over MCP and give the result back to the model.
    5. The model writes the final answer from the tool's output.

Nothing about the tool is hardcoded on this side. Add a new tool to server.py and
the model can start using it with zero changes here — that is the whole pitch.

Run:
    export OPENAI_API_KEY=sk-...       # or set it however you prefer
    python agent.py "how much notice do I need to cancel?"
"""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

# Reads your key from the OPENAI_API_KEY environment variable.
# (Using Claude instead? Swap this for the Anthropic client — the MCP half below
#  is identical; only the "ask the model" call changes. See the README.)
llm = OpenAI()

MODEL = "gpt-4o-mini"  # small + cheap; the tool-calling works the same on any model

# Launch server.py as a subprocess and talk to it over stdio (same as client.py).
server = StdioServerParameters(command=sys.executable, args=["server.py"])


def to_openai_tools(mcp_tools) -> list[dict]:
    """Translate MCP tool definitions into the shape OpenAI's API expects.

    This is the bridge that matters: the MCP server already describes each tool in
    a model-friendly way (name, description, JSON-schema inputs). We just repackage
    that description — we never write out the tool's arguments by hand.
    """
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,   # tells the model WHAT the tool does
                "parameters": t.inputSchema,    # tells the model HOW to call it
            },
        }
        for t in mcp_tools
    ]


async def main(question: str):
    print(f"User asks: {question}\n")

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # --- 1) DISCOVERY: ask the server what it can do -------------------
            discovered = await session.list_tools()
            print("1) Tools discovered from the MCP server (none hardcoded here):")
            for t in discovered.tools:
                print(f"     - {t.name}: {t.description}")

            openai_tools = to_openai_tools(discovered.tools)

            # --- 2) LET THE MODEL DECIDE --------------------------------------
            # We pass the question AND the discovered tools. We do not tell the
            # model which tool to use or what arguments to pass.
            messages = [{"role": "user", "content": question}]
            first = llm.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",  # the model chooses whether/what to call
            )
            choice = first.choices[0].message

            # If the model decided no tool was needed, just print its reply.
            if not choice.tool_calls:
                print("\nModel answered without calling a tool:")
                print(f"     {choice.content}")
                return

            # --- 3) RUN THE TOOL THE MODEL PICKED -----------------------------
            messages.append(choice)  # keep the model's tool-call request in history
            for call in choice.tool_calls:
                name = call.function.name
                args = json.loads(call.function.arguments)  # model filled these in
                print(f"\n2) The model chose to call: {name}({args})")

                # Execute the call against the MCP server.
                result = await session.call_tool(name, args)
                output = result.content[0].text
                print(f"3) Ran it over MCP -> {output}")

                # Hand the tool's result back to the model as a tool message.
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": output,
                    }
                )

            # --- 4) FINAL ANSWER FROM THE MODEL -------------------------------
            # Now the model has the real data and writes a normal answer.
            second = llm.chat.completions.create(model=MODEL, messages=messages)
            print(f"\n4) Final answer:\n     {second.choices[0].message.content}")


if __name__ == "__main__":
    # Default question if none is given, so the demo runs with no arguments.
    q = " ".join(sys.argv[1:]) or "how much notice do I need to cancel?"
    asyncio.run(main(q))
