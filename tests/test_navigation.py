import json
import os
import pytest
from tools.navigation import go_to_definition, find_references, get_symbol_info

# Setup paths to the dummy project
PROJECT_ROOT = "/home/one/projetos/solomon"
MODULE_A = os.path.join(PROJECT_ROOT, "tests/dummy_project/module_a.py")
MODULE_B = os.path.join(PROJECT_ROOT, "tests/dummy_project/module_b.py")

def test_go_to_definition():
    # Test going from module_b (usage) to module_a (definition)
    # In module_b.py, Alpha is used on line 4
    result_str = go_to_definition("Alpha", MODULE_B, line=4)
    result = json.loads(result_str)
    
    assert result["symbol"] == "Alpha"
    assert "module_a.py" in result["file"]
    assert result["line"] == 1

def test_find_references():
    # Find references of Alpha defined in module_a
    # It should be referenced in module_b
    result_str = find_references("Alpha", MODULE_A, line=1)
    results = json.loads(result_str)
    
    # Check if at least one reference is in module_b
    found = any("module_b.py" in ref["file"] for ref in results)
    assert found, "Should have found reference to Alpha in module_b.py"

def test_get_symbol_info():
    # Get info for Alpha in module_a
    result_str = get_symbol_info("Alpha", MODULE_A, line=1)
    result = json.loads(result_str)
    
    assert result["name"] == "Alpha"
    assert "This is the Alpha class" in result["docstring"]
    assert "class" in result["type"].lower()

def test_invalid_symbol():
    # Test behavior with a symbol that doesn't exist
    result = go_to_definition("NonExistent", MODULE_A, line=1)
    assert "Could not find definition" in result