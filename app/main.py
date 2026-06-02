import argparse
import json
import os
import subprocess  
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

    # Blueprint of all the tools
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
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The command to execute",
                        }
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
            unwrapped_data = json.loads(this_tool_request.function.arguments)

            # "Read"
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

            # "Write"
            elif this_tool_request.function.name == "Write":
                this_file_name = unwrapped_data.get("file_path")
                content_to_write = unwrapped_data.get("content")
                with open(this_file_name, "w") as actual_file:
                    actual_file.write(content_to_write)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": this_tool_request.id,
                        "content": f"Successfully wrote to {this_file_name}",
                    }
                )

            # "Bash"
            elif this_tool_request.function.name == "Bash":
                command_to_run = unwrapped_data.get("command")

                
                execution = subprocess.run(
                    command_to_run, shell=True, capture_output=True, text=True
                )

               
                command_result = execution.stdout + execution.stderr

               
                if not command_result:
                    command_result = "Command executed successfully with no output."

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": this_tool_request.id,
                        "content": command_result,
                    }
                )
                print(
                    f"DEBUG -> Executed Bash command: {command_to_run}",
                    file=sys.stderr,
                )


if __name__ == "__main__":
    main()