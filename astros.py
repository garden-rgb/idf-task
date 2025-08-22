import os
import time
import requests
import clickhouse_connect

ASTROS_URL = os.getenv("ASTROS_URL", "http://api.open-notify.org/astros.json")

CH_HOST = os.getenv("CH_HOST", "localhost")
CH_PORT = int(os.getenv("CH_PORT", "8123"))
CH_USER = os.getenv("CH_USER", "idfuser")
CH_PASSWORD = os.getenv("CH_PASSWORD", "idfpassword")
CH_DATABASE = os.getenv("CH_DATABASE", "astronautics")
RAW_TABLE    = os.getenv("RAW_TABLE", "astronautics.raw_people")

MAX_ATTEMPTS = int(os.getenv("MAX_ATTEMPTS", "5"))
BASE_SLEEP = float(os.getenv("BASE_SLEEP", "1.0"))

RETRY_STATUSES = {408, 421, 425, 429, 499, 429, 500, 502, 503, 504}


def fetch_with_retries(url: str,
                       max_attempts: int = MAX_ATTEMPTS,
                       base_sleep: float = BASE_SLEEP) -> str:
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            resp = requests.get(url, timeout=15)
            if resp.status_code == 200:
                return resp.text
            if resp.status_code in RETRY_STATUSES:
                last_err = RuntimeError(f"HTTP {resp.status_code}")
            else:
                resp.raise_for_status()

        except requests.HTTPError:
            raise
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = e
        except requests.RequestException as e:
            last_err = e

        if attempt == max_attempts:
            raise RuntimeError(
                f"Не удалось получить {url} за {max_attempts} попыток. Последняя ошибка: {last_err}"
            )

        time.sleep(base_sleep * (2 ** (attempt - 1)))

    raise RuntimeError("Непредвиденная ошибка в fetch_with_retries")


def insert_raw_json(client, source_url: str, raw_json: str):
    client.insert(
        RAW_TABLE,
        [(source_url, raw_json)],
        column_names=["source_url", "raw_json"],
    )


def optimize_for_dedup(client):
    client.command("OPTIMIZE TABLE astronautics.raw_people FINAL")
    client.command("OPTIMIZE TABLE astronautics.people FINAL")


def main():
    raw = fetch_with_retries(ASTROS_URL, MAX_ATTEMPTS, BASE_SLEEP)

    client = clickhouse_connect.get_client(
        host=CH_HOST,
        port=CH_PORT,
        username=CH_USER,
        password=CH_PASSWORD,
        database=CH_DATABASE,
    )
    insert_raw_json(client, ASTROS_URL, raw)

    optimize_for_dedup(client)

    cnt = client.query("SELECT count() FROM astronautics.people").first_row[0]
    print(f"astronautics.people rows: {cnt}")


if __name__ == "__main__":
    main()
