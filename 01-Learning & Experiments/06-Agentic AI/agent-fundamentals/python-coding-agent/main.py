
# =========================================================
# IMPORT REQUIRED LIBRARIES
# =========================================================

import os
import json

# os:
# Used to access environment variables such as model name,
# API endpoint, and API key.

# json:
# Used to convert the JSON arguments returned by the LLM
# into Python dictionaries before executing tools.


# =========================================================
# IMPORT EXTERNAL DEPENDENCIES
# =========================================================

from dotenv import load_dotenv
from openai import OpenAI

# Import the tool definitions and Python implementations
# from the separate tools.py module.
#
# TOOLS:
# Contains JSON schemas describing the available tools.
# These schemas are passed to the LLM.
#
# TOOL_FUNCTIONS:
# Contains the mapping between tool names and their
# corresponding Python functions.

from tools import TOOLS, TOOL_FUNCTIONS


# =========================================================
# 1. ENVIRONMENT CONFIGURATION
# =========================================================

# Load environment variables from the .env file.
# This allows configuration values to remain outside
# the application source code.

load_dotenv()


# Read the LLM model name from the environment.
# If OPENAI_MODEL is not configured, use qwen3:14b.
#
# This allows switching between supported models
# without changing the application code.

MODEL = os.getenv("OPENAI_MODEL", "qwen3:14b")


# =========================================================
# 2. INITIALIZE LLM CLIENT
# =========================================================

# Initialize the OpenAI Python client.
#
# Although the OpenAI SDK is used, the application connects
# to a locally hosted Ollama server through its
# OpenAI-compatible API endpoint.
#
# base_url:
# Specifies the API endpoint exposed by Ollama.
#
# api_key:
# Ollama does not require a conventional OpenAI API key
# for local usage. "ollama" is used as a placeholder.
#
# This approach allows the application to use the OpenAI
# SDK while running an LLM locally.

client = OpenAI(
    base_url=os.getenv(
        "OPENAI_BASE_URL",
        "http://localhost:11434/v1"
    ),
    api_key=os.getenv("OPENAI_API_KEY", "ollama")
)


# =========================================================
# 3. SYSTEM PROMPT - AGENT BEHAVIOUR AND INSTRUCTIONS
# =========================================================

# Defines the agent's role, responsibilities, and operating rules.
#
# The system prompt provides behavioural instructions to the LLM.
# It tells the model:
#   - What role it should perform.
#   - Which tools are available.
#   - When to use each tool.
#   - What security restrictions it must follow.
#   - How to communicate its findings.
#
# IMPORTANT:
# The system prompt guides the LLM's behaviour.
# Actual file-system permissions and security restrictions
# must be enforced by the Python tool implementations.

SYSTEM_PROMPT = """
        You are a local AI coding assistant.
        Your job is to investigate and work with the user's project
        using the tools provided to you.
        Rules:
        1. Use list_files to discover project files.
        2. Use read_file to inspect source code.
        3. Use search_code when you need to locate specific code.
        4. Base your explanations only on the actual code you inspect.
        5. Do not invent file paths or claim to have read files that you have not inspected.
        6. Explain findings clearly and mention uncertainty.
        7. You may create a new file only when the user explicitly requests a file change.
        8. Never modify main.py, tools.py, .env or .gitignore.
        9. Use the exact file path requested by the user.
        10. Never invent an alternative filename.
        11. Always provide complete file content when creating a file.
        12. Follow every requirement specified by the user.
        13. Never claim a file was created unless the tool confirms it. The Python application enforces file permissions.Never attempt to bypass those restrictions.
        """


# =========================================================
# 4. TOOL EXECUTION FUNCTION
# =========================================================

def execute_tool(tool_name, arguments):
    """
    Execute a Python tool requested by the LLM.

    This function acts as a bridge between the LLM's
    tool-calling interface and the actual Python functions
    registered in TOOL_FUNCTIONS.

    Execution flow:
        1. Look up the requested tool by its name.
        2. Verify that the tool exists.
        3. Execute the corresponding Python function
           with the arguments supplied by the LLM.
        4. Convert the result into a string.
        5. Handle unexpected execution errors.

    Args:
        tool_name (str): Name of the requested tool.
        arguments (dict): Arguments required by the tool.

    Returns:
        str: Tool execution result or an error message.
    """

    # Look up the Python function associated with the
    # requested tool name in the tool registry.
    #
    # Example:
    # tool_name = "read_file"
    # function = read_file

    function = TOOL_FUNCTIONS.get(tool_name)

    # Reject the request if the tool name is not registered.
    # This prevents execution of arbitrary Python functions.
    if function is None:
        return "Unknown tool: " + tool_name

    try:
        # Execute the selected Python function by passing
        # the arguments received from the LLM.
        #
        # The ** operator unpacks the dictionary into
        # keyword arguments.
        #
        # Example:
        # {"path": "sample-project/main.py"}
        #
        # Becomes:
        # read_file(path="sample-project/main.py")

        result = function(**arguments)

        # Convert the tool result into a string because
        # tool responses are passed back to the LLM as text.
        return str(result)

    except Exception as error:

        # Handle unexpected errors during tool execution.
        # Return the error as a tool response so the agent
        # can understand that the operation failed.
        return "Tool execution failed: " + str(error)


# =========================================================
# 5. MAIN AGENT ORCHESTRATION FUNCTION
# =========================================================

def run_agent(user_task):
    """
    Execute the AI agent for a given user request.

    This function implements the main agent execution loop.

    It coordinates communication between:
        - User
        - LLM
        - Tool-calling interface
        - Python tool execution layer

    Agent execution follows this pattern:

        1. Receive the user's request.
        2. Send the request and system instructions to the LLM.
        3. Allow the LLM to decide whether a tool is required.
        4. Execute the requested tool, if any.
        5. Return the tool result to the LLM.
        6. Allow the LLM to reason using the tool result.
        7. Repeat until the LLM provides a final response
           or the maximum number of iterations is reached.

    Args:
        user_task (str): Task or question provided by the user.

    Returns:
        None: Prints the agent's final response to the console.
    """

    # -----------------------------------------------------
    # STEP 1: INITIALIZE CONVERSATION CONTEXT
    # -----------------------------------------------------

    # Create the conversation message history.
    #
    # System message:
    # Defines the agent's role, instructions, and restrictions.
    #
    # User message:
    # Contains the actual task that the agent needs to perform.
    #
    # This message history is maintained throughout the
    # current agent execution so the LLM has access to
    # previous tool calls and their results.

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": user_task
        }
    ]


    # -----------------------------------------------------
    # STEP 2: CONFIGURE AGENT EXECUTION LIMIT
    # -----------------------------------------------------

    # Define the maximum number of LLM interaction cycles.
    #
    # This prevents the agent from entering an infinite
    # reasoning or tool-calling loop.
    #
    # Each iteration allows the LLM to respond or request
    # one or more tool executions.

    max_steps = 10


    # -----------------------------------------------------
    # STEP 3: START THE AGENT REASONING LOOP
    # -----------------------------------------------------

    for step in range(max_steps):

        print("\nThinking...")


        # -------------------------------------------------
        # STEP 3A: SEND REQUEST TO THE LLM
        # -------------------------------------------------

        # Send the conversation history to the LLM.
        #
        # model:
        # Specifies which LLM should process the request.
        #
        # messages:
        # Contains system instructions, user request,
        # previous assistant responses, and tool results.
        #
        # tools:
        # Provides the available tool definitions so the
        # LLM can decide which tools it needs.
        #
        # tool_choice="auto":
        # Allows the LLM to decide whether to answer directly
        # or request execution of one or more tools.
        #
        # temperature=0:
        # Reduces response randomness and encourages
        # more consistent outputs.

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0
        )


        # -------------------------------------------------
        # STEP 3B: EXTRACT THE LLM RESPONSE
        # -------------------------------------------------

        # Extract the assistant's response from the API result.
        #
        # The response may contain:
        #   1. A normal text response.
        #   2. One or more tool-calling requests.
        #
        # The agent needs to inspect this response to determine
        # the next action.

        assistant_message = response.choices[0].message


        # Add the assistant's complete response to the
        # conversation history.
        #
        # model_dump() converts the SDK message object into
        # a dictionary that can be included in subsequent
        # API requests.
        #
        # exclude_none=True removes fields with None values
        # to keep the message structure clean.

        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )


        # -------------------------------------------------
        # STEP 3C: CHECK WHETHER THE LLM REQUESTED A TOOL
        # -------------------------------------------------

        # Extract all tool calls requested by the LLM.
        #
        # If the LLM does not request any tools, tool_calls
        # will be None or empty.

        tool_calls = assistant_message.tool_calls


        # If there are no tool calls, the LLM has completed
        # its current task and provided a final response.

        if not tool_calls:

            print("\nAgent:\n")

            # Display the final response generated by the LLM.
            print(assistant_message.content or "")

            # Exit the agent execution function.
            return


        # -------------------------------------------------
        # STEP 4: EXECUTE REQUESTED TOOLS
        # -------------------------------------------------

        # Process each tool call requested by the LLM.
        #
        # A single LLM response may request multiple tools.
        # Each tool call is executed independently.

        for tool_call in tool_calls:

            # Extract the requested tool name.
            # Example: "list_files", "read_file", etc.

            tool_name = tool_call.function.name

            try:
                # The LLM provides tool arguments in JSON format.
                #
                # Convert the JSON string into a Python dictionary
                # so it can be passed to the corresponding function.

                arguments = json.loads(
                    tool_call.function.arguments
                )

            except json.JSONDecodeError:

                # Handle invalid JSON returned by the LLM.
                # Do not attempt to execute the tool with
                # malformed arguments.

                result = "Invalid tool arguments."

            else:

                # Display the tool name and its arguments.
                # This helps the user understand which operation
                # the agent is performing.

                print(
                    "\nExecuting tool:",
                    tool_name,
                    arguments
                )

                # Execute the requested Python function through
                # the centralized tool execution mechanism.

                result = execute_tool(
                    tool_name,
                    arguments
                )


            # -------------------------------------------------
            # STEP 5: RETURN TOOL RESULT TO THE LLM
            # -------------------------------------------------

            # Append the tool execution result to the
            # conversation history.
            #
            # role="tool":
            # Identifies this message as a tool response.
            #
            # tool_call_id:
            # Associates the result with the exact tool call
            # requested by the LLM.
            #
            # content:
            # Contains the result returned by the Python function.
            #
            # The result is truncated to 10,000 characters
            # to limit the amount of information sent back
            # to the LLM.

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result[:10000]
            })


        # After the tool results have been added to the
        # conversation history, the loop continues.
        #
        # The LLM receives the updated history and can:
        #   - Interpret the tool results.
        #   - Request another tool.
        #   - Provide its final response.


    # -----------------------------------------------------
    # STEP 6: HANDLE MAXIMUM ITERATION LIMIT
    # -----------------------------------------------------

    # If the agent has used all allowed iterations without
    # producing a final response, stop execution and notify
    # the user.

    print("Maximum agent steps reached.")


# =========================================================
# 6. APPLICATION ENTRY POINT
# =========================================================

# This condition ensures that the interactive application
# starts only when this Python file is executed directly.
#
# If this file is imported as a module by another Python
# program, the interactive loop will not automatically run.

if __name__ == "__main__":

    # Display the application name.
    print("Local AI Coding Agent")

    # Display the currently configured LLM model.
    print("Model:", MODEL)


    # -----------------------------------------------------
    # INTERACTIVE USER INPUT LOOP
    # -----------------------------------------------------

    # Keep accepting user requests until the user explicitly
    # enters "exit" or "quit".

    while True:

        # Read the user's task from the terminal.
        # strip() removes unnecessary leading and trailing spaces.

        user_task = input("\nYou: ").strip()


        # Check whether the user wants to terminate the application.
        # lower() makes the comparison case-insensitive.

        if user_task.lower() in ["exit", "quit"]:

            print("Goodbye!")

            # Terminate the interactive application.
            break


        # Ignore empty user inputs and ask for another request.

        if not user_task:
            continue


        # Pass the user's request to the agent orchestration
        # function for processing.

        run_agent(user_task)
