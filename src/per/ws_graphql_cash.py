import argparse
import calendar
import datetime
import os.path
import shutil
from csv import DictWriter
from pathlib import Path

import dotenv
import polars

from per.parsers import parse_wealth_simple_file
from per.ws_gateway import WSGateway

dotenv.load_dotenv()

YEAR = 2026
MONTH = 1
URL = os.getenv("WS_URL")
assert URL is not None
TOKEN = os.getenv("WS_TOKEN")
assert TOKEN is not None
TOKEN = TOKEN.strip()
ACCOUNT_IDS = [os.getenv("WS_ACCOUNT_ID_CASH")]

START_DATE = datetime.datetime(YEAR, MONTH, 1)
LAST_DAY = calendar.monthrange(YEAR, MONTH)[1]
END_DATE = datetime.datetime(YEAR, MONTH, LAST_DAY)


def main(output_dir, backup_dir):
    ws = WSGateway(URL, token=TOKEN)
    activities = ws.fetch_activities_in_range(ACCOUNT_IDS, START_DATE.isoformat(), END_DATE.isoformat())
    activities_df = polars.DataFrame(activities)
    if len(activities) > 0:
        raw_sum = activities_df["amount"].sum()
    else:
        raw_sum = 0

    file_name = f"WS-CASH-{YEAR}-{START_DATE.strftime('%b')}.csv"
    file_path = Path(output_dir, file_name)
    old_total = 0

    if os.path.exists(file_path):
        df = polars.read_csv(file_path)
        old_total = df["amount"].sum()
        shutil.copy(
            file_path,
            os.path.join(backup_dir, f"{file_name}-{datetime.datetime.now().isoformat().replace(':', '')}"),
        )

    with open(file_path, "w+", newline="") as fh:
        dw = DictWriter(fh, fieldnames=["date", "transaction", "description", "amount", "balance"])
        dw.writeheader()
        dw.writerows(activities)

    df = parse_wealth_simple_file(file_path, "WS-CASH")

    print(df.head())
    print(df.tail())
    print(f"Total: {df['amount'].sum()} ({len(activities)})")
    print(f"Old Total: {old_total} ({len(df.count())})")
    print(f"Added: {df['amount'].sum() - old_total}")
    print(f"Check - {df['amount'].sum() - raw_sum}")
    return file_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Categorize Expenses")
    parser.add_argument("--output-dir", type=str, help="Folder to output to")
    parser.add_argument("--backup-dir", type=str, help="Folder to backup previous file")

    args = parser.parse_args()

    output_dir = args.output_dir or os.getenv("BUDGETING_FILES_DIR")
    backup_dir = args.backup_dir or os.getenv("BACKUP_DIR")
    outfile_path = main(output_dir, backup_dir)
    print(f"Wrote to {outfile_path}")
