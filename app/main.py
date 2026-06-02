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

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[{
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path to the file to read"
                        }
                    },
                    "required": ["file_path"]
                }
            }
        }]
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    message = chat.choices[0].message

    if message.tool_calls:
        # message has content and tool_calls. Here, we are handling the 2nd attribute.

        # tool_calls has multiple entries but we pick only the first one here.
        this_tool_request = message.tool_calls[0]

        # Is our tool named "Read"?
        if this_tool_request.function.name == "Read":

            # Claude sent the file name wrapped up tightly in text.
            # json.loads() unwraps it so Python can read the file path.
            unwrapped_data = json.loads(this_tool_request.function.arguments)
            this_file_name = unwrapped_data.get("file_path")

            # Now, Python opens the actual file on user's device
            with open(this_file_name, "r") as actual_file:
                file_contents = actual_file.read()  # Read everything inside it

            # Print the contents of the file out onto the screen for CodeCrafters to see
            print(file_contents, end="")

    else:
        # Claude didn't ask for a tool, it just talked normally.
        # So we just print out its normal text message response.
        if message.content:
            print(message.content)

    # TODO: Uncomment the following line to pass the first stage
    #print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
