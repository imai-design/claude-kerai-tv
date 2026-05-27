#!/usr/bin/env python3
"""
Claude家来TV / YouTube コメント収集スクリプト

視聴者からの「お題」候補をコメント欄から収集し、JSON出力。

Usage:
    python fetch_comments.py --video-id <YOUTUBE_VIDEO_ID> --output topics.json

事前準備:
    1. https://console.cloud.google.com/ で APIキーを発行
    2. 環境変数 YOUTUBE_API_KEY にセット
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    sys.stderr.write(
        "依存パッケージが見つかりませぬ:\n"
        "  pip install google-api-python-client\n"
    )
    sys.exit(1)

ODAI_KEYWORDS = ["お題", "やってほしい", "やって", "見たい", "次回", "リクエスト", "希望", "challenge"]


def fetch_comments(api_key: str, video_id: str, max_results: int = 200) -> list:
    youtube = build("youtube", "v3", developerKey=api_key)
    comments = []
    next_page = None
    while len(comments) < max_results:
        req = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=min(100, max_results - len(comments)),
            order="relevance",
            textFormat="plainText",
            pageToken=next_page,
        )
        res = req.execute()
        for item in res.get("items", []):
            top = item["snippet"]["topLevelComment"]["snippet"]
            comments.append({
                "author": top["authorDisplayName"],
                "text": top["textDisplay"],
                "likes": top["likeCount"],
                "published_at": top["publishedAt"],
            })
        next_page = res.get("nextPageToken")
        if not next_page:
            break
    return comments


def detect_odai(comments: list) -> list:
    """お題っぽいコメントをスコア順に並べる。"""
    scored = []
    for c in comments:
        text = c["text"]
        score = c["likes"]
        for kw in ODAI_KEYWORDS:
            if kw in text:
                score += 5
        if re.search(r"[!！？\?]$", text):
            score += 2
        if 10 <= len(text) <= 200:
            score += 3
        scored.append({**c, "odai_score": score})
    return sorted(scored, key=lambda x: x["odai_score"], reverse=True)


def main():
    parser = argparse.ArgumentParser(description="Claude家来TV コメント収集")
    parser.add_argument("--video-id", required=True, help="YouTube動画ID")
    parser.add_argument("--output", default="topics.json", help="出力ファイル名")
    parser.add_argument("--api-key", default=os.environ.get("YOUTUBE_API_KEY"))
    args = parser.parse_args()

    if not args.api_key:
        sys.stderr.write("環境変数 YOUTUBE_API_KEY をセットするか --api-key を指定してくだされ\n")
        sys.exit(1)

    print(f"動画 {args.video_id} のコメントを取得中...")
    comments = fetch_comments(args.api_key, args.video_id)
    print(f"取得: {len(comments)}件")

    ranked = detect_odai(comments)
    Path(args.output).write_text(json.dumps(ranked, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n殿、お題候補を {args.output} に保管いたしました。")
    print("\n上位5件:")
    for i, c in enumerate(ranked[:5], 1):
        print(f"  {i}. [{c['odai_score']}pt] @{c['author']}: {c['text'][:60]}")


if __name__ == "__main__":
    try:
        main()
    except HttpError as e:
        sys.stderr.write(f"YouTube APIエラー: {e}\n")
        sys.exit(1)
