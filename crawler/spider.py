"""
Spider module: Handles HTTP fetching, user agent rotation, HTML normalization, and live source reachability.
"""
import urllib.request
import urllib.error
import ssl
import time
from typing import Tuple, Optional, Dict
from bs4 import BeautifulSoup


DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
}


class ScholarshipSpider:
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

    def fetch_url(self, url: str) -> Tuple[int, str, str, Dict[str, str]]:
        """
        Fetches web page content.
        Returns: (status_code, cleaned_text, raw_html, response_headers)
        """
        req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout, context=self.ctx) as resp:
                status_code = resp.getcode()
                raw_bytes = resp.read()
                charset = resp.headers.get_content_charset() or "utf-8"
                raw_html = raw_bytes.decode(charset, errors="replace")
                
                # Parse with BeautifulSoup for clean text extraction
                soup = BeautifulSoup(raw_html, "html.parser")
                # Remove scripts, styles, navigations
                for tag in soup(["script", "style", "nav", "footer", "noscript", "svg"]):
                    tag.decompose()
                
                cleaned_text = soup.get_text(separator="\n", strip=True)
                headers_dict = dict(resp.headers.items())
                return status_code, cleaned_text, raw_html, headers_dict
        except urllib.error.HTTPError as e:
            return e.code, "", "", {}
        except urllib.error.URLError as e:
            return 503, "", "", {}
        except Exception as e:
            return 500, "", "", {}
