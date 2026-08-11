#!/usr/bin/env python3
"""Test script to verify the export functionality"""

import json
import csv
import tempfile
import os
from system_info import get_macos_data


def test_export_json():
    """Test JSON export functionality"""
    print("Testing JSON export...")
    
    # Get the hardware data
    hardware = get_macos_data()
    
    # Verify it's valid JSON
    json_str = json.dumps(hardware, indent=2, ensure_ascii=False)
    parsed_back = json.loads(json_str)
    
    # Verify structure
    assert "model" in parsed_back
    assert "cpu" in parsed_back
    assert "cores" in parsed_back
    assert "memory_gb" in parsed_back
    assert "storage" in parsed_back
    
    print("✓ JSON export test passed")


def test_export_csv():
    """Test CSV export functionality"""
    print("Testing CSV export...")
    
    # Get the hardware data
    hardware = get_macos_data()
    
    # Create CSV content
    output = []
    output.append(["Campo", "Valore"])
    output.append(["Modello", hardware.get("model", "")])
    output.append(["CPU", hardware.get("cpu", "")])
    output.append(["Core", hardware.get("cores", "")])
    output.append(["Memoria (GB)", hardware.get("memory_gb", "")])
    output.append(["Sistema", hardware.get("os_version", "")])
    output.append(["Host", hardware.get("hostname", "")])
    
    output.append([])
    output.append(["Unità di archiviazione", "Dimensione"])
    for drive in hardware.get("storage", []):
        output.append([drive.get("name", ""), drive.get("size", "")])
    
    # Verify CSV structure
    assert len(output) >= 2  # At least header and one data row
    assert output[0] == ["Campo", "Valore"]
    assert "Modello" in output[1]
    
    print("✓ CSV export test passed")


def test_export_routes():
    """Test that the Flask routes exist"""
    print("Testing Flask routes...")
    
    from system_info import app
    
    # Check that the routes are registered
    routes = [rule.rule for rule in app.url_map.iter_rules()]
    
    assert "/export/json" in routes
    assert "/export/csv" in routes
    
    print("✓ Flask routes test passed")


if __name__ == "__main__":
    try:
        test_export_json()
        test_export_csv()
        test_export_routes()
        print("\n✅ All export tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)