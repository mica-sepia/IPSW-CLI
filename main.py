import sys
import os
import json
import time
import hashlib
import ssl
import platform
import subprocess
import urllib.request
import urllib.error
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import (
    Progress,
    TextColumn,
    BarColumn,
    DownloadColumn,
    TransferSpeedColumn,
    TimeRemainingColumn,
    TaskProgressColumn
)

console = Console(force_terminal=True)

class IPSWApi:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        self.ssl_context = ssl._create_unverified_context()

    def fetch_data(self, url):
        req = urllib.request.Request(url, headers=self.headers)
        with urllib.request.urlopen(req, context=self.ssl_context, timeout=15) as response:
            text = response.read().decode("utf-8")
            return json.loads(text)

    def get_devices(self):
        return self.fetch_data("https://api.ipsw.me/v4/devices")

    def get_device_info(self, model, fw_type="ipsw"):
        return self.fetch_data(f"https://api.ipsw.me/v4/device/{model}?type={fw_type}")


class IPSWDownloader:
    def __init__(self, headers=None):
        self.headers = headers or {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        self.ssl_context = ssl._create_unverified_context()

    def send_notification(self, title, message):
        system_os = platform.system()
        if system_os == "Darwin":
            cmd = f'display notification "{message}" with title "{title}"'
            subprocess.run(["osascript", "-e", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif system_os == "Windows":
            ps_script = f'[reflection.assembly]::loadwithpartialname("System.Windows.Forms"); [System.Windows.Forms.MessageBox]::Show("{message}", "{title}")'
            subprocess.run(["powershell", "-Command", ps_script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def log_history(self, device_name, firmware_info, output_path, total_size, build_type="IPSW"):
        history_file = "history.json"
        history = []
        if os.path.exists(history_file):
            try:
                with open(history_file, "r") as f:
                    history = json.load(f)
            except Exception:
                history = []

        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "device": device_name,
            "type": build_type,
            "os_version": firmware_info.get("version"),
            "buildid": firmware_info.get("buildid"),
            "file_path": os.path.abspath(output_path),
            "size_gb": round(total_size / (1024**3), 2)
        }

        history.append(entry)
        with open(history_file, "w") as f:
            json.dump(history, f, indent=4)

    def download_file(self, url, output_path, expected_sha1=None, device_name="Device", firmware_info=None, build_type="IPSW"):
        file_mode = "ab" if os.path.exists(output_path) else "wb"
        downloaded_bytes = os.path.getsize(output_path) if os.path.exists(output_path) else 0

        req = urllib.request.Request(url, headers=self.headers)
        if downloaded_bytes > 0:
            req.add_header("Range", f"bytes={downloaded_bytes}-")

        try:
            response = urllib.request.urlopen(req, context=self.ssl_context, timeout=15)
        except urllib.error.HTTPError as e:
            if e.code == 416:
                downloaded_bytes = 0
                file_mode = "wb"
                req = urllib.request.Request(url, headers=self.headers)
                response = urllib.request.urlopen(req, context=self.ssl_context, timeout=15)
            else:
                raise e

        content_length = response.info().get("Content-Length")
        total_size = int(content_length) + downloaded_bytes if content_length else 0

        if downloaded_bytes > 0 and downloaded_bytes < total_size:
            console.print(f"[bold yellow]Resuming download from {round(downloaded_bytes / (1024**3), 2)} GB...[/bold yellow]")

        sha1_hash = hashlib.sha1()
        if downloaded_bytes > 0 and expected_sha1:
            with console.status("[bold blue]Hashing existing local file data..."):
                with open(output_path, "rb") as f:
                    while chunk := f.read(1024 * 1024):
                        sha1_hash.update(chunk)

        progress = Progress(
            TextColumn("[bold cyan]{task.description}"),
            BarColumn(bar_width=40),
            TaskProgressColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=console
        )

        with progress:
            task_id = progress.add_task("Downloading", total=total_size, completed=downloaded_bytes)

            with open(output_path, file_mode) as f:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    if expected_sha1:
                        sha1_hash.update(chunk)

                    progress.update(task_id, advance=len(chunk), refresh=True)

        console.print("[bold green]Download complete![/bold green]")
        self.send_notification("IPSW Downloader", f"Finished downloading {os.path.basename(output_path)}")

        if firmware_info:
            self.log_history(device_name, firmware_info, output_path, total_size, build_type)

        if expected_sha1:
            with console.status("[bold blue]Verifying SHA-1 checksum..."):
                calculated_hash = sha1_hash.hexdigest()

            if calculated_hash.lower() == expected_sha1.lower():
                console.print("[bold green]✔ SHA-1 Checksum Verified Successfully![/bold green]")
            else:
                console.print("[bold red]✘ WARNING: SHA-1 Checksum Mismatch! File may be corrupted.[/bold red]")


class IPSWApp:
    def __init__(self):
        self.api = IPSWApi()
        self.downloader = IPSWDownloader()

    def show_history(self):
        history_file = "history.json"
        if not os.path.exists(history_file):
            console.print("[bold yellow]No download history found.[/bold yellow]")
            return

        try:
            with open(history_file, "r") as f:
                history = json.load(f)
        except Exception:
            console.print("[bold red]Could not read history log.[/bold red]")
            return

        hist_table = Table(title="Download History", header_style="bold green")
        hist_table.add_column("Date", style="cyan")
        hist_table.add_column("Device", style="white")
        hist_table.add_column("Type", style="bold yellow")
        hist_table.add_column("Version", style="magenta")
        hist_table.add_column("Size", style="yellow")
        hist_table.add_column("Path", style="dim white")

        for entry in history:
            hist_table.add_row(
                entry.get("timestamp", "N/A"),
                entry.get("device", "N/A"),
                entry.get("type", "IPSW"),
                f"{entry.get('os_version')} ({entry.get('buildid')})",
                f"{entry.get('size_gb')} GB",
                entry.get("file_path", "N/A")
            )

        console.print(hist_table)

    def run(self):
        console.print(Panel.fit("[bold magenta]IPSW Downloader CLI[/bold magenta]", border_style="cyan"))

        if os.path.exists("history.json"):
            if Confirm.ask("View download history before proceeding?", default=False):
                self.show_history()

        with console.status("[bold green]Fetching device list..."):
            try:
                devices = self.api.get_devices()
            except Exception as e:
                console.print(f"[bold red]Error: Could not retrieve device list -> {e}[/bold red]")
                return

        categories = {
            "1": ("iPhone", ["iPhone"]),
            "2": ("iPad", ["iPad"]),
            "3": ("iPod", ["iPod"]),
            "4": ("Apple Watch", ["Watch"]),
            "5": ("Apple TV", ["AppleTV"]),
            "6": ("Mac", ["Mac", "MacBook"]),
            "7": ("Audio / HomePods", ["AudioAccessory", "HomePod"]),
            "8": ("All Devices", [])
        }

        table = Table(title="Device Categories", header_style="bold magenta")
        table.add_column("Option", style="cyan", justify="center")
        table.add_column("Category Name", style="bold white")

        for key, (label, _) in categories.items():
            table.add_row(key, label)

        console.print(table)

        cat_choice = Prompt.ask("Select Category", choices=list(categories.keys()), default="1")
        cat_label, prefixes = categories[cat_choice]

        if cat_label == "All Devices":
            filtered_devices = devices
        else:
            filtered_devices = [
                d for d in devices
                if any(d["identifier"].startswith(prefix) for prefix in prefixes)
            ]

        search_query = Prompt.ask("\nSearch filter (press enter to skip)", default="").strip().lower()
        if search_query:
            filtered_devices = [
                d for d in filtered_devices
                if search_query in d["name"].lower() or search_query in d["identifier"].lower()
            ]

        if not filtered_devices:
            console.print("[bold red]No matching devices found.[/bold red]")
            return

        dev_table = Table(title=f"{cat_label} Models", header_style="bold green")
        dev_table.add_column("#", style="cyan", justify="right")
        dev_table.add_column("Device Name", style="bold white")
        dev_table.add_column("Identifier", style="yellow")

        for idx, dev in enumerate(filtered_devices, start=1):
            dev_table.add_row(str(idx), dev['name'], dev['identifier'])

        console.print(dev_table)

        try:
            dev_idx = int(Prompt.ask(f"Select device (1-{len(filtered_devices)})")) - 1
            if not (0 <= dev_idx < len(filtered_devices)):
                console.print("[bold red]Selection out of range.[/bold red]")
                return
        except ValueError:
            console.print("[bold red]Invalid number entered.[/bold red]")
            return

        selected_device = filtered_devices[dev_idx]
        model = selected_device["identifier"]

        download_type = "ota" if Confirm.ask("Download OTA Update package instead of full IPSW?", default=False) else "ipsw"

        with console.status(f"[bold green]Fetching firmwares for {selected_device['name']}..."):
            try:
                info = self.api.get_device_info(model, fw_type=download_type)
                firmwares = info.get("firmwares", [])
            except Exception as e:
                console.print(f"[bold red]Failed to fetch firmware list -> {e}[/bold red]")
                return

        only_signed = Confirm.ask("Show only signed firmwares?", default=False)
        if only_signed:
            firmwares = [fw for fw in firmwares if fw.get("signed")]

        include_betas = Confirm.ask("Include Beta/Developer builds if available?", default=True)
        if not include_betas:
            firmwares = [
                fw for fw in firmwares
                if "beta" not in str(fw.get("version", "")).lower() and "beta" not in str(fw.get("buildid", "")).lower()
            ]

        if not firmwares:
            console.print("[bold red]No firmwares available matching criteria.[/bold red]")
            return

        firmwares.reverse()
        os_label = "macOS" if "Mac" in info.get("name", "") else "iOS"

        fw_table = Table(title=f"Available {download_type.upper()} Files for {info.get('name', model)}", header_style="bold blue")
        fw_table.add_column("#", style="cyan", justify="right")
        fw_table.add_column("Version", style="bold white")
        fw_table.add_column("Build ID", style="magenta")
        fw_table.add_column("Status", justify="center")

        for idx, fw in enumerate(firmwares, start=1):
            status_str = "[bold green]signed[/bold green]" if fw.get('signed') else "[bold red]unsigned[/bold red]"
            fw_table.add_row(str(idx), f"{os_label} {fw.get('version')}", fw.get('buildid'), status_str)

        console.print(fw_table)

        try:
            fw_idx = int(Prompt.ask(f"Select firmware (1-{len(firmwares)})")) - 1
            if not (0 <= fw_idx < len(firmwares)):
                console.print("[bold red]Selection out of range.[/bold red]")
                return
        except ValueError:
            console.print("[bold red]Invalid number entered.[/bold red]")
            return

        chosen_fw = firmwares[fw_idx]

        if not chosen_fw.get('signed'):
            console.print("\n[bold red][!] WARNING: This firmware is unsigned![/bold red]")
            if not Confirm.ask("Continue anyway?", default=False):
                console.print("[bold yellow]Download canceled.[/bold yellow]")
                return

        default_dir = os.getcwd()
        custom_dir = Prompt.ask(f"\nSave directory", default=default_dir).strip()
        save_dir = custom_dir if custom_dir and os.path.exists(custom_dir) else default_dir

        filename = chosen_fw['url'].split('/')[-1]
        output_path = os.path.join(save_dir, filename)
        sha1_hash = chosen_fw.get("sha1sum")

        console.print(f"\n[bold green]Target File:[/bold green] {output_path}")
        self.downloader.download_file(
            chosen_fw['url'],
            output_path,
            sha1_hash,
            device_name=selected_device['name'],
            firmware_info=chosen_fw,
            build_type=download_type.upper()
        )


if __name__ == "__main__":
    app = IPSWApp()
    app.run()