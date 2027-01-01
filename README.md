# Yu Portfolio

[![Version](https://img.shields.io/github/v/release/yoya9933/yoya9933.github.io?label=version)](https://github.com/yoya9933/yoya9933.github.io/releases/latest)
[![Release and Deploy](https://github.com/yoya9933/yoya9933.github.io/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/yoya9933/yoya9933.github.io/actions/workflows/deploy.yml)
[![Site Quality](https://github.com/yoya9933/yoya9933.github.io/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/yoya9933/yoya9933.github.io/actions/workflows/quality.yml)
[![Website](https://img.shields.io/badge/website-yoya9933.page-5eead4)](https://yoya9933.page/)

個人作品集網站，正式網址為 `https://yoya9933.page/`。網站採純靜態 HTML / CSS / JavaScript，並以 GitHub Actions 建立經過 allowlist 的 `_site` 部署產物。

**Current website version:** [`VERSION`](./VERSION)

- 版本單一來源：[`VERSION`](./VERSION)
- 版本紀錄：[`CHANGELOG.md`](./CHANGELOG.md)／[網站版 Changelog](https://yoya9933.page/changelog/)
- GitHub 正式版本：[`Releases`](https://github.com/yoya9933/yoya9933.github.io/releases)
- 正式站機器可讀資訊：`https://yoya9933.page/version.json`
- 網頁 Footer 會顯示版本號與實際部署的 Git commit short SHA。

## 代表內容

Selected Work（共 13 件，三案旗艦領銜）：

1. **浮標資料分析與航道風險評估平台**（海洋 LSTM 研究後續實作 · [GitHub](https://github.com/yoya9933/Buoy-data-analysis-V2) · [Case Study](https://yoya9933.page/projects/buoy/)）
2. **成大教務 FAQ 智慧問答系統**（成大官方服務 · BM25 + BGE-M3 / Ollama · [Case Study](https://yoya9933.page/projects/academic-faq-chatbot/)）
3. **股東紀念品服務與 CMS 平台**（大倉代領實際營運 · [正式網站](https://sharegift.tw/) · [GitHub](https://github.com/yoya9933/shareholder-gift-service)）
4. **活動報到與現場營運系統**（2026 台綜大新進教師研習營 · [公開 Demo](https://yoya9933.page/demos/event-checkin/) · [Case Study](https://yoya9933.page/projects/event-checkin/)）
5. **加班管理與行政彙整系統**（成大教發中心實際使用 · [公開分支](https://github.com/yoya9933/yoya9933.github.io/tree/overtime-management-system) · [Case Study](https://yoya9933.page/projects/overtime-management/)）
6. **成大水利系學分與畢業規劃地圖（NCKU Credit Map）**（[公開 Demo](https://yoya9933.page/ncku-credit-map/) · [GitHub](https://github.com/yoya9933/ncku-credit-map)）
7. **AutoVote 股東投票紀錄整理**（Google 登入、集保既有投票查詢與電投圖匯出 · [Case Study](https://yoya9933.page/projects/autovote/)）
8. **楚河棋局｜線上中國象棋**（v1.24.6 · 揭棋、單機 AI 3.2.1 與棋鐘 2.0 · [線上遊玩](https://chuhe-xiangqi-online.sean8411.workers.dev) · [GitHub](https://github.com/yoya9933/chess-online)）
9. **Reliable AI Media Automation Pipeline**（[GitHub](https://github.com/yoya9933/autovideos) · [Case Study](https://yoya9933.page/projects/ai-media-pipeline/)）
10. **Neon Arena｜即時多人德州撲克**（Durable Objects + GTO AI 補位 · [線上遊玩](https://neon-arena-holdem.sean8411.workers.dev/) · [Case Study](https://yoya9933.page/projects/neon-arena/)）
11. **雀華 · 台灣十六張麻將**（2.5D PixiJS v8 + 3D 捨牌特效 + 進階防守 AI · [線上遊玩](https://taiwan-mahjong-online.sean8411.workers.dev/) · [GitHub](https://github.com/yoya9933/taiwan-mahjong-online)）
12. **工程違約金風險評估工具**（824 件工程違約金判決 AI 標註 · Logistic / Ridge / Lasso + RAG Top-5 · [GitHub](https://github.com/yoya9933/liquidated-damages-risk-tool) · [Case Study](https://yoya9933.page/projects/liquidated-damages-risk-tool/)）
13. **水海基金會官網**（財團法人成大水利海洋研究發展文教基金會 · Cloudflare Workers + D1 + R2 CMS · [正式網站](https://foundation-a-scholarships-2026.ncku-9946.chatgpt.site/) · [GitHub](https://github.com/yoya9933/shuihai-foundation) · [Case Study](https://yoya9933.page/projects/shuihai-foundation/)）

另提供中英文首頁、Case Study、Contact 與建置時產生的雙語 CV PDF。

活動報到公開 Demo 完整呈現 QR 報到、即時統計與名單篩選流程。

## 建置與部署架構

```mermaid
flowchart LR
  A["單一資料來源<br/>data/projects.json · timeline.json<br/>data/case-studies/*.html · VERSION"] --> B["靜態建置管線<br/>scripts/build_site.sh"]
  B --> C["render_site.py &amp; render_changelog.py<br/>產生中英文首頁 / Case Study / Changelog"]
  B --> D["build_project_media.py &amp; Chromium<br/>擷取線上站台截圖 / 轉 WebP / 產生雙語 CV PDF"]
  C --> E["allowlist 輸出 _site/<br/>含 CSP、version.json、sitemap.xml"]
  D --> E
  E --> F["品質閘門 scripts/check_site.py<br/>連結 / SEO / 結構 / 揭露文字驗證"]
  F --> G["GitHub Pages 部署<br/>yoya9933.page + 正式站版本核對"]
```

## 版本管理

網站版本採 Semantic Versioning：

```text
MAJOR.MINOR.PATCH
```

發布新版本時修改根目錄 `VERSION`，並同步在 `CHANGELOG.md` 新增相同版本的說明。Pull request 會先驗證兩者一致；合併到 `main` 後，Release workflow 會先完成建置、品質檢查、Pages 部署與正式站版本驗證，再建立尚未存在的 Git tag / GitHub Release。

Build 會自動：

- 將版本寫入所有 HTML 的 `application-version` metadata
- 在中英文首頁 Footer 顯示 `v版本號 · commit`
- 由 `CHANGELOG.md` 產生 `/changelog/`
- 由 project manifest 產生 `sitemap.xml`
- 產生 `/version.json`，包含版本、commit、build time 與 environment
- 將 commit 連回該次 GitHub 原始碼

## 結構

```text
.
├── VERSION
├── CHANGELOG.md
├── data/
│   ├── projects.json
│   ├── timeline.json
│   └── case-studies/
├── docs/CSP.md
├── index.html
├── en/
├── projects/
├── demos/
│   ├── event-checkin/
│   └── ai-media-pipeline/
├── contact/
├── assets/
├── scripts/
├── .github/workflows/
├── robots.txt
└── CNAME
```

## 本機建置

建置腳本需要 Chromium、`librsvg2-bin`、WebP、Ghostscript、Noto CJK 字型、`qrencode` 與 Pillow（`python3-pil`）：

```bash
bash scripts/build_site.sh
```

輸出位置：

```text
_site/
```

部署腳本只會複製明確允許的公開檔案，不會把 repository metadata、CV 原始 HTML、淘汰的專案頁面或 private event data 放入 Pages artifact。

## 本機預覽

建置完成後，以任一靜態伺服器預覽 `_site/`（不要直接開原始 `index.html`，正式站的版本資訊、Changelog 與 sitemap 都是建置時產生的）：

```bash
bash scripts/build_site.sh
python3 -m http.server 8000 --directory _site
# 開啟 http://localhost:8000
```

只改文案時可先跑 `python3 scripts/check_site.py` 做完整性檢查，再建置預覽。

## 驗證

```bash
python3 scripts/check_site.py
```

Pull request 會先跑建置與網站完整性檢查；推送到 `main` 後，部署流程會再建置一次，並於部署後確認正式站版本與 Git commit 已更新。這兩項是部署的必要品質檢查：

- allowlisted production build 與 `check_site.py` 完整性檢查
- 正式部署後確認版本與 Git commit 已更新

## 部署

Push / merge 到 `main` 後，`.github/workflows/deploy.yml` 會依序執行版本驗證、`_site` 建置與品質檢查、部署及正式站驗證，成功後才建立必要的 Git tag / GitHub Release。

---

作者 Sean — 作品集 https://yoya9933.page
