
import os
import json
import csv
import random
import praw

from pathlib import Path
from datetime import datetime, timezone, timedelta
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/raw"

OUTPUT.mkdir(parents=True, exist_ok=True)

with open(ROOT / "config/collection_config.json") as f:
    CONFIG = json.load(f)

reddit = praw.Reddit(
    client_id=os.environ["REDDIT_CLIENT_ID"],
    client_secret=os.environ["REDDIT_CLIENT_SECRET"],
    user_agent=os.environ["REDDIT_USER_AGENT"]
)

SEED = 42

COLUMNS = [
    "comment_id",
    "series",
    "subreddit",
    "created_utc",
    "date",
    "post_id",
    "parent_id",
    "post_title",
    "comment_text",
    "is_reply",
    "score",
    "permalink",
    "collection_source"
]

for series, settings in CONFIG.items():

    print("\n" + "=" * 50)
    print(f"COLLECTING: {series}")
    print("=" * 50)

    start = datetime.fromisoformat(
        settings["start_date"]
    ).replace(tzinfo=timezone.utc)

    end = datetime.fromisoformat(
        settings["end_date"]
    ).replace(tzinfo=timezone.utc) + timedelta(days=1)

    target = settings["target_comments"]

    filename = series.lower().replace(" ", "")

    output_file = OUTPUT / f"{filename}_raw.csv"

    if output_file.exists():
        print(f"File already exists: {output_file}")
        print("Skipping to avoid overwriting existing data.")
        continue

    # PHASE 1: Discover candidate posts

    posts = {}

    for name in settings["subreddits"]:

        subreddit = reddit.subreddit(name)

        print(f"\nDiscovering posts in r/{name}")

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

    eligible_posts = sorted([
        post_id
        for post_id, timestamp in posts.items()
        if start.timestamp()
        <= timestamp
        < end.timestamp()
    ])

    # Reproducible randomized order
    rng = random.Random(SEED)
    rng.shuffle(eligible_posts)

    print(f"Candidate posts: {len(eligible_posts)}")
    print(f"Target comments: {target}")

    # PHASE 2: Retrieve comments

    seen_comments = set()

    total_retrieved = 0
    total_saved = 0
    successful_posts = 0
    failed_posts = []

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f, fieldnames=COLUMNS
        )

        writer.writeheader()

        progress = tqdm(
            eligible_posts,
            desc=f"Collecting {series}"
        )

        for post_id in progress:

            if total_saved >= target:
                break

            try:
                submission = reddit.submission(
                    id=post_id
                )

                # Expand comments and nested replies
                submission.comments.replace_more(
                    limit=None
                )

                for comment in submission.comments.list():

                    total_retrieved += 1

                    # Remove duplicate comment IDs
                    if comment.id in seen_comments:
                        continue

                    date = datetime.fromtimestamp(
                        comment.created_utc,
                        timezone.utc
                    )

                    # Historical date filtering
                    if not start <= date < end:
                        continue

                    body = comment.body

                    # Exclude unavailable content
                    if body.strip().lower() in [
                        "[deleted]", "[removed]", ""
                    ]:
                        continue

                    # Exclude AutoModerator
                    if (
                        str(comment.author).lower()
                        == "automoderator"
                    ):
                        continue

                    row = {
                        "comment_id": comment.id,
                        "series": series,
                        "subreddit":
                            submission.subreddit.display_name,
                        "created_utc": comment.created_utc,
                        "date": date.isoformat(),
                        "post_id": post_id,
                        "parent_id": comment.parent_id,
                        "post_title": submission.title,
                        "comment_text": body,
                        "is_reply":
                            comment.parent_id.startswith("t1_"),
                        "score": comment.score,
                        "permalink":
                            "https://www.reddit.com"
                            + comment.permalink,
                        "collection_source": "Reddit API"
                    }

                    writer.writerow(row)

                    seen_comments.add(comment.id)
                    total_saved += 1

                successful_posts += 1

                # Save progress after each post
                f.flush()

                progress.set_postfix(
                    saved=total_saved,
                    target=target
                )

            except Exception as e:
                failed_posts.append({
                    "post_id": post_id,
                    "error": str(e)
                })

                print(f"\nError for {post_id}: {e}")

    # PHASE 3: Collection summary

    summary = {
        "series": series,
        "random_seed": SEED,
        "candidate_posts": len(eligible_posts),
        "successful_posts": successful_posts,
        "failed_posts": failed_posts,
        "total_retrieved": total_retrieved,
        "total_saved": total_saved,
        "target_comments": target,
        "target_reached": total_saved >= target
    }

    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / f"{filename}_collection_log.json"

    with open(log_file, "w") as f:
        json.dump(summary, f, indent=4)

    print("\nCOLLECTION SUMMARY")
    print(f"Successful posts: {successful_posts}")
    print(f"Failed posts: {len(failed_posts)}")
    print(f"Retrieved comments: {total_retrieved}")
    print(f"Saved comments: {total_saved}")
    print(f"Target: {target}")
    print(f"Output: {output_file}")

    if total_saved >= target:
        print("TARGET REACHED!")
    else:
        print(f"Shortage: {target - total_saved} comments")

print("\nData collection completed.")

