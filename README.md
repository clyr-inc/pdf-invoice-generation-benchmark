# Japanese Invoice PDF Generation Benchmark

Docker隔離環境（Linux arm64 / 11 vCPU）上で、業務システムの日本語請求書PDF出力によく使われる3方式を同一データで実測比較した検証リポジトリです。

## 比較対象と検証環境

- **Headless Chromium**: `node:22-slim` (Node.js v22.24.0) + `chromium` 156.0.8078.159 + `puppeteer-core` 26.3.0 + `fonts-noto-cjk`
- **WeasyPrint**: `python:3.12-slim` (Python 3.12.16) + `weasyprint` 70.0 + Pango/Cairo + `fonts-noto-cjk`
- **Typst**: `python:3.12-slim` (Python 3.12.16) + `typst` 0.15.2 + `fonts-noto-cjk`

## 再現手順（2段階コンテナ隔離）

### 1. 依存パッケージの取得（`--ignore-scripts` / wheel指定）

```bash
docker run --rm --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$PWD:/work" -w /work node:22-slim npm install --ignore-scripts

docker run --rm --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$PWD:/work" -w /work python:3.12-slim \
  pip install --no-cache-dir --only-binary=:all: --target /work/pydeps -r requirements.txt
```

### 2. ビルド＆テストデータの生成

```bash
docker compose build
docker compose run --rm --no-deps typst-bench python3 gen_invoices.py
```

### 3. 計測の実行（外部通信遮断 `internal: true` / `--network=none`）

```bash
for mode in cold1 warm10 batch50 multipage; do
  docker compose run --rm chromium-bench node bench_chromium.mjs "$mode"
  docker compose run --rm weasyprint-bench python3 bench_weasyprint.py "$mode"
  docker compose run --rm typst-bench python3 bench_typst.py "$mode"
done

# 同時5リクエストとメモリ上限（256MB / 512MB）の境界検証
docker run --rm --network=none --memory=256m --memory-swap=256m -v "$PWD:/work" -w /work pdf-bench-chromium:local node bench_chromium.mjs cold1
docker run --rm --network=none --memory=512m --memory-swap=512m -v "$PWD:/work" -w /work pdf-bench-chromium:local node bench_chromium.mjs concurrent5

docker compose down -v
```

## 主な実測結果（2026-12-25 計測）

| 指標 | Headless Chromium | WeasyPrint 70.0 | Typst 0.15.2 |
|---|---:|---:|---:|
| コンテナイメージ容量 | 1.03 GB | 268 MB | 239 MB |
| 初回1枚（プロセス起動込み） | 794.8 ms | 520.9 ms | 374.0 ms |
| 常駐1枚（10回中央値） | 200.8 ms | 130.1 ms | 8.9 ms |
| 50枚連続出力（合計 / 1枚あたり） | 14,602 ms (292.0 ms) | 6,067.2 ms (121.3 ms) | 490.6 ms (9.8 ms) |
| ピークメモリ（通常1〜50枚） | 276.4〜322.8 MB | 107.3〜151.9 MB | 81.9〜101.9 MB |
| PDFファイル容量（1枚・12明細） | 342.2 KB | 311.4 KB | 76.2 KB |
| 256MB制限コンテナでの1枚出力 | 失敗 (Printing failed) | 成功 (594.3 ms) | 成功 (420.0 ms) |
| 512MB制限・同時5件リクエスト | 失敗 (667.3 MB到達) | - | - |

## 確認できた設計上の落とし穴

1. **Chromium のメモリ境界**: 1枚でも 276.4 MB（256MB制限で失敗）、同時5件で 667.3 MB に達し 512MB コンテナで失敗する。
2. **Typst のフォント再スキャン**: `typst.compile()` を毎回呼ぶと `.ttc` フォントを毎回読み込み 1枚約 300 ms かかるが、`typst.Compiler` インスタンスを使い回すと 8.9 ms まで短縮される。
3. **WeasyPrint のフォント設定再利用**: `FontConfiguration()` を使い回さないと 1枚 619.4 ms かかるが、再利用すると 130.1 ms まで短縮される。
4. **Chromium のページ番号二重描画**: CSS の `@page { @bottom-right }` と `page.pdf({ displayHeaderFooter: true, footerTemplate })` を併用するとフッターのページ番号が二重に重なる。
