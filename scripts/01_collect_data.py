
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]

# Load the collection configuration
with open(ROOT / "config/collection_config.json") as f:
    CONFIG = json.load(f)


def get_date_range(series):
    settings = CONFIG[series]

    start = datetime.fromisoformat(
        settings["start_date"]
    ).replace(tzinfo=timezone.utc)

    end = datetime.fromisoformat(
        settings["end_date"]
    ).replace(tzinfo=timezone.utc)

    # Include the entire final day
    end = end + timedelta(days=1)

    return start, end


def is_in_date_range(created_utc, series):
    comment_date = datetime.fromtimestamp(
        created_utc, tz=timezone.utc
    )

    start, end = get_date_range(series)

    return start <= comment_date < end


def test_date_filters():
    print("\nTesting historical date filters...\n")

    for series, settings in CONFIG.items():
        start, end = get_date_range(series)

        assert is_in_date_range(start.timestamp(), series)
        assert not is_in_date_range(
            (start - timedelta(seconds=1)).timestamp(), series
        )
        assert is_in_date_range(
            (end - timedelta(seconds=1)).timestamp(), series
        )
        assert not is_in_date_range(end.timestamp(), series)

        print(f"Series: {series}")
        print(f"Start date: {settings['start_date']}")
        print(f"End date: {settings['end_date']}")
        print(f"Target: {settings['target_comments']} comments")
        print("Date filtering: PASSED\n")

    print("All tests passed successfully.")


if __name__ == "__main__":
    test_date_filters()


