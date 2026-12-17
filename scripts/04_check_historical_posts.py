
import os
import json
import praw
from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]

with open(ROOT / "config/collection_config.json") as f:
    CONFIG = json.load(f)

reddit = praw.Reddit(
    client_id=os.environ["REDDIT_CLIENT_ID"],
    client_secret=os.environ["REDDIT_CLIENT_SECRET"],
    user_agent=os.environ["REDDIT_USER_AGENT"]
)

for series, settings in CONFIG.items():

    start = datetime.fromisoformat(
        settings["start_date"]
    ).replace(tzinfo=timezone.utc)

    end = datetime.fromisoformat(
        settings["end_date"]
    ).replace(tzinfo=timezone.utc) + timedelta(days=1)

    print("\n" + "=" * 50)
    print(f"SERIES: {series}")
    print("=" * 50)

    for name in settings["subreddits"]:

        subreddit = reddit.subreddit(name)
        posts = {}

        print(f"\nChecking r/{name}")

        try:
            print("Retrieving top historical posts...")

            for post in subreddit.top(
                time_filter="all", limit=100
            ):
                posts[post.id] = post.created_utc

            for keyword in settings["keywords"]:

                print(f"Searching: {keyword}")

                for post in subreddit.search(
                    keyword,
                    sort="relevance",
                    time_filter="all",
                    limit=50
                ):
                    posts[post.id] = post.created_utc

            dates = [
                datetime.fromtimestamp(ts, timezone.utc)
                for ts in posts.values()
            ]

            matching = [
                d for d in dates if start <= d < end
            ]

            earlier = [
                d for d in dates if d < start
            ]

            print(f"\nUnique posts retrieved: {len(posts)}")
            print(f"Posts inside target window: {len(matching)}")
            print(f"Posts before target window: {len(earlier)}")

            if dates:
                print(f"Oldest retrieved post: {min(dates).date()}")
                print(f"Newest retrieved post: {max(dates).date()}")

        except Exception as e:
            print(f"Error: {e}")

print("\nHistorical post test completed.")

