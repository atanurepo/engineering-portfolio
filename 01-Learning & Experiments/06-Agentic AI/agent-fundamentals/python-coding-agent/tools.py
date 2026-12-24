
from pathlib import Path
import os
import difflib


# ---------------------------------------------------------
# PROJECT CONFIGURATION
# ---------------------------------------------------------

# Determines the root directory of the current project.
# All file operations will be restricted to this directory.
PROJECT_ROOT = Path(__file__).resolve().parent


# Directories that should be excluded during file discovery
# and code searching.
# These directories generally contain dependencies, Git data,
# IDE settings, or temporary/cache files.
IGNORED_DIRS = {
    ".venv",
    ".git",
    "__pycache__",
    "node_modules",
    ".idea",
    ".pytest_cache"
}


# Maximum permitted file size (100 KB).
# This prevents the agent from reading or processing
# excessively large files.
MAX_FILE_SIZE = 100_000


# ---------------------------------------------------------
# 1. SAFE PATH VALIDATION
# ---------------------------------------------------------

def safe_path(path):
    """
    Validate and resolve a user-provided file or directory path.

    Security responsibilities:
    1. Reject absolute paths.
    2. Prevent parent-directory traversal using '..'.
    3. Ensure the resolved path remains inside PROJECT_ROOT.

    This function acts as a security boundary for all
    file-system operations performed by the agent.

    Args:
        path (str): Relative path provided by the user or agent.

    Returns:
        Path: Validated absolute path inside the project directory.

    Raises:
        ValueError: If the requested path violates security rules.
    """

    # Convert the input string into a Path object.
    requested_path = Path(path)

    # Reject absolute paths because the agent must not access
    # arbitrary locations on the local machine.
    if requested_path.is_absolute():
        raise ValueError("Absolute paths are not allowed.")

    # Reject paths containing '..' to prevent directory traversal.
    if ".." in requested_path.parts:
        raise ValueError("Parent directory traversal is not allowed.")

    # Resolve the requested path relative to the project root.
    # resolve() also normalizes path components and symbolic links.
    target = (PROJECT_ROOT / requested_path).resolve()

    # Verify that the resolved path is still inside PROJECT_ROOT.
    # This provides an additional security check against
    # unauthorized access outside the project directory.
    if not target.is_relative_to(PROJECT_ROOT):
        raise ValueError("Path is outside the project directory.")

    return target


# ---------------------------------------------------------
# 2. LIST PROJECT FILES
# ---------------------------------------------------------

def list_files(directory="."):
    """
    Recursively list files inside a specified project directory.

    The function:
    1. Validates the requested directory.
    2. Checks whether the directory exists.
    3. Excludes configured directories such as .venv and .git.
    4. Collects relative paths of discovered files.
    5. Returns a maximum of 500 file paths.

    Args:
        directory (str): Relative directory path to inspect.
                        Defaults to the project root.

    Returns:
        str: Newline-separated list of discovered file paths,
             or an appropriate status message.
    """

    # Validate the requested directory before accessing it.
    target = safe_path(directory)

    # Check whether the requested directory exists.
    if not target.exists():
        return "Directory does not exist."

    # Ensure the requested path represents a directory.
    if not target.is_dir():
        return "Provided path is not a directory."

    files = []

    # Walk through the directory recursively.
    # os.walk() returns the current directory, subdirectories,
    # and filenames for each directory in the hierarchy.
    for current_root, dirs, filenames in os.walk(target):

        # Remove ignored directories from the traversal list.
        # Modifying dirs in place prevents os.walk() from
        # entering these directories.
        dirs[:] = [
            directory
            for directory in dirs
            if directory not in IGNORED_DIRS
        ]

        # Process all files found in the current directory.
        for filename in filenames:

            # Construct the complete path of the discovered file.
            file_path = Path(current_root) / filename

            # Convert the absolute path into a project-relative path.
            relative_path = file_path.relative_to(PROJECT_ROOT)

            # Store the relative path as a string.
            files.append(str(relative_path))

    # Return a message if no files were discovered.
    if not files:
        return "No files found."

    # Limit the response to 500 files to avoid generating
    # excessively large tool responses for the LLM.
    return "\n".join(files[:500])


# ---------------------------------------------------------
# 3. READ FILE CONTENT
# ---------------------------------------------------------

def read_file(path):
    """
    Read and return the text content of a specified project file.

    The function validates the file path, checks whether the
    file exists, verifies its size, and reads its content
    using UTF-8 encoding.

    Args:
        path (str): Relative path of the file to read.

    Returns:
        str: File content or an appropriate error message.
    """

    # Validate the requested file path.
    target = safe_path(path)

    # Verify that the requested file exists.
    if not target.exists():
        return "File does not exist."

    # Ensure the requested path points to a file, not a directory.
    if not target.is_file():
        return "Provided path is not a file."

    # Reject files exceeding the configured size limit.
    if target.stat().st_size > MAX_FILE_SIZE:
        return "File is too large to read."

    try:
        # Read the file using UTF-8 encoding.
        # errors="replace" replaces invalid characters instead
        # of raising a Unicode decoding exception.
        return target.read_text(
            encoding="utf-8",
            errors="replace"
        )

    except Exception as error:

        # Return a meaningful error message if reading fails.
        return "Unable to read file: " + str(error)


# ---------------------------------------------------------
# 4. SEARCH TEXT INSIDE PROJECT FILES
# ---------------------------------------------------------

def search_code(query, directory="."):
    """
    Search for a specific text string across project files.

    The search is recursive and case-insensitive.
    It skips ignored directories and files exceeding the
    configured maximum file size.

    Each matching result includes:
        - Relative file path
        - Matching line number
        - Matching line content

    Args:
        query (str): Text to search for.
        directory (str): Directory in which to perform the search.
                         Defaults to the project root.

    Returns:
        str: Newline-separated matching results,
             or an appropriate status message.
    """

    # Validate the directory before starting the search.
    target = safe_path(directory)

    # Ensure the requested directory exists and is valid.
    if not target.exists() or not target.is_dir():
        return "Invalid directory."

    matches = []

    # Recursively traverse the requested directory.
    for current_root, dirs, filenames in os.walk(target):

        # Exclude ignored directories from further traversal.
        dirs[:] = [
            directory
            for directory in dirs
            if directory not in IGNORED_DIRS
        ]

        # Examine each file in the current directory.
        for filename in filenames:

            file_path = Path(current_root) / filename

            # Skip files that exceed the maximum allowed size.
            if file_path.stat().st_size > MAX_FILE_SIZE:
                continue

            try:
                # Read the file content using UTF-8 encoding.
                content = file_path.read_text(
                    encoding="utf-8",
                    errors="replace"
                )

                # Split the file into individual lines and
                # enumerate them starting from line number 1.
                for line_number, line in enumerate(
                    content.splitlines(),
                    start=1
                ):

                    # Perform a case-insensitive text comparison.
                    if query.lower() in line.lower():

                        # Get the project-relative file path.
                        relative_path = file_path.relative_to(
                            PROJECT_ROOT
                        )

                        # Store the file path, line number,
                        # and matching line content.
                        matches.append(
                            "{}:{}: {}".format(
                                relative_path,
                                line_number,
                                line.strip()
                            )
                        )

            except Exception:
                # Skip files that cannot be accessed or decoded.
                # Continue searching the remaining project files.
                continue

    # Return a message when no matching content is found.
    if not matches:
        return "No matches found."

    # Limit the response to 100 matching lines to control
    # the amount of information returned to the LLM.
    return "\n".join(matches[:100])


# ---------------------------------------------------------
# 5. CREATE A NEW FILE WITH USER APPROVAL
# ---------------------------------------------------------

def write_file(path, content):
    """
    Propose and create a new file inside the sample-project
    directory after explicit user approval.

    Security and control measures:
    1. Validate the requested path.
    2. Restrict modifications to sample-project.
    3. Prevent overwriting existing files.
    4. Require the parent directory to exist.
    5. Enforce the maximum content size.
    6. Display a unified diff before making changes.
    7. Require the user to type YES before file creation.

    Args:
        path (str): Relative path of the new file.
        content (str): Complete content to be written.

    Returns:
        str: Success or failure message.
    """

    try:
        # Validate the requested destination path.
        target = safe_path(path)

        # Resolve the permitted write location.
        allowed_root = safe_path("sample-project")

        # Ensure that the requested file is located inside
        # the designated sample-project directory.
        if not target.is_relative_to(allowed_root):
            return (
                "Write rejected: only sample-project "
                "files can be modified."
            )

        # This exercise only supports creating new files.
        # Existing files cannot be overwritten or modified.
        if target.exists():
            return (
                "Write rejected: this exercise only allows "
                "creating new files."
            )

        # Ensure the parent directory already exists.
        # The function does not automatically create directories.
        if not target.parent.is_dir():
            return "Write rejected: parent directory does not exist."

        # Check the size of the proposed content in bytes.
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:
            return "Write rejected: content is too large."

        # Generate a unified diff to show the proposed changes.
        # An empty list represents a new file with no existing content.
        diff = difflib.unified_diff(
            [],
            content.splitlines(keepends=True),
            fromfile="/dev/null",
            tofile=str(path),
        )

        # Convert the diff generator into a single string.
        proposed_diff = "".join(diff)

        # Display the proposed file content and changes.
        print("\nProposed changes:\n")
        print(proposed_diff)

        # Request explicit user approval before creating the file.
        approval = input(
            "\nApprove this change? Type YES to continue: "
        )

        # Reject the operation unless the user enters exactly YES.
        if approval != "YES":
            return "Write rejected by user."

        # Open the file using exclusive creation mode ("x").
        # This prevents accidentally overwriting a file if it
        # already exists at the time of creation.
        with target.open("x", encoding="utf-8") as file:
            file.write(content)

        return "File created successfully: " + str(path)

    except Exception as error:

        # Handle unexpected errors during validation or creation.
        return "Unable to create file: " + str(error)


# ---------------------------------------------------------
# 6. LLM TOOL DEFINITIONS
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
