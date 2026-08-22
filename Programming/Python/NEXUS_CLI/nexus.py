#!/usr/bin/env python3

import asyncio
import platform
import socket
import sys
import time
from datetime import datetime
from typing import Optional

import psutil

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import (
    Header,
    Footer,
    Static,
    Label,
    Button,
    DataTable,
    Input,
    Log,
)


APP_NAME = "NEXUS"
VERSION = "0.2.0"


# ============================================================
# UTILITIES
# ============================================================

def format_bytes(value: float) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]

    for unit in units:
        if value < 1024:
            return f"{value:.1f} {unit}"

        value /= 1024

    return f"{value:.1f} PB"


def format_uptime(seconds: float) -> str:
    seconds = int(seconds)

    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    if days:
        return f"{days}d {hours}h {minutes}m"

    if hours:
        return f"{hours}h {minutes}m"

    if minutes:
        return f"{minutes}m {seconds}s"

    return f"{seconds}s"


def get_local_ip() -> str:
    """
    Get the primary local IPv4 address.
    """

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]

    except Exception:
        return "127.0.0.1"

    finally:
        sock.close()


def get_hostname() -> str:
    return socket.gethostname()


def get_network_prefix() -> str:
    """
    Convert 192.168.1.123 into 192.168.1
    """

    ip = get_local_ip()

    parts = ip.split(".")

    if len(parts) != 4:
        return "192.168.1"

    return ".".join(parts[:3])


# ============================================================
# HEADER
# ============================================================

class NexusHeader(Static):

    def on_mount(self):
        self.update(
            f"""
[bold cyan]███ NEXUS[/bold cyan] [dim]v{VERSION}[/dim]

[bold white]PERSONAL COMMAND CENTER[/bold white]
[dim]System intelligence / development / network[/dim]
"""
        )


# ============================================================
# SYSTEM STATUS
# ============================================================

class SystemStatus(Static):

    def on_mount(self):
        self.update_system()

    def update_system(self):

        cpu = psutil.cpu_percent(interval=None)

        ram = psutil.virtual_memory()

        try:
            disk = psutil.disk_usage("/")
        except Exception:
            disk = None

        net = psutil.net_io_counters()

        uptime = time.time() - psutil.boot_time()

        disk_text = "N/A"

        if disk:
            disk_text = (
                f"{disk.percent:5.1f}%\n"
                f"{format_bytes(disk.used)} / "
                f"{format_bytes(disk.total)}"
            )

        self.update(
            f"""
[bold cyan]SYSTEM STATUS[/bold cyan]
────────────────────────────────────

[bold]HOST[/bold]
{get_hostname()}

[bold]OS[/bold]
{platform.system()} {platform.release()}

[bold]KERNEL[/bold]
{platform.machine()}

[bold]IP[/bold]
{get_local_ip()}

[bold]CPU[/bold]
{cpu:5.1f}%

[bold]MEMORY[/bold]
{ram.percent:5.1f}%
{format_bytes(ram.used)} / {format_bytes(ram.total)}

[bold]DISK[/bold]
{disk_text}

[bold]NETWORK[/bold]
↓ {format_bytes(net.bytes_recv)}
↑ {format_bytes(net.bytes_sent)}

[bold]UPTIME[/bold]
{format_uptime(uptime)}
"""
        )


# ============================================================
# CPU GRAPH
# ============================================================

class CPUGraph(Static):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.history = [0] * 40

    def on_mount(self):

        self.update_graph()

    def update_graph(self):

        cpu = psutil.cpu_percent(interval=None)

        self.history.append(cpu)

        if len(self.history) > 40:
            self.history.pop(0)

        blocks = "▁▂▃▄▅▆▇█"

        graph = ""

        for value in self.history:

            index = min(
                int(value / 100 * len(blocks)),
                len(blocks) - 1
            )

            graph += blocks[index]

        self.update(
            f"""
[bold cyan]CPU ACTIVITY[/bold cyan]
────────────────────────────────────────

{graph}

Current: [bold]{cpu:.1f}%[/bold]
"""
        )


# ============================================================
# NETWORK INTERFACES
# ============================================================

class NetworkPanel(Static):

    def on_mount(self):

        self.update_network()

    def update_network(self):

        interfaces = psutil.net_if_addrs()

        lines = [
            "[bold cyan]NETWORK INTERFACES[/bold cyan]",
            "────────────────────────────────────",
        ]

        for interface, addresses in interfaces.items():

            ipv4_addresses = []

            for address in addresses:

                if address.family == socket.AF_INET:

                    ipv4_addresses.append(
                        address.address
                    )

            if ipv4_addresses:

                lines.append(
                    f"[bold]{interface}[/bold]"
                )

                for ip in ipv4_addresses:

                    lines.append(
                        f"  {ip}"
                    )

        self.update(
            "\n".join(lines)
        )


# ============================================================
# DASHBOARD
# ============================================================

class Dashboard(Vertical):

    def compose(self) -> ComposeResult:

        yield Horizontal(

            Vertical(

                SystemStatus(
                    id="system-status"
                ),

                NetworkPanel(
                    id="network-panel"
                ),

                classes="left-column"
            ),

            Vertical(

                CPUGraph(
                    id="cpu-graph"
                ),

                Static(
                    """
[bold cyan]NEXUS CORE[/bold cyan]
────────────────────────────────────

[green]● SYSTEM ONLINE[/green]

Real-time system monitoring active.

Use the navigation panel or keyboard
shortcuts to access NEXUS modules.

[bold]Keyboard[/bold]

D  Dashboard
N  Network
P  Processes
T  Terminal
Q  Quit
""",
                    id="core-status"
                ),

                classes="main-column"
            )
        )


# ============================================================
# NETWORK SCANNER
# ============================================================

class NetworkScanner:

    COMMON_PORTS = [
        21,
        22,
        23,
        25,
        53,
        80,
        110,
        135,
        139,
        143,
        443,
        445,
        3306,
        3389,
        5000,
        5001,
        8000,
        8080,
        8443,
    ]

    @staticmethod
    async def check_host(
        host: str,
        timeout: float = 0.35
    ) -> bool:

        ports = [
            80,
            443,
            22,
            445,
            139,
            3389,
        ]

        for port in ports:

            try:

                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(
                        host,
                        port
                    ),
                    timeout=timeout
                )

                writer.close()

                try:
                    await writer.wait_closed()
                except Exception:
                    pass

                return True

            except Exception:
                continue

        return False

    @staticmethod
    async def scan_network(
        prefix: str
    ):

        hosts = [
            f"{prefix}.{i}"
            for i in range(1, 255)
        ]

        semaphore = asyncio.Semaphore(50)

        async def worker(host):

            async with semaphore:

                online = await NetworkScanner.check_host(
                    host
                )

                if online:

                    return host

                return None

        results = await asyncio.gather(
            *[
                worker(host)
                for host in hosts
            ]
        )

        return [
            host
            for host in results
            if host
        ]


# ============================================================
# NETWORK VIEW
# ============================================================

class ScannerView(Vertical):

    def compose(self) -> ComposeResult:

        yield Label(
            "[bold cyan]NETWORK SCANNER[/bold cyan]\n"
            "[dim]Use only on networks you own or are authorized "
            "to test.[/dim]"
        )

        yield Input(
            value=get_network_prefix(),
            placeholder="192.168.1",
            id="scan-input"
        )

        yield Button(
            "START SCAN",
            id="start-scan",
            variant="primary"
        )

        yield Log(
            id="scan-log"
        )

    async def on_button_pressed(
        self,
        event: Button.Pressed
    ):

        if event.button.id != "start-scan":
            return

        input_box = self.query_one(
            "#scan-input",
            Input
        )

        log = self.query_one(
            "#scan-log",
            Log
        )

        prefix = input_box.value.strip()

        parts = prefix.split(".")

        if len(parts) != 3:

            log.write(
                "[red]Invalid network prefix.[/red]"
            )

            log.write(
                "Example: 192.168.1"
            )

            return

        try:

            if not all(
                0 <= int(part) <= 255
                for part in parts
            ):
                raise ValueError

        except ValueError:

            log.write(
                "[red]Invalid IPv4 network.[/red]"
            )

            return

        button = self.query_one(
            "#start-scan",
            Button
        )

        button.disabled = True

        log.clear()

        log.write(
            f"[cyan]NEXUS NETWORK SCANNER[/cyan]"
        )

        log.write(
            f"Target: {prefix}.0/24"
        )

        log.write(
            "[dim]Scanning authorized local network...[/dim]"
        )

        start = time.perf_counter()

        try:

            results = await NetworkScanner.scan_network(
                prefix
            )

            elapsed = time.perf_counter() - start

            log.write("")

            if results:

                for host in sorted(
                    results,
                    key=lambda value: tuple(
                        int(x)
                        for x in value.split(".")
                    )
                ):

                    try:
                        hostname = socket.gethostbyaddr(
                            host
                        )[0]

                    except Exception:
                        hostname = "unknown"

                    log.write(
                        f"[green]● ONLINE[/green] "
                        f"{host:<16} "
                        f"{hostname}"
                    )

            else:

                log.write(
                    "[yellow]No responsive hosts found.[/yellow]"
                )

            log.write("")

            log.write(
                f"[bold]Scan complete.[/bold] "
                f"{len(results)} host(s) "
                f"in {elapsed:.2f}s"
            )

        except Exception as error:

            log.write(
                f"[red]Scanner error: {error}[/red]"
            )

        finally:

            button.disabled = False


# ============================================================
# PROCESS VIEW
# ============================================================

class ProcessView(Vertical):

    def compose(self) -> ComposeResult:

        yield Label(
            "[bold cyan]PROCESS MONITOR[/bold cyan]"
        )

        yield DataTable(
            id="process-table"
        )

    def on_mount(self):

        table = self.query_one(
            "#process-table",
            DataTable
        )

        table.add_columns(
            "PID",
            "NAME",
            "CPU %",
            "MEM %",
        )

        self.update_processes()

    def update_processes(self):

        table = self.query_one(
            "#process-table",
            DataTable
        )

        table.clear()

        processes = []

        for process in psutil.process_iter(
            [
                "pid",
                "name",
                "cpu_percent",
                "memory_percent",
            ]
        ):

            try:

                info = process.info

                processes.append(
                    (
                        info["pid"],
                        info["name"] or "unknown",
                        info["cpu_percent"] or 0,
                        info["memory_percent"] or 0,
                    )
                )

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
            ):
                continue

        processes.sort(
            key=lambda value: value[2],
            reverse=True
        )

        for pid, name, cpu, memory in processes[:50]:

            table.add_row(
                str(pid),
                str(name)[:40],
                f"{cpu:.1f}",
                f"{memory:.1f}",
            )


# ============================================================
# TERMINAL
# ============================================================

class TerminalView(Vertical):

    def compose(self) -> ComposeResult:

        yield Label(
            "[bold cyan]NEXUS TERMINAL[/bold cyan]"
        )

        yield Log(
            id="terminal-output"
        )

        yield Input(
            placeholder="Type a NEXUS command...",
            id="terminal-input"
        )

    def on_mount(self):

        output = self.query_one(
            "#terminal-output",
            Log
        )

        output.write(
            "[bold cyan]NEXUS Shell v"
            + VERSION
            + "[/bold cyan]"
        )

        output.write(
            "[dim]Type 'help' for commands.[/dim]"
        )

    async def on_input_submitted(
        self,
        event: Input.Submitted
    ):

        command = event.value.strip()

        event.input.value = ""

        if not command:
            return

        output = self.query_one(
            "#terminal-output",
            Log
        )

        output.write(
            f"[bold]nexus@localhost:~$[/bold] "
            f"{command}"
        )

        await self.execute_command(
            command,
            output
        )

    async def execute_command(
        self,
        command: str,
        output: Log
    ):

        parts = command.split()

        cmd = parts[0].lower()

        if cmd == "help":

            output.write(
                """
[cyan]NEXUS COMMANDS[/cyan]

help       Show this help
clear      Clear terminal
status     System status
hostname   Computer hostname
ip         Local IP address
uptime     System uptime
platform   Operating system
network    Network interfaces
processes  Running processes
python     Python version
date       Current date/time
version    NEXUS version
exit       Exit NEXUS
"""
            )

        elif cmd == "clear":

            output.clear()

        elif cmd == "status":

            cpu = psutil.cpu_percent()

            ram = psutil.virtual_memory()

            try:
                disk = psutil.disk_usage("/")
                disk_percent = disk.percent

            except Exception:
                disk_percent = 0

            output.write(
                f"""
CPU:  {cpu:.1f}%
RAM:  {ram.percent:.1f}%
DISK: {disk_percent:.1f}%
"""
            )

        elif cmd == "hostname":

            output.write(
                get_hostname()
            )

        elif cmd == "ip":

            output.write(
                get_local_ip()
            )

        elif cmd == "uptime":

            output.write(
                format_uptime(
                    time.time() - psutil.boot_time()
                )
            )

        elif cmd == "platform":

            output.write(
                platform.platform()
            )

        elif cmd == "python":

            output.write(
                sys.version.split()[0]
            )

        elif cmd == "version":

            output.write(
                f"NEXUS {VERSION}"
            )

        elif cmd == "date":

            output.write(
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )

        elif cmd == "network":

            interfaces = psutil.net_if_addrs()

            for interface, addresses in interfaces.items():

                output.write(
                    f"[cyan]{interface}[/cyan]"
                )

                for address in addresses:

                    if address.family == socket.AF_INET:

                        output.write(
                            f"  {address.address}"
                        )

        elif cmd == "processes":

            processes = []

            for process in psutil.process_iter(
                ["pid", "name"]
            ):

                try:

                    info = process.info

                    processes.append(
                        (
                            info["pid"],
                            info["name"] or "unknown"
                        )
                    )

                except Exception:
                    continue

            for pid, name in processes[:30]:

                output.write(
                    f"{pid:<8} {name}"
                )

        elif cmd == "exit":

            self.app.exit()

        else:

            output.write(
                f"[red]Unknown command:[/red] {cmd}"
            )


# ============================================================
# MAIN APPLICATION
# ============================================================

class NexusApp(App):

    TITLE = APP_NAME
    SUB_TITLE = "Personal Command Center"

    CSS = """

    Screen {
        background: #05070a;
        color: #d9e2ec;
    }

    Header {
        background: #080c12;
        color: cyan;
    }

    Footer {
        background: #080c12;
        color: #8aa0b5;
    }

    .top {
        height: 5;
        padding: 1;
        background: #080c12;
        border: solid #172536;
    }

    #main {
        height: 1fr;
    }

    #navigation {
        width: 22;
        background: #080c12;
        border-right: solid #172536;
        padding: 1;
    }

    #content {
        width: 1fr;
        padding: 1;
    }

    Button {
        width: 100%;
        margin: 0 0 1 0;
    }

    .left-column {
        width: 34%;
        padding: 1;
    }

    .main-column {
        width: 66%;
        padding: 1;
    }

    #system-status {
        height: 2fr;
        border: solid #172536;
        padding: 1;
    }

    #network-panel {
        height: 1fr;
        border: solid #172536;
        padding: 1;
        margin-top: 1;
    }

    #cpu-graph {
        height: 10;
        border: solid #172536;
        padding: 1;
    }

    #core-status {
        height: 1fr;
        border: solid #172536;
        padding: 2;
        margin-top: 1;
    }

    ScannerView,
    ProcessView,
    TerminalView {
        height: 100%;
        padding: 1;
    }

    #scan-log,
    #terminal-output {
        height: 1fr;
        border: solid #172536;
        margin-top: 1;
        padding: 1;
    }

    Input {
        margin: 1 0;
        border: solid #24405b;
    }

    DataTable {
        height: 1fr;
        border: solid #172536;
    }

    Label {
        padding: 1;
    }

    """

    BINDINGS = [
        ("d", "dashboard", "Dashboard"),
        ("n", "network", "Network"),
        ("p", "processes", "Processes"),
        ("t", "terminal", "Terminal"),
        ("q", "quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:

        yield Header()

        yield Horizontal(
            NexusHeader(),
            classes="top"
        )

        yield Horizontal(

            Vertical(

                Button(
                    "▣  DASHBOARD",
                    id="dashboard"
                ),

                Button(
                    "◉  NETWORK",
                    id="network"
                ),

                Button(
                    "▤  PROCESSES",
                    id="processes"
                ),

                Button(
                    ">_ TERMINAL",
                    id="terminal"
                ),

                Button(
                    "×  EXIT",
                    id="exit"
                ),

                id="navigation"
            ),

            Container(
                Dashboard(
                    id="dashboard-view"
                ),
                id="content"
            ),

            id="main"
        )

        yield Footer()

    def on_mount(self):

        self.current_view = "dashboard"

        self.set_interval(
            1,
            self.update_dashboard
        )

    # ========================================================
    # IMPORTANT:
    # THIS METHOD WAS MISSING FROM YOUR VERSION
    # ========================================================
    def update_dashboard(self):
        """
        Update live dashboard widgets.

        This method is called every second by Textual.
        """

        if self.current_view != "dashboard":
            return

        try:
            system_status = self.query_one(
                "#system-status",
                SystemStatus
            )

            cpu_graph = self.query_one(
                "#cpu-graph",
                CPUGraph
            )

            network_panel = self.query_one(
                "#network-panel",
                NetworkPanel
            )

            system_status.update_system()
            cpu_graph.update_graph()
            network_panel.update_network()

        except Exception:
            # The view may currently be transitioning.
            # Ignore the update until the widgets exist again.
            pass

    async def show_view(self, view: str):
        """
        Switch between NEXUS views.

        Textual's remove_children() is asynchronous, so we must
        await it before mounting another widget.
        """

        content = self.query_one(
            "#content",
            Container
        )

        # Remove the currently displayed view completely.
        await content.remove_children()

        # Mount the requested view.
        if view == "dashboard":

            await content.mount(
                Dashboard(
                    id="dashboard-view"
                )
            )

        elif view == "network":

            await content.mount(
                ScannerView()
            )

        elif view == "processes":

            await content.mount(
                ProcessView()
            )

        elif view == "terminal":

            await content.mount(
                TerminalView()
            )

        else:

            return

        self.current_view = view

    # ========================================================
    # BUTTONS
    # ========================================================

    async def on_button_pressed(
        self,
        event: Button.Pressed
    ):

        button_id = event.button.id

        if button_id == "dashboard":

            await self.action_dashboard()

        elif button_id == "network":

            await self.action_network()

        elif button_id == "processes":

            await self.action_processes()

        elif button_id == "terminal":

            await self.action_terminal()

        elif button_id == "exit":

            self.action_quit()

    # ========================================================
    # ACTIONS
    # ========================================================

    async def action_dashboard(self):

        await self.show_view("dashboard")

    async def action_network(self):

        await self.show_view("network")

    async def action_processes(self):

        await self.show_view("processes")

    async def action_terminal(self):

        await self.show_view("terminal")

    def action_quit(self):

        self.exit()


# ============================================================
# ENTRY POINT
# ============================================================

def main():

    try:

        NexusApp().run()

    except KeyboardInterrupt:

        pass


if __name__ == "__main__":
    main()