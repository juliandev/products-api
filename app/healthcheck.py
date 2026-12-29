"""Sonda para Docker HEALTHCHECK: sin shell ni curl."""
import sys
import urllib.request

URL = "http://127.0.0.1:8000/health"


def main(url: str = URL) -> int:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=2) as response:
            return 0 if response.status == 200 else 1
    except OSError:
        return 1


if __name__ == "__main__":
    sys.exit(main())
