# YouTube Data API セットアップ手順

殿、家来がYouTubeへ自動投稿するための準備手順にござります。

## 1. Google Cloud プロジェクト作成

1. <https://console.cloud.google.com/> へアクセス（Chrome個人プロファイル `kaeru3160` 推奨）
2. 「プロジェクトを作成」→ 名前: `claude-kerai-tv`
3. 「APIとサービス」→「ライブラリ」→「YouTube Data API v3」を有効化

## 2. OAuth 2.0 クライアントID作成（動画アップロード用）

1. 「APIとサービス」→「認証情報」→「認証情報を作成」→「OAuthクライアントID」
2. アプリケーションタイプ: **デスクトップアプリ**
3. 名前: `claude-kerai-tv-uploader`
4. ダウンロードしたJSONを `scripts/credentials.json` として配置

## 3. APIキー作成（コメント取得用）

1. 「認証情報を作成」→「APIキー」
2. キーを制限：API制限で「YouTube Data API v3」のみ許可

## 4. ローカル環境セットアップ

```bash
# Python依存パッケージ
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib

# 環境変数（コメント取得用）
echo 'export YOUTUBE_API_KEY="あなたのAPIキー"' >> ~/.zshrc
source ~/.zshrc
```

## 5. 初回認証

```bash
# 動画アップロード初回実行（ブラウザでGoogleログイン）
python scripts/upload_video.py --video sample.mp4 --metadata sample.json
```

初回はブラウザが立ち上がるので、家来TVチャンネルのYouTubeアカウントでログイン。
`scripts/token.json` が自動生成され、以降は再認証不要。

## 6. 動作確認

```bash
# テスト投稿（プライベート公開）
cat > test_metadata.json <<EOF
{
  "title": "[テスト] 家来動作確認",
  "description": "Claude家来TV テスト投稿",
  "tags": ["test", "ClaudeCode"],
  "category_id": "28",
  "privacy_status": "private"
}
EOF

python scripts/upload_video.py --video sample.mp4 --metadata test_metadata.json
```

## トラブルシュート

| 症状 | 対処 |
|---|---|
| `quotaExceeded` | YouTube Data APIは1日10,000ユニット。投稿1本=1,600ユニット消費。1日6本まで |
| `redirect_uri_mismatch` | OAuthクライアントIDの設定で「承認済みリダイレクトURI」に `http://localhost` を追加 |
| `invalid_grant` | `token.json` を削除して再認証 |

## クォータ申請

週3本投稿＋コメント収集なら標準クォータで十分。
将来週10本以上にスケールする場合は「クォータ拡張申請」を提出（審査1-4週間）。
