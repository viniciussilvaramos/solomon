import subprocess
import os
from pathlib import Path
from typing import Annotated
from agent_framework import tool


class SystemTools:
    def __init__(self, source_dir: str):
        self.source_dir = Path(source_dir).absolute()

    def run_bash(
            self,
            command: Annotated[str, "The shell command to execute"]
    ) -> str:
        """Execute a shell command locally and return stdout, stderr, and exit code."""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.source_dir,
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

    def read_file(
            self,
            path: Annotated[str, "The path to the file relative to the project root"]
    ) -> str:
        """Read the content of a file at the given path."""
        try:
            full_path = self.source_dir / path if not Path(path).is_absolute() else Path(path)
            return full_path.read_text()
        except Exception as e:
            return f"Error reading file: {e}"

    def write_file(
            self,
            path: Annotated[str, "The path to the file relative to the project root"],
            content: Annotated[str, "The content to write to the file"]
    ) -> str:
        """Write the given content to a file at the specified path."""
        try:
            full_path = self.source_dir / path if not Path(path).is_absolute() else Path(path)
            full_path.write_text(content)
            return f"Successfully wrote to {full_path}"
        except Exception as e:
            return f"Error writing file: {e}"

    def list_files(
            self,
            path: Annotated[str, "The path to list files in, relative to the project root"] = "."
    ) -> str:
        """List files and directories in the given path."""
        try:
            full_path = self.source_dir / path if not Path(path).is_absolute() else Path(path)
            items = os.listdir(full_path)
            return "\n".join(items)
        except Exception as e:
            return f"Error listing files: {e}"


def get_coding_tools(sys_tools: SystemTools):
    return [
        tool()(sys_tools.run_bash),
        tool()(sys_tools.read_file),
        tool()(sys_tools.write_file),
        tool()(sys_tools.list_files),
    ]