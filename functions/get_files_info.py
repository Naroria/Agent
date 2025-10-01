import os
import subprocess
from google.genai import types
from config import MAX_CHARS

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Gets the file's content with 10,000 characters limit in the specified file's path, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file, relative to the working directory.",
            ),
        },
    ),
)

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a Python file within the working directory and returns the output from the interpreter. If there is no mention of an arguments, arguments aren't needed",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="Path to the Python file to execute, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(
                    type=types.Type.STRING,
                    description="Optional arguments to pass to the Python file.",
                ),
                description="Optional arguments to pass to the Python file.",
            ),
        },
        required=["file_path"],
    ),
)

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Overwrites the file or writes the new file if there is none with the specified content in the specified file's path along with number of characters written, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file, relative to the working directory.",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The content to be written.",
            ),
        },
    ),
)

def get_files_info(working_directory, directory="."):
    output = f"Result for {directory}:"
    dir_path = os.path.abspath(os.path.join(working_directory, directory))
    if not os.path.isdir(dir_path):
        output += f'\n    Error: "{directory}" is not a directory'
        return output
    elif dir_path.startswith(os.path.abspath(working_directory)):
        names = os.listdir(dir_path)
        for name in names:
            name_path = os.path.abspath(os.path.join(dir_path, name))
            output += f"\n- {name}: file_size={os.path.getsize(name_path)} bytes, is_dir={os.path.isdir(name_path)}"
        return output
    else:
        output += f'\n    Error: Cannot list "{directory}" as it is outside the permitted working directory'
        return output

def get_file_content(working_directory, file_path):
    output = ""
    abs_file_path = os.path.abspath(os.path.join(working_directory, file_path))
    if not os.path.isfile(abs_file_path):
        output += f'Error: File not found or is not a regular file: "{file_path}"'
        return output
    elif abs_file_path.startswith(os.path.abspath(working_directory)):
        content = open(abs_file_path, "r")
        if len(content.read()) <= MAX_CHARS:
            content.seek(0)
            read_content = content.read()
            output += f"{read_content}"
        else:
            content.seek(0)
            read_content = content.read(MAX_CHARS)
            output += f'{read_content}\n[...File "{file_path}" truncated at 10000 characters]'
        return output
    else:
        output += f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
        return output

def write_file(working_directory, file_path, content):
    output = ""
    abs_file_path = os.path.abspath(os.path.join(working_directory, file_path))
    dir_file = os.path.dirname(abs_file_path)
    if not abs_file_path.startswith(os.path.abspath(working_directory)): 
        output += f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
        return output
    elif not os.path.exists(dir_file):
        os.makedirs(dir_file)
        old_content = open(abs_file_path, "w")
        old_content.write(content)
        output += f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
        return output
    else:
        old_content = open(abs_file_path, "w")
        old_content.write(content)
        output += f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
        return output

def run_python_file(working_directory, file_path, args=None):
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(os.path.join(working_directory, file_path))
    if not abs_file_path.startswith(abs_working_dir):
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    if not os.path.exists(abs_file_path):
        return f'Error: File "{file_path}" not found.'
    if not file_path.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'
    try:
        commands = ["python", abs_file_path]
        if args:
            commands.extend(args)
        result = subprocess.run(
            commands,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=abs_working_dir,
        )
        output = []
        if result.stdout:
            output.append(f"STDOUT:\n{result.stdout}")
        if result.stderr:
            output.append(f"STDERR:\n{result.stderr}")

        if result.returncode != 0:
            output.append(f"Process exited with code {result.returncode}")

        return "\n".join(output) if output else "No output produced."
    except Exception as e:
        return f"Error: executing Python file: {e}"

def call_function(function_call_part, verbose=False):
    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")
    function_dict = {"get_files_info":get_files_info, "get_file_content":get_file_content, "run_python_file":run_python_file, "write_file":write_file,}
    function_call_part.args["working_directory"] = "calculator"
    function_name = function_call_part.name
    function_result = function_dict[function_name](**function_call_part.args)
    if not function_call_part.name in ["get_files_info", "get_file_content", "run_python_file", "write_file",]:
        return types.Content(role="tool", parts=[types.Part.from_function_response(name=function_name,response={"error": f"Unknown function: {function_name}"},)],)
    else:
        return types.Content(role="tool",parts=[types.Part.from_function_response(name=function_name,response={"result": function_result},)],)