#!/usr/bin/env python3

import asyncio
import platform
import socket
import subprocess
import sys
import time
from datetime import datetime

import psutil

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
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
from textual.reactive import reactive
from textual.timer import Timer


APP_NAME = "NEXUS"
VERSION = "0.1.0"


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

    return f"{minutes}m {seconds}s"


def get_local_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_hostname() -> str:
    return socket.gethostname()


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
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        net = psutil.net_io_counters()

        uptime = time.time() - psutil.boot_time()

        self.update(
            f"""
[bold cyan]SYSTEM STATUS[/bold cyan]
────────────────────────────────────

[bold]HOST[/bold]
{get_hostname()}

[bold]OS[/bold]
{platform.system()} {platform.release()}

[bold]IP[/bold]
{get_local_ip()}

[bold]CPU[/bold]
{cpu:5.1f}%

[bold]MEMORY[/bold]
{ram.percent:5.1f}%
{format_bytes(ram.used)} / {format_bytes(ram.total)}

[bold]DISK[/bold]
{disk.percent:5.1f}%
{format_bytes(disk.used)} / {format_bytes(disk.total)}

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

    history = []

    def on_mount(self):
        self.history = [0] * 30
        self.update_graph()

    def update_graph(self):
        cpu = psutil.cpu_percent()

        self.history.append(cpu)

        if len(self.history) > 30:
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

{graph}

Current: [bold]{cpu:.1f}%[/bold]
"""
        )


# ============================================================
# NETWORK INFO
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

            ipv4 = []

            for address in addresses:
                if address.family == socket.AF_INET:
                    ipv4.append(address.address)

            if ipv4:
                lines.append(
                    f"[bold]{interface}[/bold]  {', '.join(ipv4)}"
                )

        self.update("\n".join(lines))


# ============================================================
# LOG PANEL
# ============================================================

class NexusLog(Log):

    def add_event(self, message: str):

        timestamp = datetime.now().strftime("%H:%M:%S")

        self.write(
            f"[dim]{timestamp}[/dim] {message}"
        )


# ============================================================
# NETWORK SCANNER
# ============================================================

class NetworkScanner:

    @staticmethod
    async def scan(ip_base: str, timeout: float = 0.25):

        results = []

        async def check(host):

            try:

                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(
                        host,
                        80
                    ),
                    timeout=timeout
                )

                writer.close()

                try:
                    await writer.wait_closed()
                except Exception:
                    pass

                return host

            except Exception:
                return None

        tasks = []

        for i in range(1, 255):
            host = f"{ip_base}.{i}"
            tasks.append(check(host))

        responses = await asyncio.gather(*tasks)

        for result in responses:

            if result:
                results.append(result)

        return results


# ============================================================
# SCANNER SCREEN
# ============================================================

class ScannerView(Vertical):

    def compose(self) -> ComposeResult:

        yield Label(
            "[bold cyan]NETWORK SCANNER[/bold cyan]\n"
            "[dim]Scan your own local network[/dim]"
        )

        yield Input(
            placeholder="192.168.0",
            id="scan-input"
        )

        yield Button(
            "START SCAN",
            id="start-scan",
            variant="primary"
        )

        yield Log(id="scan-log")

    async def on_button_pressed(self, event: Button.Pressed):

        if event.button.id != "start-scan":
            return

        input_box = self.query_one("#scan-input", Input)
        log = self.query_one("#scan-log", Log)

        base = input_box.value.strip()

        if not base:
            log.write("[red]Enter a network prefix.[/red]")
            return

        log.write(
            f"[cyan]Starting scan: {base}.0/24[/cyan]"
        )

        try:

            results = await NetworkScanner.scan(base)

            if not results:

                log.write(
                    "[yellow]No reachable HTTP hosts found.[/yellow]"
                )

                return

            for host in results:

                log.write(
                    f"[green]ONLINE[/green] {host}"
                )

            log.write(
                f"\n[bold]Found {len(results)} host(s).[/bold]"
            )

        except Exception as error:

            log.write(
                f"[red]Scanner error: {error}[/red]"
            )


# ============================================================
# PROCESS VIEW
# ============================================================

class ProcessView(Vertical):

    def compose(self) -> ComposeResult:

        yield Label(
            "[bold cyan]PROCESSES[/bold cyan]"
        )

        table = DataTable(id="process-table")

        table.add_columns(
            "PID",
            "NAME",
            "CPU %",
            "MEM %",
        )

        yield table

    def on_mount(self):

        self.update_processes()

    def update_processes(self):

        table = self.query_one(
            "#process-table",
            DataTable
        )

        table.clear()

        processes = []

        for process in psutil.process_iter(
            ["pid", "name", "cpu_percent", "memory_percent"]
        ):

            try:

                info = process.info

                processes.append(
                    (
                        info["pid"],
                        info["name"] or "unknown",
                        info["cpu_percent"] or 0,
                        info["memory_percent"] or 0
                    )
                )

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied
            ):
                continue

        processes.sort(
            key=lambda x: x[2],
            reverse=True
        )

        for pid, name, cpu, memory in processes[:30]:

            table.add_row(
                str(pid),
                str(name)[:30],
                f"{cpu:.1f}",
                f"{memory:.1f}"
            )


# ============================================================
# TERMINAL
# ============================================================

class TerminalView(Vertical):

    def compose(self) -> ComposeResult:

        yield Label(
            "[bold cyan]NEXUS TERMINAL[/bold cyan]"
        )

        yield Log(id="terminal-output")

        yield Input(
            placeholder="Type a command...",
            id="terminal-input"
        )

    def on_mount(self):

        output = self.query_one(
            "#terminal-output",
            Log
        )

        output.write(
            "[bold cyan]NEXUS Shell[/bold cyan]"
        )

        output.write(
            "[dim]Type 'help' for available commands.[/dim]"
        )

    async def on_input_submitted(
        self,
        event: Input.Submitted
    ):

        command = event.value.strip()

        if not command:
            return

        input_box = self.query_one(
            "#terminal-input",
            Input
        )

        output = self.query_one(
            "#terminal-output",
            Log
        )

        input_box.value = ""

        output.write(
            f"[bold]nexus@localhost:~$[/bold] {command}"
        )

        await self.execute_command(
            command,
            output
        )

    async def execute_command(
        self,
        command,
        output
    ):

        parts = command.split()

        cmd = parts[0].lower()

        if cmd == "help":

            output.write(
                """
[cyan]Available commands[/cyan]

help       Show this help
clear      Clear terminal
status     Show system status
hostname   Show hostname
ip         Show local IP
uptime     Show system uptime
platform   Show operating system
processes  Show running processes
network    Show network interfaces
date       Show current date/time
python     Show Python version
exit       Exit NEXUS
"""
            )

        elif cmd == "clear":

            output.clear()

        elif cmd == "status":

            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            output.write(
                f"""
CPU:    {cpu:.1f}%
RAM:    {ram.percent:.1f}%
DISK:   {disk.percent:.1f}%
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
                sys.version
            )

        elif cmd == "date":

            output.write(
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )

        elif cmd == "processes":

            processes = []

            for process in psutil.process_iter(
                ["pid", "name"]
            ):

                try:

                    processes.append(
                        (
                            process.info["pid"],
                            process.info["name"]
                        )
                    )

                except Exception:
                    pass

            for pid, name in processes[:20]:

                output.write(
                    f"{pid:<8} {name}"
                )

        elif cmd == "network":

            interfaces = psutil.net_if_addrs()

            for interface in interfaces:

                output.write(
                    f"[cyan]{interface}[/cyan]"
                )

        elif cmd == "exit":

            self.app.exit()

        else:

            output.write(
                f"[red]Unknown command:[/red] {cmd}"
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

Use the navigation keys below to
access network tools, processes,
terminal and system information.
""",
                    id="core-status"
                ),

                classes="main-column"
            )
        )


# ============================================================
# MAIN APP
# ============================================================

class NexusApp(App):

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
        width: 32%;
        padding: 1;
    }

    .main-column {
        width: 68%;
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

    TITLE = "NEXUS"
    SUB_TITLE = "Personal Command Center"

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

    def update_dashboard(self):

        if self.current_view != "dashboard":
            return

        try:

            self.query_one(
                "#system-status",
                SystemStatus
            ).update_system()

            self.query_one(
                "#cpu-graph",
                CPUGraph
            ).update_graph()

            self.query_one(
                "#network-panel",
                NetworkPanel
            ).update_network()

        except Exception:
            pass

    def show_view(self, view):

        content = self.query_one(
            "#content"
        )

        content.remove_children()

        if view == "dashboard":

            content.mount(
                Dashboard(
                    id="dashboard-view"
                )
            )

        elif view == "network":

            content.mount(
                ScannerView()
            )

        elif view == "processes":

            content.mount(
                ProcessView()
            )

        elif view == "terminal":

            content.mount(
                TerminalView()
            )

        self.current_view = view

    def on_button_pressed(
        self,
        event: Button.Pressed
    ):

        button_id = event.button.id

        if button_id == "dashboard":
            self.action_dashboard()

        elif button_id == "network":
            self.action_network()

        elif button_id == "processes":
            self.action_processes()

        elif button_id == "terminal":
            self.action_terminal()

        elif button_id == "exit":
            self.action_quit()

    def action_dashboard(self):

        self.show_view("dashboard")

    def action_network(self):

        self.show_view("network")

    def action_processes(self):

        self.show_view("processes")

    def action_terminal(self):

        self.show_view("terminal")

    def action_quit(self):

        self.exit()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:
        NexusApp().run()

    except KeyboardInterrupt:

        print("\nNEXUS terminated.")