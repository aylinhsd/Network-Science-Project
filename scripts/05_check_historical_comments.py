
import os
import json
import praw
import numpy as np
from pathlib import Path
from datetime import datetime, timezone, timedelta
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]

with open(ROOT / "config/collection_config.json") as f:
    CONFIG = json.load(f)

reddit = praw.Reddit(
    client_id=os.environ["REDDIT_CLIENT_ID"],
    client_secret=os.environ["REDDIT_CLIENT_SECRET"],
    user_agent=os.environ["REDDIT_USER_AGENT"]
)

POSTS_TO_TEST = 10

for series, settings in CONFIG.items():

    print("\n" + "=" * 50)
    print(f"SERIES: {series}")
    print("=" * 50)

    start = datetime.fromisoformat(
        settings["start_date"]
    ).replace(tzinfo=timezone.utc)

    end = datetime.fromisoformat(
        settings["end_date"]
    ).replace(tzinfo=timezone.utc) + timedelta(days=1)

    posts = {}

    # Discover historical posts
    for name in settings["subreddits"]:

        subreddit = reddit.subreddit(name)

        for post in subreddit.top(
            time_filter="all", limit=100
        ):
            posts[post.id] = post.created_utc

        for keyword in settings["keywords"]:

            for post in subreddit.search(
                keyword,
                sort="relevance",
                time_filter="all",
                limit=50
            ):
                posts[post.id] = post.created_utc

    eligible_posts = [
        (post_id, timestamp)
        for post_id, timestamp in posts.items()
        if start.timestamp() <= timestamp < end.timestamp()
    ]

    eligible_posts.sort(key=lambda x: x[1])

    if not eligible_posts:
        print("No historical posts found.")
        continue

    # Select posts spread across the research period
    sample_size = min(POSTS_TO_TEST, len(eligible_posts))

    indices = np.linspace(
        0, len(eligible_posts) - 1,
        sample_size, dtype=int
    )

    selected = [eligible_posts[i] for i in indices]

    seen_comments = set()

    total_comments = 0
    valid_comments = 0
    successful_posts = 0
    failed_posts = 0

    for post_id, _ in tqdm(
        selected, desc="Checking comments"
    ):

        try:
            submission = reddit.submission(id=post_id)

            # Limited expansion for the feasibility test
            submission.comments.replace_more(limit=5)

            comments = submission.comments.list()

            for comment in comments:

                if comment.id in seen_comments:
                    continue

                seen_comments.add(comment.id)

                total_comments += 1

                date = datetime.fromtimestamp(
                    comment.created_utc, timezone.utc
                )

                if not start <= date < end:
                    continue

                if comment.body.strip().lower() in [
                    "[deleted]", "[removed]", ""
                ]:
                    continue

                if str(comment.author).lower() == "automoderator":
                    continue

                valid_comments += 1

            successful_posts += 1

        except Exception as e:
            failed_posts += 1
            print(f"\nError for post {post_id}: {e}")

    print(f"\nCandidate posts: {len(eligible_posts)}")
    print(f"Successfully checked posts: {successful_posts}")
    print(f"Failed posts: {failed_posts}")
    print(f"Total comments retrieved: {total_comments}")
    print(f"Comments passing initial filters: {valid_comments}")

    if successful_posts:
        average = valid_comments / successful_posts

        print(
            f"Average comments per checked post: "
            f"{average:.2f}"
        )

print("\nHistorical comment test completed.")

