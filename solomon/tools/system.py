import subprocess
import os
from pathlib import Path
from agent_framework import tool

@tool
def run_bash(command: str) -> str:
    """Execute a shell command locally and return stdout, stderr, and exit code."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        parts = []
        if result.stdout:
            parts.append(result.stdout)
        if result.stderr:
            parts.append(f"stderr: {result.stderr}")
        parts.append(f"exit_code: {result.returncode}")
        return "\n".join(parts)
    except subprocess.TimeoutExpired:
        return "Command timed out after 30 seconds"
    except Exception as e:
        return f"Error executing command: {e}"

@tool
def read_file(path: str) -> str:
    """Read the content of a file at the given path."""
    try:
        return Path(path).read_text()
    except Exception as e:
        return f"Error reading file: {e}"

@tool
def write_file(path: str, content: str) -> str:
    """Write the given content to a file at the specified path."""
    try:
        Path(path).write_text(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {e}"

@tool
def list_files(path: str = ".") -> str:
    """List files and directories in the given path."""
    try:
        items = os.listdir(path)
        return "\n".join(items)
    except Exception as e:
        return f"Error listing files: {e}"

def get_coding_tools():
    return [run_bash, read_file, write_file, list_files]

def get_analyst_tools():
    """Tools for the Analyst agent: strictly no bash execution."""
    return [read_file, write_file, list_files]