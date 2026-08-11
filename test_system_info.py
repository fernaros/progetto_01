from system_info import normalize_cores, normalize_drive_name


def test_normalize_cores_from_system_profiler():
    assert normalize_cores("proc 10:4:6:0") == 10


def test_normalize_drive_name():
    drive = {
        "device_name": "APPLE SSD AP1024Z",
        "is_internal_disk": "yes",
        "smart_status": "Verified",
    }
    assert normalize_drive_name(drive) == "APPLE SSD AP1024Z"
