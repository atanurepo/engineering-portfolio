
# =========================================================
# OPENAI TOOL DEFINITIONS AND REGISTRY
# =========================================================

# Import the actual file-management implementations
# from the shared module.
#
# These functions are provider-independent.
# They can be reused by Ollama, OpenAI, or other LLM providers.

from file_operations import (
    list_files,
    read_file,
    search_code,
    write_file
)


# =========================================================
# 1. OPENAI RESPONSES API TOOL DEFINITIONS
# =========================================================

# Defines the tools exposed to the OpenAI model.
#
# Responses API uses a flat function definition structure.
# Unlike Chat Completions, the function properties are
# defined directly inside the tool object.
#
# strict=True enables strict schema adherence.
# additionalProperties=False prevents unexpected arguments.
#
# All properties are included in required to satisfy
# strict JSON Schema requirements.


TOOLS = [

    # -----------------------------------------------------
    # TOOL 1: LIST PROJECT FILES
    # -----------------------------------------------------

    {
        "type": "function",
        "name": "list_files",
        "description": (
            "List files recursively inside a project directory. "
            "Use this tool to discover project files and "
            "understand the repository structure."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": (
                        "Relative directory path to inspect. "
                        "Use '.' to inspect the project root."
                    )
                }
            },
            "required": ["directory"],
            "additionalProperties": False
        },
        "strict": True
    },


    # -----------------------------------------------------
    # TOOL 2: READ FILE CONTENT
    # -----------------------------------------------------

    {
        "type": "function",
        "name": "read_file",
        "description": (
            "Read the contents of a project file. "
            "Use this tool to inspect source code, "
            "configuration files, or documentation."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": (
                        "Relative path of the file to read."
                    )
                }
            },
            "required": ["path"],
            "additionalProperties": False
        },
        "strict": True
    },


    # -----------------------------------------------------
    # TOOL 3: SEARCH CODE
    # -----------------------------------------------------

    {
        "type": "function",
        "name": "search_code",
        "description": (
            "Search for specific text inside project files. "
            "Use this tool to locate function names, "
            "variables, classes, or code snippets."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Text or keyword to search for."
                    )
                },
                "directory": {
                    "type": "string",
                    "description": (
                        "Relative directory path to search. "
                        "Use '.' to search the project root."
                    )
                }
            },
            "required": ["query", "directory"],
            "additionalProperties": False
        },
        "strict": True
    },


    # -----------------------------------------------------
    # TOOL 4: CREATE A NEW FILE
    # -----------------------------------------------------

    {
        "type": "function",
        "name": "write_file",
        "description": (
            "Propose creation of a new file inside the "
            "sample-project directory. The user must approve "
            "the displayed changes before the file is created. "
            "Existing files cannot be overwritten."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": (
                        "Relative path of the new file."
                    )
                },
                "content": {
                    "type": "string",
                    "description": (
                        "Complete content of the new file."
                    )
                }
            },
            "required": ["path", "content"],
            "additionalProperties": False
        },
        "strict": True
    }

]


# =========================================================
# 2. TOOL EXECUTION REGISTRY
# =========================================================

# Maps the tool names exposed to the OpenAI model
# to their actual Python function implementations.
#
# When OpenAI requests a function call, main_openai.py
# uses this dictionary to locate and execute the function.
#
# Example:
#
# tool_name = "read_file"
# function = TOOL_FUNCTIONS.get(tool_name)
#
# function(path="sample-project/app/auth.py")


TOOL_FUNCTIONS = {

    "list_files": list_files,
    "read_file": read_file,
    "search_code": search_code,
    "write_file": write_file

}
