from file_operations import (
    list_files,
    read_file,
    search_code,
    write_file
)


# ---------------------------------------------------------
# 1. LLM TOOL DEFINITIONS
# ---------------------------------------------------------

# Defines the available tools and their JSON schemas.
#
# These definitions are provided to the LLM through the
# function/tool-calling interface.
#
# The LLM uses:
#   - name: To identify the tool it wants to execute.
#   - description: To understand when the tool should be used.
#   - parameters: To understand the expected input arguments.
#
# IMPORTANT:
# These schemas describe the tools to the LLM.
# They do not execute the Python functions themselves.

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files inside a project directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directory to inspect."
                    }
                },
                "required": ["directory"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a project file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path of the file."
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": "Search for text inside project files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Text to search for."
                    },
                    "directory": {
                        "type": "string",
                        "description": "Directory to search."
                    }
                },
                "required": ["query", "directory"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Propose creation of a new file. "
                "The user must approve the displayed changes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path of the new file."
                    },
                    "content": {
                        "type": "string",
                        "description": "Complete file content."
                    }
                },
                "required": ["path", "content"]
            }
        }
    }
]


# ---------------------------------------------------------
# 7. TOOL EXECUTION REGISTRY
# ---------------------------------------------------------

# Maps the function names exposed to the LLM to their
# corresponding Python implementations.
#
# When the LLM requests a tool by name, the agent's execution
# loop can use this dictionary to locate and execute the
# appropriate Python function.
#
# Example:
# TOOL_FUNCTIONS["read_file"]("sample-project/main.py")
#
# This separation allows the agent to discover and execute
# tools dynamically using their registered names.

TOOL_FUNCTIONS = {
    "list_files": list_files,
    "read_file": read_file,
    "search_code": search_code,
    "write_file": write_file
}
