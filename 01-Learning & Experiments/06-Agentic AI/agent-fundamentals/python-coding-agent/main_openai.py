
# =========================================================
# IMPORT REQUIRED LIBRARIES
# =========================================================

import os
import json

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

# Import shared tool definitions and Python implementations.
# No changes to tools.py are required.
from tools_openai import TOOLS, TOOL_FUNCTIONS


# =========================================================
# 1. ENVIRONMENT CONFIGURATION
# =========================================================

# Load configuration values from the .env file.
load_dotenv()

# Read the OpenAI model name from environment variables.
MODEL = os.getenv("OPENAI_MODEL", "gpt-6.3-astra")

# Read the API key from the environment.
API_KEY = os.getenv("OPENAI_API_KEY")

# Stop execution if the API key is not configured.
if not API_KEY:
    raise ValueError(
        "OPENAI_API_KEY is missing. Please configure it in .env"
    )


# =========================================================
# 2. INITIALIZE OPENAI CLIENT
# =========================================================

# Initialize the official OpenAI Python client.
#
# Unlike the Ollama implementation, no custom base_url
# is required because we are connecting directly to
# the OpenAI cloud API.

client = OpenAI(
    api_key=API_KEY
)


# =========================================================
# 3. SYSTEM PROMPT
# =========================================================

# Defines the agent's role, responsibilities,
# behavioural instructions, and security restrictions.

SYSTEM_PROMPT = """
You are a local AI coding assistant.

Your job is to investigate and work with the user's project
using the tools provided to you.

Rules:

1. Use list_files to discover project files.
2. Use read_file to inspect source code.
3. Use search_code when you need to locate specific code.
4. Base your explanations only on the actual code you inspect.
5. Do not invent file paths or claim to have read files
   that you have not inspected.
6. Explain findings clearly and mention uncertainty.
7. You may create a new file only when the user
   explicitly requests a file change.
8. Never modify main.py, tools.py, .env or .gitignore.
9. Use the exact file path requested by the user.
10. Never invent an alternative filename.
11. Always provide complete file content when creating a file.
12. Follow every requirement specified by the user.
13. Never claim a file was created unless the tool confirms it.
    The Python application enforces file permissions.
    Never attempt to bypass those restrictions.
"""


# =========================================================
# 4. CONVERT TOOL DEFINITIONS
# =========================================================


def convert_tools_for_responses(chat_tools):
    """
    Convert Chat Completions tool definitions
    into Responses API function tool format.

    Supports:
    1. Chat Completions nested function format.
    2. Responses API flat function format.
    3. Other Responses API tool definitions.

    Args:
        chat_tools (list): Existing tool definitions.

    Returns:
        list: Tool definitions compatible with Responses API.
    """

    responses_tools = []

    for tool in chat_tools:

        # Already in Responses API format
        if tool.get("type") == "function" and "name" in tool:
            responses_tools.append(tool)

        # Chat Completions format
        elif tool.get("type") == "function" and "function" in tool:

            function_definition = tool["function"]

            responses_tool = {
                "type": "function",
                "name": function_definition["name"],
                "description": function_definition.get("description", ""),
                "parameters": function_definition.get("parameters", {})
            }

            # Preserve optional strict-mode configuration
            if "strict" in function_definition:
                responses_tool["strict"] = function_definition["strict"]

            responses_tools.append(responses_tool)

        else:
            # Preserve other tool definitions
            responses_tools.append(tool)

    return responses_tools



# Convert the existing tool schemas once during initialization.
RESPONSES_TOOLS = convert_tools_for_responses(TOOLS)


# =========================================================
# 5. TOOL EXECUTION FUNCTION
# =========================================================

def execute_tool(tool_name, arguments):
    """
    Execute a Python tool requested by the OpenAI model.

    This function acts as a bridge between the LLM's
    function-calling interface and the Python functions
    registered in TOOL_FUNCTIONS.

    Execution flow:

        1. Look up the requested tool.
        2. Verify that the tool exists.
        3. Execute the corresponding Python function.
        4. Return the execution result.
        5. Handle unexpected execution errors.

    Args:
        tool_name (str): Name of the requested tool.
        arguments (dict): Arguments supplied by the LLM.

    Returns:
        str: Tool execution result or error message.
    """

    # Look up the requested Python function in the registry.
    function = TOOL_FUNCTIONS.get(tool_name)

    # Reject unknown tool names.
    if function is None:
        return "Unknown tool: " + tool_name

    try:

        # Execute the Python function using the supplied arguments.
        #
        # Example:
        # {"path": "sample-project/app/auth.py"}
        #
        # Becomes:
        # read_file(path="sample-project/app/auth.py")

        result = function(**arguments)

        # Convert the result into a string before returning it
        # to the OpenAI API.
        return str(result)

    except Exception as error:

        # Handle errors during tool execution.
        return "Tool execution failed: " + str(error)


# =========================================================
# 6. MAIN AGENT ORCHESTRATION FUNCTION
# =========================================================

def run_agent(user_task):
    """
    Execute the AI agent for a given user request.

    Implements the Agentic Loop using OpenAI Responses API.

    Execution pattern:

        1. Receive the user's request.
        2. Send the request and system instructions to OpenAI.
        3. Allow the model to select an appropriate tool.
        4. Execute the requested Python function.
        5. Return the tool result to the model.
        6. Allow the model to reason using the tool result.
        7. Repeat until the model produces a final response.

    Args:
        user_task (str): Task or question provided by the user.

    Returns:
        None: Prints the agent's final response.
    """

    # -----------------------------------------------------
    # STEP 1: INITIALIZE CONVERSATION CONTEXT
    # -----------------------------------------------------

    # Store the user's initial request.
    #
    # Responses API uses the input parameter to maintain
    # the conversation context.

    input_items = [
        {
            "role": "user",
            "content": user_task
        }
    ]


    # -----------------------------------------------------
    # STEP 2: CONFIGURE EXECUTION LIMIT
    # -----------------------------------------------------

    # Maximum number of LLM interaction cycles.
    # Prevents unlimited agent execution.

    max_steps = 10


    # -----------------------------------------------------
    # STEP 3: START THE AGENTIC LOOP
    # -----------------------------------------------------

    for step in range(max_steps):

        print("\nThinking...")


        # -------------------------------------------------
        # STEP 3A: SEND REQUEST TO OPENAI
        # -------------------------------------------------

        try:

            # Send the conversation context to OpenAI.
            #
            # model:
            # Specifies the OpenAI model.
            #
            # instructions:
            # Defines the agent's role and behaviour.
            #
            # input:
            # Contains the user request and previous
            # model responses and tool execution results.
            #
            # tools:
            # Provides the available function definitions.
            #
            # tool_choice="auto":
            # Allows the model to decide whether a tool
            # should be executed or a direct answer returned.

            response = client.responses.create(
                model=MODEL,
                instructions=SYSTEM_PROMPT,
                input=input_items,
                tools=RESPONSES_TOOLS,
                tool_choice="auto"
            )

        except OpenAIError as error:

            # Handle API-related errors such as:
            # Authentication failures, rate limits,
            # connection problems, and invalid requests.

            print("\nOpenAI API error:", error)
            return


        # -------------------------------------------------
        # STEP 3B: EXTRACT MODEL RESPONSE
        # -------------------------------------------------

        # Append the complete response output to the
        # conversation history.
        #
        # This preserves the model's response items,
        # including function calls and other output items,
        # for the next interaction.

        input_items.extend(response.output)


        # -------------------------------------------------
        # STEP 3C: IDENTIFY FUNCTION CALLS
        # -------------------------------------------------

        # Extract function calls requested by the model.
        #
        # Responses API represents these as output items
        # having type="function_call".

        tool_calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]


        # If the model has not requested any tools,
        # consider its response to be the final answer.

        if not tool_calls:

            print("\nAgent:\n")

            # Display the final text generated by the model.
            print(response.output_text or "")

            return


        # -------------------------------------------------
        # STEP 4: EXECUTE REQUESTED TOOLS
        # -------------------------------------------------

        # Process each function call returned by the model.
        #
        # A single model response may contain multiple
        # function calls.

        for tool_call in tool_calls:

            # Extract the requested function name.
            tool_name = tool_call.name

            try:

                # Convert the function arguments from JSON
                # into a Python dictionary.

                arguments = json.loads(tool_call.arguments)

                # Ensure the arguments have the expected structure.
                if not isinstance(arguments, dict):
                    raise ValueError(
                        "Tool arguments must be a JSON object."
                    )

            except (json.JSONDecodeError, ValueError):

                # Reject malformed function arguments.
                result = "Invalid tool arguments."

            else:

                # Display the tool name and arguments.
                print(
                    "\nExecuting tool:",
                    tool_name,
                    arguments
                )

                # Execute the requested Python function.
                result = execute_tool(
                    tool_name,
                    arguments
                )


            # -------------------------------------------------
            # STEP 5: RETURN TOOL RESULT TO OPENAI
            # -------------------------------------------------

            # Append the tool execution result to the
            # conversation history.
            #
            # type="function_call_output":
            # Identifies this message as a function result.
            #
            # call_id:
            # Associates the result with the exact function
            # call requested by the model.
            #
            # output:
            # Contains the result returned by Python.

            input_items.append({
                "type": "function_call_output",
                "call_id": tool_call.call_id,
                "output": result[:10000]
            })


        # The loop continues.
        #
        # OpenAI receives the updated conversation context,
        # including the previous function calls and results.
        #
        # The model can now decide whether to:
        #   - Call another function.
        #   - Analyse the returned information.
        #   - Generate its final response.


    # -----------------------------------------------------
    # STEP 6: HANDLE MAXIMUM EXECUTION LIMIT
    # -----------------------------------------------------

    print("Maximum agent steps reached.")


# =========================================================
# 7. APPLICATION ENTRY POINT
# =========================================================

# Execute the interactive application only when this
# Python file is run directly.

if __name__ == "__main__":

    print("OpenAI Coding Agent")
    print("Model:", MODEL)

    # Interactive CLI loop.
    # Continue accepting user requests until exit or quit.

    while True:

        user_task = input("\nYou: ").strip()

        # Exit the application.
        if user_task.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        # Ignore empty requests.
        if not user_task:
            continue

        # Execute the agent for the user's request.
        run_agent(user_task)
