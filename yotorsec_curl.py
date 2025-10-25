#!/usr/bin/env python3

import argparse
import sys
import time
import random
from urllib.parse import urljoin
from typing import List, Tuple

try:
    import requests
except Exception:
    print("Missing dependency: requests. Install with `pip install requests`.")
    sys.exit(1)

try:
    from bs4 import BeautifulSoup
except Exception:
    print("Missing dependency: beautifulsoup4. Install with `pip install beautifulsoup4`.")
    sys.exit(1)


try:
    import httpx
    HAS_HTTPX = True
except Exception:
    HAS_HTTPX = False

try:
    import colorama
    colorama.init()
    RESET = colorama.Style.RESET_ALL
    RED = colorama.Fore.RED
    GREEN = colorama.Fore.GREEN
    CYAN = colorama.Fore.CYAN
    YELLOW = colorama.Fore.YELLOW
    MAGENTA = colorama.Fore.MAGENTA
except Exception:
    # Fallback ANSI
    RESET = "\033[0m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    CYAN = "\033[96m"
    YELLOW = "\033[93m"
    MAGENTA = "\033[95m"

VERSION = "1.0"
DEVELOPER = "Kidus Alem"

# ASCII banner with YOTOR art
BANNER = f"""
{GREEN}================================================={RESET}
{CYAN}  _____.___.       __                   _________              {RESET}
{CYAN} \__  |   | _____/  |_  ___________   /   _____/ ____   ____  {RESET}
{CYAN}  /   |   |/  _ \   __\/  _ \_  __ \  \_____  \_/ __ \_/ ___\ {RESET}
{CYAN}  \____   (  <_> )  | (  <_> )  | \/  /        \  ___/\  \___ {RESET}
{CYAN}  / ______|\____/|__|  \____/|__|    /_______  /\___  >\___  >{RESET}
{CYAN}  \/                                         \/     \/     \/ {RESET}
{YELLOW}           YotorSec Tool  {RESET}
{MAGENTA}      Version: {VERSION} | Developer: {DEVELOPER}{RESET}
{GREEN}================================================={RESET}
"""

DEFAULT_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/120.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


ALT_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                   "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}


def type_print(text: str, delay: float = 0.002):
    
    for ch in text:
        print(ch, end="", flush=True)
        time.sleep(delay)
    print("")


def show_banner():
    type_print(BANNER, delay=0.001)


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        raise ValueError("empty url")
    if "://" not in raw:
        raw = "http://" + raw
    return raw


def find_static_assets(html: str, base_url: str) -> List[str]:
  
    assets = set()
    soup = BeautifulSoup(html, "html.parser")
    selectors = [
        ("img", "src"),
        ("script", "src"),
        ("link", "href"),
        ("source", "src"),
        ("video", "src"),
        ("audio", "src"),
    ]
    for tag, attr in selectors:
        for node in soup.find_all(tag):
            if node.has_attr(attr):
                href = node[attr]
                if not href:
                    continue
                if href.startswith("data:"):
                    continue
                full = urljoin(base_url, href)
                assets.add(full)
    return sorted(assets)


def print_headers(hdrs: dict):
    for k, v in hdrs.items():
        print(f"{YELLOW}{k}: {v}{RESET}")


def safe_request_requests(url: str, headers: dict, timeout: float, verify: bool) -> Tuple:
   
    session = requests.Session()
    start = time.perf_counter()
    try:
        resp = session.get(url, headers=headers, timeout=timeout, allow_redirects=True, verify=verify)
        elapsed = time.perf_counter() - start
        return resp, elapsed, None
    except requests.exceptions.RequestException as e:
        elapsed = time.perf_counter() - start
        # If it's a RemoteDisconnected or connection aborted, attempt one retry with ALT_HEADERS
        msg = str(e)
        if "RemoteDisconnected" in msg or isinstance(e, requests.exceptions.ChunkedEncodingError) \
           or isinstance(e, requests.exceptions.ConnectionError):
            print(f"{RED}[!] Connection closed by remote or connection error -> retrying once with alternate headers...{RESET}")
            try:
                start2 = time.perf_counter()
                resp = session.get(url, headers={**headers, **ALT_HEADERS}, timeout=timeout, allow_redirects=True, verify=verify)
                elapsed2 = time.perf_counter() - start2
                return resp, elapsed + elapsed2, None
            except Exception as e2:
                return None, elapsed + (time.perf_counter() - start2), e2
        return None, elapsed, e


def fallback_httpx_http2(url: str, headers: dict, timeout: float, verify: bool):
    """Try httpx HTTP/2 client if available (can fix HTTP/2-only endpoints)."""
    if not HAS_HTTPX:
        return None, None, RuntimeError("httpx not installed")
    try:
        with httpx.Client(http2=True, headers=headers, verify=verify, timeout=timeout) as client:
            start = time.perf_counter()
            r = client.get(url, follow_redirects=True)
            elapsed = time.perf_counter() - start
            # Build a minimal object compatible with requests.Response shape for reuse
            class SimpleResp:
                def __init__(self, httpx_resp):
                    self.status_code = httpx_resp.status_code
                    self.reason = httpx_resp.reason_phrase
                    self.url = str(httpx_resp.url)
                    self.headers = dict(httpx_resp.headers)
                    self.text = httpx_resp.text
                    # cookies: httpx returns cookies object; provide list-like
                    self.cookies = httpx_resp.cookies
            return SimpleResp(r), elapsed, None
    except Exception as e:
        return None, None, e


def print_verbose(resp, elapsed, show_body=True):
    try:
        ver = getattr(resp, "raw", None)
        ver_str = "1.x"
        if hasattr(ver, "version"):
            ver_str = getattr(ver, "version")
    except Exception:
        ver_str = "1.x"
    print(f"{CYAN}[+] HTTP Status: {resp.status_code} {getattr(resp,'reason', '')}{RESET}")
    print(f"{CYAN}[+] URL: {resp.url}{RESET}")
    print(f"{CYAN}[+] Elapsed: {elapsed:.3f}s{RESET}\n")
    print(f"{MAGENTA}--- Response Headers ---{RESET}")
    print_headers(resp.headers)
    print(f"{MAGENTA}--- Cookies ---{RESET}")
    try:
        if resp.cookies:
            # requests cookiejar or httpx cookies
            for c in getattr(resp, "cookies", []):
                try:
                    # requests cookie
                    print(f"{GREEN}{c.name}={c.value}; domain={getattr(c,'domain', '-')}; path={getattr(c,'path','-')}{RESET}")
                except Exception:
                    # httpx cookie-like
                    print(f"{GREEN}{c}{RESET}")
        else:
            print(f"{RED}(no cookies){RESET}")
    except Exception:
        print(f"{RED}(cookie display error){RESET}")
    if show_body:
        print(f"{CYAN}--- Response Body (first 1500 chars) ---{RESET}")
        body = getattr(resp, "text", "")
        print(body[:1500] + ("\n\n... (truncated) ..." if len(body) > 1500 else ""))


def print_info_mode(resp, elapsed):
    print(f"{CYAN}[+] Status: {resp.status_code} {getattr(resp,'reason','')}{RESET}")
    print(f"{CYAN}[+] URL: {resp.url}{RESET}")
    print(f"{CYAN}[+] Elapsed: {elapsed:.3f}s{RESET}\n")
    print(f"{MAGENTA}--- Headers ---{RESET}")
    print_headers(resp.headers)
    print(f"{MAGENTA}--- Cookies ---{RESET}")
    try:
        if resp.cookies:
            for c in getattr(resp, "cookies", []):
                try:
                    print(f"{GREEN}{c.name}={c.value}{RESET}")
                except Exception:
                    print(f"{GREEN}{c}{RESET}")
        else:
            print(f"{RED}(no cookies){RESET}")
    except Exception:
        print(f"{RED}(cookie display error){RESET}")
    print(f"{CYAN}--- HTML (first 4000 chars) ---{RESET}")
    text = getattr(resp, "text", "")
    print(text[:4000] + ("\n\n... (truncated) ..." if len(text) > 4000 else ""))


def fetch_assets(assets: List[str], headers: dict, timeout: float, verify: bool, max_assets: int = 30):
    total = min(len(assets), max_assets)
    print(f"\n{MAGENTA}Attempting to fetch up to {total} discovered assets...{RESET}")
    results = []
    for idx, a in enumerate(assets[:max_assets], start=1):
        # simple progress indicator
        spinner = "|/-\\"
        print(f"[{idx}/{total}] Fetching {a}")
        try:
            t0 = time.perf_counter()
            r = requests.get(a, headers=headers, timeout=timeout, allow_redirects=True, verify=verify, stream=True)
            t = time.perf_counter() - t0
            content_type = r.headers.get("Content-Type", "-")
            size = r.headers.get("Content-Length", "-")
            print(f"   => {GREEN}{r.status_code}{RESET} {content_type} size={size} time={t:.3f}s")
            results.append((a, r.status_code, content_type, t))
        except Exception as e:
            print(f"   => {RED}ERROR{RESET}: {e}")
            results.append((a, None, None, e))
        # tiny delay to look nicer
        time.sleep(0.05 + random.random() * 0.05)
    return results


def main(argv):
    show_banner()

    parser = argparse.ArgumentParser(prog="yotorsec_curl.py", description="Hacker-style Python Web Inspector.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-v", "--verbose", action="store_true", help="Verbose output: headers, cookies, body and assets")
    group.add_argument("-i", "--info", action="store_true", help="Info mode: only headers, cookies and static HTML (no assets)")
    parser.add_argument("--assets", action="store_true", help="(with -v) fetch discovered static assets and report status")
    parser.add_argument("--save", "-s", metavar="FILE", help="Save main HTML to FILE")
    parser.add_argument("--insecure", action="store_true", help="Disable SSL certificate verification (insecure)")
    parser.add_argument("-H", "--header", action="append", help="Custom header (can be used multiple times). Example: -H \"X-Test: 1\"")
    parser.add_argument("-t", "--timeout", type=float, default=15.0, help="Request timeout in seconds")
    parser.add_argument("--max-assets", type=int, default=20, help="Max number of assets to fetch when --assets is used")
    parser.add_argument("url", help="URL or domain to fetch (schema optional)")
    args = parser.parse_args(argv)

    try:
        url = normalize_url(args.url)
    except ValueError as e:
        print(f"{RED}[!] Invalid URL: {e}{RESET}")
        sys.exit(2)

    # Build headers
    headers = dict(DEFAULT_HEADERS)
    if args.header:
        for h in args.header:
            if ":" in h:
                name, val = h.split(":", 1)
                headers[name.strip()] = val.strip()
            else:
                print(f"{YELLOW}[!] Ignoring invalid header (expected 'Name: Value'): {h}{RESET}")

    verify = not args.insecure

    # Perform request using requests with safe retry logic
    print(f"{CYAN}[~] Fetching {url} ...{RESET}")
    resp, elapsed, err = safe_request_requests(url, headers=headers, timeout=args.timeout, verify=verify)

    # If requests failed with error and httpx available, try httpx (http2) as fallback
    if err:
        print(f"{RED}[!] Request error using requests: {err}{RESET}")
        if HAS_HTTPX:
            print(f"{CYAN}[~] Attempting HTTP/2 fallback using httpx...{RESET}")
            resp2, elapsed2, err2 = fallback_httpx_http2(url, headers=headers, timeout=args.timeout, verify=verify)
            if err2:
                print(f"{RED}[!] httpx fallback failed: {err2}{RESET}")
                print(f"{YELLOW}[!] Suggestions: try --insecure, check your network, or inspect site via a browser.{RESET}")
                return
            else:
                resp, elapsed, err = resp2, elapsed2, None
        else:
            print(f"{YELLOW}[!] httpx not installed. To try HTTP/2 fallback install: pip install httpx{RESET}")
            print(f"{YELLOW}[!] Suggestions: try --insecure, use a browser UA, or open the site in a browser to see protection (Cloudflare, etc.).{RESET}")
            return

    # If still no response object, print error and exit
    if resp is None:
        print(f"{RED}[!] Failed to fetch URL and no fallback succeeded.{RESET}")
        return

    # Modes
    if args.info:
        print_info_mode(resp, elapsed)
        if args.save:
            try:
                with open(args.save, "w", encoding=getattr(resp, "encoding", "utf-8") or "utf-8") as f:
                    f.write(getattr(resp, "text", ""))
                print(f"{GREEN}[+] Saved HTML to {args.save}{RESET}")
            except Exception as e:
                print(f"{RED}[!] Failed to save file: {e}{RESET}")
        return

    if args.verbose:
        print_verbose(resp, elapsed, show_body=True)
        assets = find_static_assets(getattr(resp, "text", ""), resp.url)
        if assets:
            print(f"\n{MAGENTA}--- Discovered {len(assets)} static asset(s) ---{RESET}")
            for i, a in enumerate(assets, 1):
                print(f"[{i}] {a}")
        else:
            print(f"\n{RED}--- No static assets discovered ---{RESET}")

        if args.assets and assets:
            fetch_assets(assets, headers=headers, timeout=min(10, args.timeout), verify=verify, max_assets=args.max_assets)

        if args.save:
            try:
                with open(args.save, "w", encoding=getattr(resp, "encoding", "utf-8") or "utf-8") as f:
                    f.write(getattr(resp, "text", ""))
                print(f"{GREEN}[+] Saved HTML to {args.save}{RESET}")
            except Exception as e:
                print(f"{RED}[!] Failed to save file: {e}{RESET}")

        return


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[!] Interrupted by user{RESET}")
        sys.exit(130)