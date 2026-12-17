from pathlib import Path
import pandas as pd
from langdetect import detect_langs, DetectorFactory
from tqdm import tqdm

DetectorFactory.seed = 42

output_dir = Path("data/processed")
output_dir.mkdir(parents=True, exist_ok=True)


def check_language(text):

    text = str(text).strip()

    if len(text.split()) < 5:
        return "uncertain", 0.0, "review_short"

    try:
        result = detect_langs(text)[0]

        if result.lang == "en" and result.prob >= 0.90:
            status = "likely_english"
        else:
            status = "review_language"

        return result.lang, result.prob, status

    except Exception:
        return "unknown", 0.0, "review_unknown"


for series in ["dahmer", "blackbird"]:

    print("\n" + "=" * 50)
    print(series.upper())
    print("=" * 50)

    df = pd.read_csv(
        f"data/processed/{series}_initial_clean.csv"
    )

    results = [
        check_language(text)
        for text in tqdm(df["comment_text"])
    ]

    df["detected_language"] = [r[0] for r in results]
    df["language_confidence"] = [r[1] for r in results]
    df["language_status"] = [r[2] for r in results]

    df.to_csv(
        output_dir / f"{series}_language_checked.csv",
        index=False
    )

    print("\nTotal comments:", len(df))

    print("\nLanguage classification:")
    print(df["language_status"].value_counts())

    print("\nDetected languages:")
    print(df["detected_language"].value_counts())
