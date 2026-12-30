import argparse
import os
import plistlib
import subprocess
import sys
from pathlib import Path

project_directory = Path(__file__).resolve().parent

python_path = sys.executable

sync_script = project_directory / "sync.py"

service_name = "com.paperbridge.sync"

service_directory = Path.home() / "Library" / "LaunchAgents"

service_path = service_directory / f"{service_name}.plist"

log_directory = Path.home() / "Library" / "Logs" / "PaperBridge"


def create_service_config():

    service_config = {
        "Label": service_name,
        "ProgramArguments": [python_path, "-u", str(sync_script)],
        "WorkingDirectory": str(project_directory),
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 60,
    }

    return service_config


def install_service():

    if sys.platform != "darwin":
        raise OSError("Background installation currently supports macOS only.")

    if service_path.exists():
        print("PaperBridge service already exists.")
        return

    if not sync_script.is_file():
        raise FileNotFoundError(f"Missing script: {sync_script}")

    service_directory.mkdir(parents=True, exist_ok=True)
    log_directory.mkdir(parents=True, exist_ok=True)

    service_config = create_service_config()

    with service_path.open("xb") as file:
        plistlib.dump(service_config, file)

    print(f"Service installed: {service_path}")


def start_service():
    if is_service_loaded():
        print("PaperBridge is already on.")
        return

    subprocess.run(
        ["launchctl", "bootstrap", f"gui/{os.getuid()}", str(service_path)], check=True
    )

    print("PaperBridge started.")


def stop_service(*, quiet_if_stopped=False):
    if not is_service_loaded():
        if not quiet_if_stopped:
            print("PaperBridge is already off.")
        return

    subprocess.run(
        ["launchctl", "bootout", f"gui/{os.getuid()}/{service_name}"], check=True
    )

    print("PaperBridge stopped.")


def is_service_loaded():

    result = subprocess.run(
        ["launchctl", "print", f"gui/{os.getuid()}/{service_name}"],
        check=False,
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        return True

    if result.returncode == 113:
        return False

    raise RuntimeError(result.stderr.strip())


def service_status():

    if service_path.is_file():
        print("Installation: Installed")
    else:
        print("Installation: Not installed")

    if is_service_loaded():
        print("Service: Loaded")
    else:
        print("Service: Not loaded")


def uninstall_service():

    stop_service(quiet_if_stopped=True)

    if service_path.is_file():
        service_path.unlink()
        print("PaperBridge service uninstalled.")
    else:
        print("PaperBridge service is not installed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Manage the PaperBridge background service."
    )

    parser.add_argument(
        "command", choices=["install", "start", "stop", "uninstall", "status"]
    )

    args = parser.parse_args()

    if args.command == "install":
        install_service()

    elif args.command == "start":
        start_service()

    elif args.command == "stop":
        stop_service()

    elif args.command == "uninstall":
        uninstall_service()

    elif args.command == "status":
        service_status()
