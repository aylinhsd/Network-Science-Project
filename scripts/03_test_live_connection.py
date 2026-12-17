
import os
import praw

reddit = praw.Reddit(
    client_id=os.environ["REDDIT_CLIENT_ID"],
    client_secret=os.environ["REDDIT_CLIENT_SECRET"],
    user_agent=os.environ["REDDIT_USER_AGENT"]
)

subreddits = [
    "DahmerNetflix",
    "BlackBirdAppleTV",
    "TrueCrimeDiscussion"
]

for name in subreddits:
    try:
        subreddit = reddit.subreddit(name)
        print(f"\nChecking r/{name}")

        post = next(subreddit.new(limit=1), None)

        if post is not None:
            print("Access: SUCCESS")
        else:
            print("No posts returned.")

    except Exception as e:
        print(f"Access failed: {e}")

