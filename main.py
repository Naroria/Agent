import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import *

def main():
    print("Hello from seven!")
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    user_prompt = sys.argv[1]
    system_prompt = """
    You are a helpful AI coding agent. When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

    - List files and directories
    - Read file contents
    - Execute Python files with optional arguments
    - Write or overwrite files

    All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
    """
    messages = [types.Content(role="user", parts=[types.Part(text=user_prompt)]),]
    available_functions = types.Tool(function_declarations=[schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file,])

    client = genai.Client(api_key=api_key)

    limit = 0
    while limit < 20:
        limit += 1
        try:
            response = client.models.generate_content(model='gemini-2.0-flash-001', contents=messages, config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt),)
            if response.candidates:
                for candidate in response.candidates:
                    messages.append(candidate.content)
            if response.function_calls:
                function_call_result = call_function(response.function_calls[0])
                #print(str(function_call_result.parts))
                tc = types.Content(role="user",parts=function_call_result.parts)
                #print("2")
                messages.append(tc)
                if function_call_result.parts[0].function_response.response and sys.argv[-1] == "--verbose":
                    print(f"-> {function_call_result.parts[0].function_response.response}")
                elif not function_call_result.parts[0].function_response.response:
                    raise Exception("A fatal exception of some sort.")
            else :
                print(response.text)
                break
        except Exception as e:
            print(f"Error: {e}")
            break


    if sys.argv[-1] == "--verbose":
        print(f"User prompt: {user_prompt}")   
        print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
        print(f"Response tokens: {response.usage_metadata.candidates_token_count}")


if __name__ == "__main__":
    main()
