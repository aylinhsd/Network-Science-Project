
import os
import praw


def connect_reddit():
    required = [
        "REDDIT_CLIENT_ID",
        "REDDIT_CLIENT_SECRET",
        "REDDIT_USER_AGENT"
    ]

    missing = [key for key in required if not os.getenv(key)]

    if missing:
        print("Missing credentials:", ", ".join(missing))
        return None

    reddit = praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent=os.environ["REDDIT_USER_AGENT"]
    )

    return reddit


if __name__ == "__main__":
    reddit = connect_reddit()

    if reddit is not None:
        print("Reddit client initialized successfully.")
        print("No live API requests performed.")

