import json
import platform
import re
import subprocess
import sys
from typing import Any, Dict, List

from flask import Flask, render_template_string


def run_command(command: List[str]) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return ""


def bytes_to_gb(size_bytes: int) -> float:
    return round(size_bytes / (1024 ** 3), 1)


def normalize_cores(raw_value: Any) -> int:
    if raw_value is None:
        return 0
    if isinstance(raw_value, int):
        return raw_value
    text = str(raw_value).strip()
    if not text:
        return 0
    match = re.search(r"(\d+)", text)
    if match:
        return int(match.group(1))
    return 0


def normalize_drive_name(drive: Dict[str, Any]) -> str:
    if not isinstance(drive, dict):
        return "Unknown drive"

    for key in ["device_name", "physical_drive", "name"]:
        value = drive.get(key)
        if isinstance(value, dict):
            nested = normalize_drive_name(value)
            if nested and nested != "Unknown drive":
                return nested
        elif value:
            return str(value)

    for value in drive.values():
        if isinstance(value, dict):
            nested = normalize_drive_name(value)
            if nested and nested != "Unknown drive":
                return nested
    return "Unknown drive"


def get_macos_data() -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "platform": platform.system(),
        "hostname": platform.node(),
        "os": platform.platform(),
        "os_version": "",
        "model": "",
        "chip": "",
        "cpu": "",
        "cores": 0,
        "memory_gb": 0,
        "gpu": "",
        "storage": [],
    }

    system_profiler_output = run_command([
        "system_profiler",
        "-json",
        "SPHardwareDataType",
        "SPSoftwareDataType",
        "SPDisplaysDataType",
        "SPStorageDataType",
    ])

    if system_profiler_output:
        try:
            prof = json.loads(system_profiler_output)
        except json.JSONDecodeError:
            prof = {}

        hardware = (prof.get("SPHardwareDataType") or [{}])[0]
        software = (prof.get("SPSoftwareDataType") or [{}])[0]
        displays = prof.get("SPDisplaysDataType") or []
        storage = prof.get("SPStorageDataType") or []

        data["model"] = (
            hardware.get("machine_name")
            or hardware.get("model_name")
            or hardware.get("model_identifier")
            or platform.machine()
            or "Unknown Mac model"
        )
        data["chip"] = (
            hardware.get("chip")
            or hardware.get("chip_type")
            or hardware.get("processor_name")
            or ""
        )
        data["cpu"] = (
            hardware.get("processor_name")
            or hardware.get("processor_speed")
            or run_command(["sysctl", "-n", "machdep.cpu.brand_string"])
            or platform.processor()
            or "Unknown CPU"
        )

        data["cores"] = normalize_cores(
            hardware.get("total_number_of_cores")
            or hardware.get("number_processors")
            or run_command(["sysctl", "-n", "hw.ncpu"])
            or run_command(["sysctl", "-n", "machdep.cpu.core_count"])
        )

        memory_value = hardware.get("memory")
        if isinstance(memory_value, str):
            numeric = re.sub(r"[^0-9]", "", memory_value)
            if numeric:
                memory_value = int(numeric) / 1024
        if memory_value:
            data["memory_gb"] = round(float(memory_value), 1)
        else:
            mem_bytes = run_command(["sysctl", "-n", "hw.memsize"])
            if mem_bytes:
                try:
                    data["memory_gb"] = bytes_to_gb(int(mem_bytes))
                except ValueError:
                    data["memory_gb"] = 0

        data["os_version"] = software.get("product_version") or platform.mac_ver()[0] or "Unknown"

        gpu_candidates = []
        for item in displays:
            model = item.get("sppci_model") or item.get("model") or item.get("chip")
            if model:
                gpu_candidates.append(str(model))
        if gpu_candidates:
            data["gpu"] = ", ".join(dict.fromkeys(gpu_candidates))

        for drive in storage:
            name = normalize_drive_name(drive)
            size = drive.get("size") or drive.get("total_size") or drive.get("volume_size") or "Unknown"
            if name or size:
                data["storage"].append({
                    "name": name,
                    "size": size,
                })

    if not data["cpu"]:
        data["cpu"] = run_command(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor() or "Unknown CPU"

    if not data["cores"]:
        data["cores"] = normalize_cores(run_command(["sysctl", "-n", "hw.ncpu"])) or 0

    if not data["gpu"]:
        data["gpu"] = run_command(["system_profiler", "SPDisplaysDataType"]) or "Unknown GPU"

    if not data["storage"]:
        data["storage"] = [{"name": "Internal drive", "size": "Unknown"}]

    return data


def main() -> None:
    if platform.system() != "Darwin":
        print(json.dumps({
            "error": "This app is intended for macOS. Detected platform: " + platform.system(),
            "platform": platform.system(),
        }, indent=2))
        sys.exit(1)

    hardware = get_macos_data()
    print(json.dumps(hardware, indent=2, ensure_ascii=False))


app = Flask(__name__)


@app.route("/")
def index():
    hardware = get_macos_data()
    return render_template_string(
        """
        <!doctype html>
        <html lang="it">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Informazioni Mac</title>
            <style>
                body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #111827; color: #f3f4f6; margin: 0; padding: 32px; }
                .container { max-width: 900px; margin: 0 auto; }
                h1 { margin-bottom: 24px; }
                .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
                .card { background: #1f2937; border: 1px solid #374151; border-radius: 12px; padding: 18px; }
                .label { color: #9ca3af; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; }
                .value { margin-top: 8px; font-size: 1.2rem; font-weight: 600; }
                .storage { margin-top: 24px; }
                ul { padding-left: 18px; }
                .export-buttons { margin-top: 32px; display: flex; gap: 16px; }
                .export-btn {
                    background: #3b82f6; color: white; padding: 12px 24px;
                    border: none; border-radius: 8px; cursor: pointer;
                    text-decoration: none; display: inline-block;
                    font-size: 14px; font-weight: 500;
                }
                .export-btn:hover { background: #2563eb; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Informazioni hardware del Mac</h1>
                <div class="grid">
                    <div class="card"><div class="label">Modello</div><div class="value">{{ hardware.model }}</div></div>
                    <div class="card"><div class="label">Chip</div><div class="value">{{ hardware.chip or 'N/D' }}</div></div>
                    <div class="card"><div class="label">CPU</div><div class="value">{{ hardware.cpu }}</div></div>
                    <div class="card"><div class="label">Core</div><div class="value">{{ hardware.cores }}</div></div>
                    <div class="card"><div class="label">Memoria</div><div class="value">{{ hardware.memory_gb }} GB</div></div>
                    <div class="card"><div class="label">GPU</div><div class="value">{{ hardware.gpu or 'N/D' }}</div></div>
                    <div class="card"><div class="label">Sistema</div><div class="value">{{ hardware.os_version }}</div></div>
                    <div class="card"><div class="label">Host</div><div class="value">{{ hardware.hostname }}</div></div>
                </div>

                <div class="storage">
                    <h2>Storage</h2>
                    <ul>
                        {% for drive in hardware.storage %}
                            <li>{{ drive.name }} — {{ drive.size }}</li>
                        {% endfor %}
                    </ul>
                </div>

                <div class="export-buttons">
                    <a href="/export/json" class="export-btn">Esporta JSON</a>
                    <a href="/export/csv" class="export-btn">Esporta CSV</a>
                </div>
            </div>
        </body>
        </html>
        """,
        hardware=hardware,
    )


@app.route("/export/json")
def export_json():
    hardware = get_macos_data()
    return hardware, {
        'Content-Type': 'application/json',
        'Content-Disposition': 'attachment; filename=mac_hardware_report.json'
    }


@app.route("/export/csv")
def export_csv():
    import csv
    from io import StringIO

    hardware = get_macos_data()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow(['Campo', 'Valore'])
    writer.writerow(['Modello', hardware.get('model', '')])
    writer.writerow(['Chip', hardware.get('chip', '')])
    writer.writerow(['CPU', hardware.get('cpu', '')])
    writer.writerow(['Core', hardware.get('cores', '')])
    writer.writerow(['Memoria (GB)', hardware.get('memory_gb', '')])
    writer.writerow(['GPU', hardware.get('gpu', '')])
    writer.writerow(['Sistema', hardware.get('os_version', '')])
    writer.writerow(['Host', hardware.get('hostname', '')])

    writer.writerow([])
    writer.writerow(['Unità di archiviazione', 'Dimensione'])
    for drive in hardware.get('storage', []):
        writer.writerow([drive.get('name', ''), drive.get('size', '')])

    output.seek(0)
    return output.getvalue(), {
        'Content-Type': 'text/csv',
        'Content-Disposition': 'attachment; filename=mac_hardware_report.csv'
    }


if __name__ == "__main__":
    if platform.system() != "Darwin":
        print("Questo programma funziona solo su macOS.")
        sys.exit(1)
    app.run(host="127.0.0.1", port=5000, debug=False)