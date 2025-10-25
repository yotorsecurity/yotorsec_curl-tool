# =================================================
  _____.___.       __                   _________
 \__  |   | _____/  |_  ___________   /   _____/ ____   ____
  /   |   |/  _ \   __\/  _ \_  __ \  \_____  \_/ __ \_/ ___\
  \____   (  <_> )  | (  <_> )  | \/  /        \  ___/\  \___
  / ______|\____/|__|  \____/|__|    /_______  /\___  >\___  >
  \/                                         \/     \/     \/
           YotorSec Tool
      Version: 1.0 | Developer: Kidus Alem
=================================================

**YotorSec Tool** is a hacker-style Python web inspector developed by **Kidus Alem (Yotor)**.  
It fetches data from any URL or domain, inspects headers, cookies, HTML content, and optionally crawls static assets. Lightweight, scriptable, and designed for developers, security researchers, and anyone who wants a fast snapshot of a website.

**Website:** [https://kidusalem.xo.je](https://kidusalem.xo.je)  
**GitHub:** [https://github.com/yotorsecurity](https://github.com/yotorsecurity)

---

## 🔹 About the Tool

YotorSec is a combination of `Yotorsec_curl.py tool` and a lightweight web inspector.  
It provides a **quick, structured overview of any web page**, including:

- HTTP response headers  
- Cookies  
- Main HTML content  
- Status of discovered assets (images, scripts, styles)  
- Optionally save HTML content for offline analysis  

Designed for developers, security researchers, and students who need **fast reconnaissance** or want to **generate structured Markdown notes** automatically.

---

## 🔹 How YotorSec Works

1. Accepts a **target URL or domain** (schema optional).  
2. Sends an HTTP request and retrieves **main HTML, headers, and cookies**.  
3. Optionally parses HTML for **static assets** (images, CSS, JS).  
4. Fetches discovered assets (if `--assets` enabled) and reports their **HTTP status**.  
5. Saves HTML if the `--save` option is provided.  
6. Outputs structured information that can be converted into **Markdown notes** for documentation or reports.

---

## 🔹 All Commands & Features

| Command / Flag | Description |
|----------------|-------------|
| `-h, --help` | Show help message and exit |
| `-v, --verbose` | Verbose output: headers, cookies, HTML body, and assets |
| `-i, --info` | Info mode: only headers, cookies, main HTML (no assets) |
| `--assets` | With `-v`, fetch discovered static assets and report status |
| `--save FILE, -s FILE` | Save main HTML to `FILE` |
| `--insecure` | Disable SSL certificate verification (use with caution) |
| `-H HEADER, --header HEADER` | Add custom request headers (can be used multiple times) |
| `-t TIMEOUT, --timeout TIMEOUT` | Request timeout in seconds |
| `--max-assets MAX_ASSETS` | Max number of assets to fetch when `--assets` is used |

---

## 🔹 How to Use

### Basic Info Mode
```bash
python yotorsec_curl.py -i https://example.com
```
Verbose Mode with Assets
```bash

python yotorsec_curl.py -v --assets --max-assets 20 https://example.com
```
Save HTML to File
```bash

python yotorsec_curl.py -i -s saved_page.html https://example.com
```
Custom Headers and Timeout
```bash
python yotorsec_curl.py -i -H "User-Agent: YotorSec/1.0" -t 10 https://example.com
```
Insecure Mode (Self-Signed Certificates)
```bash
python yotorsec_curl.py -v --insecure https://dev-server.local
```