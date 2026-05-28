# Uptime-Kuma-Reports

A lightweight reporting tool that generates HTML reports from Uptime Kuma monitoring data.

---

## Features

* Exports reports as HTML
* Works directly with Uptime Kuma database backups

---

## Installation

Clone the repository and install the required dependencies:

```bash
git clone https://github.com/AnMalaque/Uptime-Kuma-Reports.git
cd Uptime-Kuma-Reports
pip install -r requirements.txt
```

---

## Usage

### 1. Backup Your Uptime Kuma Database

Locate and copy your `kuma.db` file from your Uptime Kuma installation.

---

### 2. Generate a Report

Run the following command:

```bash
python kumareport.py --db "C:\BackedUpData\kuma.db" --days 30 --output report.html
```

---

## Parameters

| Parameter  | Description                             |
| ---------- | --------------------------------------- |
| `--db`     | Path to the Uptime Kuma database file   |
| `--days`   | Number of days to include in the report |
| `--output` | Output HTML report filename             |

---

## Example

```bash
python kumareport.py --db "D:\Backup\kuma.db" --days 7 --output weekly-report.html
```

---

## Output

The generated report includes:

* Monitor uptime statistics
* Historical monitoring data

---

## Requirements

* Python 3.10+
* Uptime Kuma database backup (`kuma.db`)

---

## License

MIT License
