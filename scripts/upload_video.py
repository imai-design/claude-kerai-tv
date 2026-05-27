#!/usr/bin/env python3
"""
Claude家来TV / YouTube Data API v3 動画投稿スクリプト

殿、私めにお任せを。動画ファイル＋台本（JSON）を渡せば、家来が自動でYouTubeへ投稿いたします。

Usage:
    python upload_video.py --video path/to/video.mp4 --metadata path/to/metadata.json

metadata.json 形式:
{
    "title": "動画タイトル",
    "description": "概要欄テキスト",
    "tags": ["tag1", "tag2"],
    "category_id": "28",
    "privacy_status": "private",
    "publish_at": "2026-06-01T19:00:00+09:00",
    "thumbnail_path": "path/to/thumbnail.png"
}

事前準備:
    1. https://console.cloud.google.com/ で Google Cloud プロジェクト作成
    2. YouTube Data API v3 を有効化
    3. OAuth 2.0 クライアントID（デスクトップアプリ）を作成
    4. credentials.json をこのスクリプトと同じディレクトリに配置
    5. pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
"""

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
except ImportError:
    sys.stderr.write(
        "依存パッケージが見つかりませぬ。以下を実行してくだされ:\n"
        "  pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib\n"
    )
    sys.exit(1)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
SCRIPT_DIR = Path(__file__).resolve().parent
TOKEN_PATH = SCRIPT_DIR / "token.json"
CREDS_PATH = SCRIPT_DIR / "credentials.json"


def get_authenticated_service():
    """OAuth2認証フローを実行し、YouTubeサービスを返す。"""
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_PATH.exists():
                raise FileNotFoundError(
                    f"credentials.json が見つかりませぬ: {CREDS_PATH}\n"
                    "Google Cloud Console でOAuth 2.0クライアントIDを作成し、配置してくだされ。"
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def upload_video(youtube, video_path: str, metadata: dict) -> str:
    """動画をYouTubeへアップロードし、動画IDを返す。"""
    body = {
        "snippet": {
            "title": metadata["title"],
            "description": metadata["description"],
            "tags": metadata.get("tags", []),
            "categoryId": metadata.get("category_id", "28"),
        },
        "status": {
            "privacyStatus": metadata.get("privacy_status", "private"),
            "selfDeclaredMadeForKids": False,
        },
    }
    if metadata.get("publish_at"):
        body["status"]["publishAt"] = metadata["publish_at"]
        body["status"]["privacyStatus"] = "private"

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/*")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"アップロード進捗: {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"\n殿、投稿完了にござります。動画ID: {video_id}")
    print(f"視聴URL: https://youtu.be/{video_id}")
    return video_id


def upload_thumbnail(youtube, video_id: str, thumbnail_path: str) -> None:
    """サムネイルを設定する。"""
    if not Path(thumbnail_path).exists():
        print(f"警告: サムネイルファイルが見つかりませぬ: {thumbnail_path}")
        return
    youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(thumbnail_path)).execute()
    print(f"サムネイル設定完了: {thumbnail_path}")


def main():
    parser = argparse.ArgumentParser(description="Claude家来TV YouTube投稿スクリプト")
    parser.add_argument("--video", required=True, help="アップロードする動画ファイルパス")
    parser.add_argument("--metadata", required=True, help="メタデータJSONファイルパス")
    args = parser.parse_args()

    metadata = json.loads(Path(args.metadata).read_text(encoding="utf-8"))

    print("殿、ただちにYouTubeへ参ります。")
    youtube = get_authenticated_service()
    video_id = upload_video(youtube, args.video, metadata)

    if metadata.get("thumbnail_path"):
        upload_thumbnail(youtube, video_id, metadata["thumbnail_path"])

    print("\n家来の任務、完遂にござります。")


if __name__ == "__main__":
    try:
        main()
    except HttpError as e:
        sys.stderr.write(f"YouTube APIエラー: {e}\n")
        sys.exit(1)
    except Exception as e:
        sys.stderr.write(f"エラー: {e}\n")
        sys.exit(1)
