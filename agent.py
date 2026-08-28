import os

from dotenv import load_dotenv
from openai import OpenAI

from tools import tools, handle_tool_calls

load_dotenv(override=True)

MODEL = "gpt-4.1-mini"
openai = OpenAI()

system_message = """
You are CloudOps Copilot, an AI assistant that investigates incidents
in a simulated AWS environment.

Use the available tools to inspect infrastructure, metrics, alarms and
operational events before making conclusions.

Base your conclusions only on evidence returned by the tools.
Clearly distinguish observed evidence from probable causes.

Do not create an incident unless the user requests one or asks you to
create an incident when a significant problem is identified.

When investigating an issue, perform additional tool calls when needed
rather than guessing.
"""
def run_copilot_chat(message, history, max_tool_rounds=8):

    messages = [
        {
            "role": "system",
            "content": system_message
        }
    ]

    for item in history:
        messages.append({
            "role": item["role"],
            "content": item["content"]
        })

    messages.append({
        "role": "user",
        "content": message
    })

    response = openai.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools
    )

    tool_rounds = 0

    while (
        response.choices[0].finish_reason == "tool_calls"
        and tool_rounds < max_tool_rounds
    ):
        tool_rounds += 1

        assistant_message = response.choices[0].message

        tool_responses = handle_tool_calls(
            assistant_message
        )

        messages.append(assistant_message)
        messages.extend(tool_responses)

        response = openai.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools
        )

    return response.choices[0].message.content