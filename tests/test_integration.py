import os
import sys
import json
import subprocess
import pytest

def test_pipeline_integration(tmp_path):
    project_root = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    main_py = os.path.join(project_root, "main.py")
    data_dir = os.path.join(project_root, "data")
    output_file = tmp_path / "output_test.json"
    config_file = os.path.join(project_root, "config.json")
    
    cmd = [
        sys.executable,
        main_py,
        "--input", data_dir,
        "--config", config_file,
        "--output", str(output_file)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0, f"Pipeline failed with stderr: {result.stderr}"
    assert output_file.exists()
    
    with open(output_file, "r") as f:
        data = json.load(f)
        
    assert isinstance(data, list)
    assert len(data) >= 1
    
    amit = next((item for item in data if item.get("full_name") == "Amit Sharma"), None)
    assert amit is not None
    assert "amit.sharma@gmail.com" == amit.get("primary_email")
    assert "primary_phone" in amit
    assert "skills" in amit
    
    skills = amit.get("skills")
    assert "Python" in skills
    assert "Golang" in skills
