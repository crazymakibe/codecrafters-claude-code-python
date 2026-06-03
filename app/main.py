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
    tools = [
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
            model="anthropic/claude-haiku-4.5", messages=messages, tools=tools
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        message = chat.choices[0].message
        messages.append(message)

        if not message.tool_calls:
            if message.content:
                print(message.content)
            break

        for response in message.tool_calls:
            unwrapped_data = json.loads(response.function.arguments)

            # "Read"
            if response.function.name == "Read":
                file_ = unwrapped_data.get("file_path")
                with open(file_, "r") as cur:
                    cur_content = cur.read()

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": response.id,
                        "content": cur_content,
                    }
                )

            # "Write"
            elif response.function.name == "Write":
                file_ = unwrapped_data.get("file_path")
                cur_content = unwrapped_data.get("content")
                with open(file_, "w") as cur:
                    cur.write(cur_content)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": response.id,
                        "content": f"Successfully wrote to {file_}",
                    }
                )

            # "Bash"
            elif response.function.name == "Bash":
                command = unwrapped_data.get("command")

                
                execution = subprocess.run(
                    command, shell=True, capture_output=True, text=True
                )

               
                res = execution.stdout + execution.stderr

               
                if not res:
                    res = "Command executed successfully with no output."

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": response.id,
                        "content": res,
                    }
                )
                print(
                    f"DEBUG -> Executed Bash command: {command}",
                    file=sys.stderr,
                )


if __name__ == "__main__":
    main()