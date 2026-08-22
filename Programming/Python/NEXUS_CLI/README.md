# NEXUS

**Personal Command Center** — a terminal-based system intelligence dashboard built with [Textual](https://textual.textualize.io/).

![Version](https://img.shields.io/badge/version-0.2.0-cyan)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## Features

- **Dashboard** — live host info, OS, kernel, IP, CPU, memory, disk, network throughput and uptime
- **CPU Activity Graph** — real-time ASCII sparkline of CPU usage
- **Network Scanner** — fast async scan of your local `/24` subnet with hostname resolution
- **Process Monitor** — sortable table of top processes by CPU usage (PID, name, CPU %, MEM %)
- **NEXUS Terminal** — built-in mini shell (`help`, `status`, `ip`, `uptime`, `network`, `processes`, ...)

## Installation

Requires **Python 3.9+**.

```bash
git clone https://github.com/20player11/nexus-cli.git
cd nexus-cli
pip install -r requirements.txt
```

Or install dependencies directly:

```bash
pip install textual psutil
```

## Usage

```bash
python nexus.py
```

### Keyboard shortcuts

| Key | Module          |
| --- | --------------- |
| `d` | Dashboard       |
| `n` | Network scanner |
| `p` | Processes       |
| `t` | Terminal        |
| `q` | Quit            |

## Terminal commands

```
help       Show available commands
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
```

> **Note:** The network scanner is intended for use only on networks you own or are authorized to test.

## License

[MIT](LICENSE)
