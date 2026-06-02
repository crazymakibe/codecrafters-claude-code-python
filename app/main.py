import argparse
import json
import os
import sys

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages = [{"role": "user", "content": args.p}]

    # 1. UPDATED BLUEPRINT: Now includes BOTH Read and Write tools
    tools_blueprint = [
        {
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path to the file to read",
                        }
                    },
                    "required": ["file_path"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to",
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file",
                        },
                    },
                },
            },
        },
    ]

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5", messages=messages, tools=tools_blueprint
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        message = chat.choices[0].message
        messages.append(message)

        if not message.tool_calls:
            if message.content:
                print(message.content)
            break

        for this_tool_request in message.tool_calls:
            # Unwrap the arguments (this is the same for both tools)
            unwrapped_data = json.loads(this_tool_request.function.arguments)

            # === TOOL 1: READ ===
            if this_tool_request.function.name == "Read":
                this_file_name = unwrapped_data.get("file_path")

                with open(this_file_name, "r") as actual_file:
                    file_contents = actual_file.read()

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": this_tool_request.id,
                        "content": file_contents,
                    }
                )
                print(
                    f"DEBUG -> Executed Read tool for {this_file_name}",
                    file=sys.stderr,
                )

            # === TOOL 2: WRITE (NEW STUFF) ===
            elif this_tool_request.function.name == "Write":
                this_file_name = unwrapped_data.get("file_path")
                content_to_write = unwrapped_data.get("content")

                # "w" mode automatically creates the file or completely overwrites it
                with open(this_file_name, "w") as actual_file:
                    actual_file.write(content_to_write)

                # Send a confirmation message back to Claude's memory loop
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": this_tool_request.id,
                        "content": f"Successfully wrote to {this_file_name}",
                    }
                )
                print(
                    f"DEBUG -> Executed Write tool for {this_file_name}",
                    file=sys.stderr,
                )


if __name__ == "__main__":
    main()