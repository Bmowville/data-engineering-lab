"""Send only the checks from this run. The reporting job has no stored key."""

import json
import os
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://dataops-observability-api.vercel.app/api/v1/weather-runs"


def main():
    outcome = os.environ["WEATHER_OUTCOME"]
    if outcome not in {"cities", "measurements", "download", "storage", "passed"}:
        raise ValueError("Unexpected weather result")
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    url += ("&" if "?" in url else "?") + urlencode({"audience": ENDPOINT})
    headers = {"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]}
    with urlopen(Request(url, headers=headers), timeout=15) as response:
        token = json.load(response)["value"]
    print(f"::add-mask::{token}", flush=True)
    request = Request(
        ENDPOINT,
        data=json.dumps({"outcome": outcome}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                print("DataOps run", int(json.load(response)["id"]))
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


if __name__ == "__main__":
    main()
