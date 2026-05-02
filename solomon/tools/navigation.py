import jedi
import os
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from agent_framework import tool

def find_project_root(start_path: str) -> str:
    """Traverses upwards to find the project root based on markers."""
    current_path = Path(start_path).resolve()
    # Markers that define a project root
    markers = {'.git', 'pyproject.toml', 'setup.py', 'requirements.txt'}
    
    for parent in [current_path] + list(current_path.parents):
        if any((parent / marker).exists() for marker in markers):
            return str(parent)
    
    # Fallback to the directory of the file if no marker is found
    return str(current_path.parent)

def _get_column(file_path: str, line: int, symbol_name: str) -> int:
    """Finds the starting column of a symbol on a specific line."""
    try:
        with open(file_path, 'r') as f:
            lines = f.readlines()
            if line <= len(lines):
                content = lines[line-1]
                idx = content.find(symbol_name)
                if idx != -1:
                    return idx + 1
    except Exception:
        pass
    return 1

def _get_script(file_path: str):
    """Helper to create a jedi Script with dynamically discovered project context."""
    project_root = find_project_root(file_path)
    
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    project = jedi.Project(project_root)
    return jedi.Script(path=file_path, project=project)

@tool
def go_to_definition(symbol_name: str, file_path: str, line: int = 1) -> str:
    """
    Finds the definition of a symbol (class, function, variable) at a specific location.
    """
    try:
        col = _get_column(file_path, line, symbol_name)
        script = _get_script(file_path)
        
        # Initial attempt to find the definition
        definitions = script.goto(line=line, column=col)
        
        if not definitions:
            return f"Could not find definition for '{symbol_name}' at {file_path}:{line}"
        
        # If the first result is in the same file, it's likely an import reference.
        # We try to find a result that is in a DIFFERENT file first.
        best_def = definitions[0]
        abs_file_path = os.path.abspath(file_path)
        
        for defn in definitions:
            if os.path.abspath(str(defn.module_path)) != abs_file_path:
                best_def = defn
                break
        
        # If we are still pointing to the same file, let's try to 'goto' again from that point
        # to see if we can resolve the import to the original source.
        if os.path.abspath(str(best_def.module_path)) == abs_file_path:
            # Create a script for the location of the first result and try to jump again
            secondary_script = _get_script(str(best_def.module_path))
            secondary_defs = secondary_script.goto(line=best_def.line, column=best_def.column)
            if secondary_defs:
                best_def = secondary_defs[0]

        result = {
            "symbol": best_def.name,
            "module": best_def.module_name,
            "file": str(best_def.module_path),
            "line": best_def.line,
            "column": best_def.column,
            "type": str(best_def.type)
        }
        return json.dumps(result, indent=2)
    except Exception as e:
        return f"Error navigating to definition: {str(e)}"

@tool
def find_references(symbol_name: str, file_path: str, line: int = 1) -> str:
    """
    Finds all references to a symbol in the project.
    """
    try:
        col = _get_column(file_path, line, symbol_name)
        script = _get_script(file_path)
        references = script.get_references(line=line, column=col)
        
        results = []
        for ref in references:
            results.append({
                "file": str(ref.module_path),
                "line": ref.line,
                "column": ref.column
            })
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Error finding references: {str(e)}"

@tool
def get_symbol_info(symbol_name: str, file_path: str, line: int = 1) -> str:
    """
    Retrieves detailed information about a symbol, including its docstring and type.
    """
    try:
        col = _get_column(file_path, line, symbol_name)
        script = _get_script(file_path)
        inferences = script.infer(line=line, column=col)
        
        if not inferences:
            return f"No symbol found at {file_path}:{line}"
        
        target = next((i for i in inferences if i.name == symbol_name), inferences[0])
        
        result = {
            "name": target.name,
            "full_name": target.full_name,
            "docstring": target.docstring(),
            "type": str(target.type)
        }
        return json.dumps(result, indent=2)
    except Exception as e:
        return f"Error getting symbol info: {str(e)}"

def get_navigation_tools():
    """
    Returns the list of navigation tools for the agent.
    """
    return [
        go_to_definition,
        find_references,
        get_symbol_info
    ]