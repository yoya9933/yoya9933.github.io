# Changelog

網站版本遵循 Semantic Versioning（SemVer）：`MAJOR.MINOR.PATCH`。

## v1.8.46 — 2027-01-01

- 修正建置與檢查腳本的邊界容錯：WebP 尺寸改以純 Python 解析（無 Pillow 也能檢查）、拒絕跳脫站點根目錄的本機引用與 manifest 路徑、CSP meta 容忍屬性順序並檢查 protocol-relative／`data:` 資源、manifest JSON 容錯、頁尾版本注入可重複執行，以及無 tzdata 環境的時區備援。
- 強化無障礙與列印樣式：404 頁補上 skip link 與唯一 `h1`、主要內容加上 `id="main"`，列印時隱藏導覽與工具列並保留 CV A4 版型。
- 校正雙語案例文案與版本：`chess` 同步至 v1.24.6 並補齊英文限定語、移除加班管理重複句、同步大倉 CMS 英文第 4 張卡片與架構圖說明、修正台灣麻將「自動摸切」。
- 新增可在 Windows 離線執行的 Python `unittest` 與 Node `node --test` 測試（19 + 6 項），並納入 Site Quality CI。

## v1.8.45 — 2027-01-01

- 新增第 13 件代表專案「水海基金會官網 (`shuihai-foundation`)」，收錄財團法人成大水利海洋研究發展文教基金會 9 個 SSR 公開頁面、6 項獎學金辦法、6 大管理模組、Cloudflare Workers + D1（4 份 SQL 遷移／8 張表、原子排序與樂觀鎖）+ R2 附件驗證與 Miniflare 自動化測試。
- 補齊 `shuihai-foundation` 中英文 Case Study、`public_site_capture` 截圖設定與備援架構 SVG（`assets/projects/shuihai-foundation.svg`）。
- 同步更新中英文首頁「我平常在做的事」、雙語 CV 來源、`README.md` 專案總覽與 `scripts/check_site.py` 13 件專案檢查。

## v1.8.44 — 2026-12-17

- 截圖產製流程清除過期 PNG／WebP 輸出並驗證 PNG 尺寸，確保發布的預覽圖為最新版本（PR #79）。

## v1.8.43 — 2026-12-15

- 新增第 12 件代表專案「工程違約金風險評估工具 (`liquidated-damages-risk-tool`)」，收錄 824 件工程違約金判決 AI 標註、Logistic／Ridge／Lasso 現場訓練與 RAG Top-5 相似案例檢索，並補齊中英文 Case Study 與架構視覺。
- 同步既有專案資訊與連結：更新 `shareholder-cms` 的正式公開 Repo 連結（`shareholder-gift-service`）並正向化其 Case Study 卡片、補上 `ncku-credit-map` 公開 Repo 連結。
- 反映近期 GitHub 功能升級：`taiwan-mahjong-online` 納入 3D 捨牌拋物線／水波特效、和風 BGM、進階防守做牌 AI、DO Hibernation 修復並改採 `public_site_capture` 實機預覽；`neon-arena` 補充 GTO 位置感知 AI 與下注籌碼動畫；`chess` 補充 v1.24.5、單機 AI 3.2.1 與棋鐘 2.0。
- 更新中英文首頁「我平常在做的事」與雙語 CV（補齊成大教務 FAQ、工程違約金風險評估工具、雀華麻將與完整技術棧），並依 `sean-github-portfolio` 規範於 `README.md` 補上 Mermaid 建置部署架構圖。

## v1.8.42 — 2026-12-14

- 更新「雀華 · 台灣十六張麻將 (`taiwan-mahjong-online`)」線上遊玩入口為 Cloudflare Workers 正式站 (`https://taiwan-mahjong-online.sean8411.workers.dev/`)。

## v1.8.41 — 2026-12-14

- 於中英文作品集與 Case Study 新增「雀華 · 台灣十六張麻將 (`taiwan-mahjong-online`)」，附上線上遊玩入口、GitHub 原始碼與系統架構預覽。
- 更新網站檢查與 README 說明。

## v1.8.40 — 2026-12-14

- 同步 AutoVote 中英案例與網站檢查，保留既有紀錄、授權測試和新票提交狀態，讓新版文案通過部署驗證。

## v1.8.39 — 2026-12-14

子頁與 Demo 文案改為純正向陳述。

- 專案子頁（projects.json 與 20 檔 Case Study）以功能、成果與技術直接呈現；成大教務 FAQ 定位為成大官方服務。
- 活動報到與 AI 媒體 Demo、Contact、404 與 CV 文案同步正向化，網站檢查同步更新。

## v1.8.38 — 2026-12-14

首頁文案改為純正向陳述：作品、成果與技術直接呈現。

- Hero 與 Selected Work 導言聚焦實際營運系統、旗艦三案與十個代表專案的功能與成果，中英文同步。
- 旗艦卡亮點改寫為成果與方法陳述：浮標評估方法、137 筆 FAQ 與依據引用、大倉 CMS 營運內容更新。
- 專案徽章、標籤與提示改為功能導向標籤（LSTM · Streamlit、AI / RAG、Live Demo 等）。

## v1.8.37 — 2026-12-14

作品先行：Selected Work 前移至首屏，旗艦卡先寫證據，AutoVote 移除失效入口。

- Selected Work 移到 Hero 之後、Achievements／Experience 之前（中英文同步，章節編號重排）；導覽順序同步。
- 首推三旗艦：浮標 V2（prototype、合成／測試資料，指標不當真實成效）、成大教務 FAQ（137 筆為資料量、非準確率）、大倉 CMS（實際營運）；旗艦卡先寫「我做了什麼／怎麼驗證」再放圖。
- 「真正有人用」明確限定大倉 CMS、活動報到、加班管理三案；其餘標示 prototype／pilot／個人專案。
- NCKU Credit Map 加入 Selected Work，連公開 demo（yoya9933.page/ncku-credit-map/），定位為個人 prototype。
- AutoVote 公開入口目前 HTTP 530 無法連線，移除入口連結改連說明頁；文案明寫只整理既有紀錄、不送出新票，22 張為一次授權測試、非使用量。不重啟主機、不啟用投票功能。

## v1.8.36 — 2026-12-14

精簡首頁事蹟清單，首屏只保留近年技術成果。

- 桌面與手機統一為同一份事蹟清單：首屏顯示 2025 NODASS 海洋大數據競賽特優、2025 高通台灣 AI 黑客松季軍，以及 NVIDIA Jetson Nano 人工智慧應用認證。
- 其餘 24 筆事蹟（學業、早期競賽與其他技術認證）收進原生 details 摺疊區，展開後仍可查看完整紀錄與證據連結；中英文首頁同步。
- 事蹟資料的精選標記由 mobile_featured 改為 featured，渲染與網站完整性檢查同步更新，確保每筆事蹟只出現一次且精選項目位於摺疊區之前。

## v1.8.35 — 2026-11-27

統一 AutoVote 作品頁中文字體並整理資訊卡片的文字層次。

- 將 AutoVote 的繁體中文無襯線字型設定移到整個頁面的 body，涵蓋主要內容、導航、產生的專案資訊與作品導覽，避免不同區塊繼承不一致的字型。
- 在既有系統字型中優先選擇繁體中文無襯線字型，無須外部字型服務或額外下載。
- 資訊卡統一白底、深藍灰標題、較清楚的正文顏色、400/700 字重與段落行高。
- 加入中英文頁面字型 class 與 CSS 設定檢查；維持 AutoVote 功能與其他作品頁內容不變。

## v1.8.34 — 2026-11-24

修正 AutoVote 作品頁的繁體中文字體及字重顯示。

- 中英文 AutoVote 案例頁優先採用系統內建的繁體中文無襯線字型（Windows 微軟正黑體、macOS 蘋方及 Noto Sans），避免 Latin 字型回退到明體造成文字風格不一致。
- 調整段落字級、卡片標題字重與顏色、主副標字距、章節標題和資訊欄位字型，提升閱讀一致性。
- 限定在 AutoVote 作品頁，不更動其他作品、首頁及外部資源載入；保留原有功能與內容敘述。

## v1.8.33 — 2026-11-24

修正 AutoVote Case Study 的閱讀排版與卡片文字結構。

- 避免故事型段落套用共用 Case Study 的 170px 左側標籤欄，消除長標題與補充文字被擠進窄欄的問題。
- 把 Autovote 標題調整為主標、副標兩種字級；角色與技術資訊改為桌面三欄、平板雙欄、手機單欄。
- 中英文資訊卡使用獨立段落呈現說明，修正粗體標題和正文視覺上黏連；統一內文段距與行高。
- 僅調整 AutoVote 作品頁的 HTML / CSS，保留原有內容、網站流程及新票尚待正式驗收的說明。

## v1.8.32 — 2026-11-24

將 AutoVote 作品介紹改為以使用情境和開發動機為核心的敘事。

- 中英文作品卡與 Case Study 改從查詢、找圖、整理、列印的實際困擾切入，說明「為什麼做」與「能幫什麼忙」。
- 將底層技術細節收斂到必要的資安說明和技術欄位，增加使用情境與目前成果的白話介紹。
- 同步調整預覽圖文字，從技術架構圖改為「原本逐筆操作 → AutoVote 協助整理 → 輸出檔案」。
- 保留 22 筆本機匯出成果及公開網站端到端流程、新票送出尚未驗收等限制；未更動系統程式碼或公開任何客戶資料。

## v1.8.31 — 2026-11-24

在中英文 Portfolio 加入 AutoVote 股東電子投票輔助平台。

- 新增第五筆 AutoVote 代表作品與雙語 Case Study，既有其餘作品依序後移；同步更新首頁九筆作品文案。
- 介紹 Google 登入、FastAPI、Playwright、Windows DPAPI、集保既有投票查詢與 22 筆官方電投圖本機匯出。
- 加入不含客戶資料的 SVG 架構圖；不公開 private Repository，也不將公開入口描述為已完成新票投票驗收。
- 明確揭露新票送出維持關閉、公開憑證至取圖流程尚未端到端驗收；沿用原有建置與品質檢查流程。

## v1.8.30 — 2026-11-22

修正中英文履歷固定 A4 頁面內文字過度擁擠及裁切風險。

- 調整研究經歷、專案、區段、技術標籤與頁面內邊距，保留中英文各一頁與原有內容。
- 讓研究職稱及日期並列，濃縮英文專案重複敘述，改善側欄連結換行。
- 不變更網站其他頁面或既有作品的公開聲明。

## v1.8.29 — 2026-11-22

重新設計「成大教務 FAQ 智慧問答系統」作品預覽圖。

- 將原本的三欄式文字架構圖改為概念性教務問答介面，讓問題、回答與參考條目更容易理解。
- 清楚呈現五個教務相關單位、137 筆 FAQ、BM25 + BGE-M3 混合檢索及 Ollama 本地生成。
- 維持原本的 SVG 產圖與 WebP 建置流程，明確標示為非實際系統截圖，不增加相依套件。

## v1.8.28 — 2026-11-20

在中英文 Portfolio 新增成大教務 FAQ 智慧問答系統。

- 新增第八筆作品，排列在第四位；保留現有作品與上下篇導航、分享、SEO 產生流程。
- 建立雙語 Case Study，介紹 137 筆 FAQ、Hybrid Retrieval、Ollama 本地生成、依據與 BM25 降級設計。
- 加入不含真實資料的 SVG 架構示意圖，沿用現有產圖流程。
- 介紹技術成果，不宣稱成大官方背書或已驗證的準確率。

## v1.8.27 — 2026-11-12

補充海軍官校 LSTM／PM 經歷對應的「海洋的後裔」高通黑客松獲獎紀錄。

- 中英文首頁與履歷連結既有高通 AI 黑客松季軍報導，保留原有工作經歷的日期與排序。
- 「海洋的後裔」和 NODASS 浮標資料平台維持區分，避免混為同一研究成果。
- 沿用既有 HTML 和版本發布流程；不新增專案卡、依賴或無法證實的量化內容。

## v1.8.26 — 2026-11-12

同步公開中英文 CV 的研究與工作經歷排序與日期。

- 中英文 A4 履歷依任職開始時間倒序排列四段經歷，補上任職期間。
- 沿用現有 CV 排版與 PDF 建置流程；增加雙語日期、排序檢查。
- 保留現有任務描述，無新增第三方依賴。

## v1.8.25 — 2026-11-12

研究與工作經歷依開始年月倒序排列，並補上任職期間。

- 中英文首頁經歷區統一為成大水利系（2026.08–現任）、成大教發中心（2026.06–現任）、台大（2026.01–現任）、海軍官校（2024.03–2026.02）。
- 使用語意化 time 日期標記並調整卡片日期樣式；保留原職稱、工作說明與作品連結。
- 擴充網站品質檢查，驗證四段經歷的排序與日期，無新增套件。

## v1.8.24 — 2026-11-12

首頁區塊色彩分層：保留紫藍識別，增加暖金、青綠、淡紫藍與深海軍藍。

- 中英文首頁的事蹟、作品、技能區加入全寬柔和底色；首頁維持淺色，經歷區保持中性背景作為視覺緩衝。
- 事蹟區以暖金標籤、年份與細線強調成果；作品區使用青綠底搭配白色卡片，技能區使用淡紫藍底。
- 聯絡區改為深海軍藍，保留高對比文字和按鈕；沿用紫藍色主要操作與既有響應式版型。
- 加入中英文色彩區塊的結構檢查，不增加 JavaScript、套件或額外部署資源。

## v1.8.23 — 2026-11-12

重新聚焦實際交付的作品，並說明海洋 LSTM 研究與後續浮標專案的關係。

- 作品排序改以已正式營運的商業 CMS、活動報到、成大加班管理系統優先；浮標平台移至第六，移除 FEATURED 標記。
- 中英文首頁與履歷簡化海軍官校海洋 LSTM 研究／PM 經歷描述，不推定與浮標平台是同一計畫；兩者分開呈現。
- 浮標作品明確保留模型尚待獨立測試驗證的限制；不修改既有得獎紀錄，不新增未證實成果。
- 中英文首頁介紹與 README 同步調整，沿用既有 JSON 專案排序與渲染機制，無新增相依套件。

## v1.8.22 — 2026-11-11

作品導覽、手機所在區塊提示及複製作品連結。

- 在既有中英文 Case Study 上下篇導覽增加「返回作品列表」，沿用原先以 data/projects.json 排序的前後連結。
- 手機導覽列顯示目前所在區塊，重用既有 aria-current 與 scroll position 判斷，不增加第二套捲動監聽。
- 中英文首頁作品卡與各 Case Study 加入正式作品網址的一鍵複製，成功後提供提示；瀏覽器未允許 Clipboard API 時可手動複製。
- 擴充網站品質檢查，確認中英文的按鈕數量、正確網址、返回連結與執行程式；不新增相依套件。

## v1.8.21 — 2026-11-11

Case Study 加入依首頁作品排序自動產生的上下篇導覽。

- 七篇作品的中英文頁面結尾加入「上一篇／下一篇作品」連結及相鄰作品名稱；第一篇、最後一篇只顯示存在的方向。
- 導覽直接使用 data/projects.json 的 order，日後調整順序不必手動修改各頁連結。
- 使用原生 HTML 連結及既有 CSS 風格，手機改為單欄；補上雙語、正確連結與首尾邊界檢查，不新增 JavaScript 或套件。

## v1.8.20 — 2026-11-11

補充兩段成大研究助理的實際工作內容，並連結既有活動報到專案。

- 成大水利系研究助理：水庫水文資料清洗、彙整及水庫自動化報表建立。
- 成大教發中心研究助理：網站架設、加班管理系統開發、影片剪輯與配音，以及台綜大教師研習營活動報到系統開發。
- 中英文首頁工作經歷與雙語 CV 同步更新；活動報到／簽到系統和現有 Case Study 是同一專案，不新增重複條目。
- 保留四段研究助理經歷和既有專案，不補寫未經確認的任職期間或量化成果；新增雙語內容檢查。

## v1.8.19 — 2026-11-11

長頁面導覽與作品後行動呼籲優化。

- 中英文首頁導覽列依目前所在區塊高亮，使用 aria-current 標示閱讀位置，並顯示細閱讀進度條。
- 捲動超過首屏後出現「回到頂部」固定連結；使用原生錨點、尊重減少動態效果設定，不新增套件。
- 作品卡片結尾加入研究合作、實習與開發專案的聯絡 CTA，直接導向既有 Contact 區塊。
- 延續既有手機導覽與 CSS 響應式配置，新增網站品質檢查。

## v1.8.18 — 2026-11-11

海軍軍官學校任職資訊修正：研究助理同時兼任專案管理（PM）。

- 中文與英文首頁的研究／工作經歷同步標示海軍官校「研究助理兼 PM」身分。
- 雙語履歷同步更新職稱、研究與專案經歷標題，以及簡短自我介紹，保留 LSTM 研究背景。
- 未新增無法驗證的管理人數、預算、任期或量化成果。
- 增加首頁和履歷的雙語職稱檢查，沿用既有網頁及 PDF 產生流程。

## v1.8.17 — 2026-11-11

首頁作品卡片的試用入口更明確：能直接操作的作品標示「可直接體驗」，加上不需猜測的第一步操作提示。

- 楚河棋局：說明先玩單機或建立房間邀朋友對局。
- 活動報到 Demo：引導選虛構 QR token 並模擬掃描，保留與正式個資隔離的資訊。
- Neon Arena：說明分享六位數房碼邀朋友測試，並註明無現金功能。
- 商業 CMS：用「查看正式網站」區分公開瀏覽與不開放的管理後台。
- 中英文共用 data/projects.json 及既有卡片渲染器，未提供公開操作入口的專案不出現試用提示；新增相應網站檢查，不增加外部套件。

## v1.8.16 — 2026-11-11

研究助理經歷的公開資訊精簡與單位描述修正。

- 移除網站中英文首頁及公開履歷原始檔中的研究指導者姓名，僅保留國立臺灣大學研究助理身份與文獻回顧、海洋地圖重現的實際工作內容。
- 修正先前誤寫為工程科學及海洋工程學系的所屬研究領域敘述，避免將研究協作誤認為正式系所聘任。
- 同步調整網站品質檢查，並清理現行版本紀錄中不必要的姓名資訊；不新增相依套件。

## v1.8.15 — 2026-11-11

新增國立臺灣大學研究助理經歷，並在網站首頁呈現研究與工作經驗。

- 中英文履歷加入國立臺灣大學研究助理工作：協助文獻回顧與海洋地圖重現；摘要同步更新。
- 中英文首頁於得獎事蹟與作品之間新增「研究與工作經歷」區塊，整理臺大、海軍官校、成大水利系與教發中心共四段研究助理經歷；更新導覽連結及章節編號。
- 不推定任職日期、薪資、論文署名或研究成果；沿用原始靜態網站與雙頁 CV PDF 建置流程，補上內容完整性檢查。

## v1.8.14 — 2026-11-11

首頁定位與成果證據調整：用實際工作的背景取代籠統口號，並區分功能規格與可驗證成果。

- 中英文首頁首屏直接說明成大水利及海洋工程背景、研究助理資料處理經驗、教發中心實際使用的加班管理系統和商業網站上線經驗；同步更新 SEO 描述。
- 浮標、活動報到、商業 CMS、楚河棋局共八份中英文 Case Study：移除以功能數量冒充成果的數字卡片，改列實際交付、個人負責範圍、公開證據和缺少的實測指標。
- 浮標分析保留對 LSTM 資料洩漏與獨立測試不足的說明，不編造 RMSE、MAE、使用人數或省下的工時。
- 同步更新楚河棋局卡片描述中的伺服器判定、WebSocket、D1 與自動化測試，不增加框架、依賴或個資公開面。

## v1.8.13 — 2026-11-11

Case Study 實證內容更新：補齊實作難題、測試證據、個人負責範圍與已知限制，不新增沒有來源的成效數字。

- 楚河棋局：依目前公開程式碼更新伺服器權威棋規、Durable Object / WebSocket 與 D1 架構，附上單元、多人 E2E 和瀏覽器測試流程；移除過時的「未來才要做測試／伺服器判定」說法。
- 浮標分析：公開 LSTM 評估指標和資料洩漏、缺乏獨立 final test set 的限制，不宣稱未驗證的預測準確率。
- 加班管理系統：列出四項公開快照回歸檢查及既有 CI 執行連結，分清程式碼檢查與正式環境負載測試。
- 活動報到系統：補充現場報到、臨時報名與座位異動的後端處理範圍，沒有把 Demo 虛構資料當成真實活動規模。
- 中英文共八份 Case Study 同步；保留正式資料隱私，不新增相依套件、無根據 KPI 或公開 Email。

## v1.8.12 — 2026-11-02

雙語履歷新增三段經本人確認的研究助理經歷，與實務開發專案明確區分。

- 新增海軍軍官學校研究助理（LSTM 研究）、成大水利及海洋工程學系研究助理（水庫水文資料清洗與彙整）、成大教學發展中心研究助理（網站架設）。
- 研究助理經歷放在開發專案之前；中英文摘要同步更新，保留原有競賽、技術認證與專案連結。
- 不補寫未經確認的任職期間、研究成果、聘任方式或薪資，沿用 A4 雙語履歷版型。

## v1.8.11 — 2026-11-02

雙語履歷將已投入實際使用的三項開發工作獨立歸類為實務開發經歷，與個人技術專案區分。

- 將台綜大教師研習營報到後端、成大教發中心加班管理系統及大倉代領商業網站 CMS 移至「實務開發經歷 / Relevant Development Experience」。
- 浮標資料分析及其他作品保留在個人技術專案區，中英文同步調整自我介紹。
- 不推定正式雇傭關係、職稱、報酬或未知的任職日期；保留原有實際使用說明、履歷連結、技術認證與雙頁結構。

## v1.8.10 — 2026-11-01

雙語履歷補上六項既有技術認證，保留原本的中英文各一頁設計。

- 英文與中文履歷側欄新增 Technical Certifications／技術認證，使用 `data/timeline.json` 已列出的六項名稱。
- 不自行添加未確認的取得日期、證書編號或驗證連結；專案、競賽及聯絡資訊保持不變。

## v1.8.9 — 2026-11-01

Contact 文案調整：將中文首頁聯絡區塊改為更自然的實習與合作邀請。

- 標題改為「有實習或合作機會，歡迎聊聊。」並簡化 GitHub 聯絡方式與中英文履歷的說明。
- 僅修改既有中文首頁文字；英文版、聯絡連結、網站功能及部署流程維持不變。

## v1.8.8 — 2026-10-31

Subtle Motion：在首頁、作品卡片和手機互動加入克制的動畫與滑鼠回饋。

- 首頁姓名、介紹、操作按鈕與原始個人照片以輕微位移和淡入依序出現；不更動照片尺寸、裁切與內容。
- 桌面滑鼠移到作品卡片時，顯示跟隨游標的淡紫色柔光；維持原本游標，且不擋住任何按鈕與連結。
- 手機選單開啟、精選事蹟展開時加入短暫的淡入動畫；按鈕按下有輕微縮放回饋。
- 滑鼠特效只在支援 hover 與精確指標的裝置啟用，所有動態效果尊重 prefers-reduced-motion；無新增依賴、圖片或大型特效腳本。
- 保留中英文內容、Mobile Experience 2.0、所有 Case Study、SEO、安全規則與原本 A4 履歷。

## v1.8.7 — 2026-10-31

Mobile Experience 2.0：手機和平板版排版調整，讓訪客更快看見照片、事蹟與作品。

- 620px 以下首頁改為姓名與完整直式個人照並排，照片仍保留原始比例，不裁切頭頂；縮短 Hero 留白，兩個主要按鈕並排。
- 621–900px 平板版保留兩欄 Hero，避免先讀完介紹才看到一整張大照片。
- 手機／平板首頁先展示六筆精選事蹟，透過原生 HTML details 展開其餘紀錄；桌面版仍完整顯示全部 27 筆。
- 縮小手機作品卡的空白與字級，產品介面縮圖優先完整呈現；調整 Case Study 的標題、圖片、技術資料卡片和段落間距。
- 手機導覽選單的 JavaScript resize 判斷與 CSS 900px 斷點一致，品質檢查新增事蹟清單與收合控制的完整性驗證。
- 保留中英文內容、既有網站架構及 A4 履歷 PDF，不新增依賴套件或額外 JavaScript 功能。

## v1.8.6 — 2026-10-31

雙語履歷更新：將實際使用中的專案放在履歷前面，並移除不自然的自我行銷文案。

- 中英文履歷維持各一頁，簡介改成自然的第一人稱描述；核心工具依目前作品調整。
- 代表專案以成大主辦 2026 台綜大教師研習營報到後端、成大教發中心加班管理系統、大倉代領股東紀念品網站與 CMS、浮標資料分析工具為主，清楚寫出本人負責的部分。
- 象棋、Neon Arena 與 AI 影片自動化保留可點擊的其他作品連結；四個代表專案標題可直接前往 Case Study。
- NODASS 仍使用既有獲獎紀錄，不把後續浮標專案冒充成 2025 年的原始參賽作品。
- 刪除履歷內「Proof over claims」與不必要的 KPI 卡片，改成簡潔的專案清單，不增加依賴套件與部署複雜度。

## v1.8.5 — 2026-10-31

浮標分析專案競賽背景：將 2025 NODASS 海洋大數據競賽得獎經驗補進浮標分析作品的中英文介紹。

- 首頁作品卡及 Case Study 說明這是延續 2025 NODASS 經驗的後續分析實作，並以自然語氣介紹浮標資料、LSTM 預測和風險提醒。
- 同步更新中英文 Case Study SEO／社群分享描述，讓作品背景一致。
- 2025 年官方競賽區分「特優」與「優選」，既有獲獎經歷為特優；不把 2026 年整理的浮標分析 GitHub 專案直接誤標成當年「優選」作品。
- 未變更任何功能、依賴套件、網站樣式或安全規則。

## v1.8.4 — 2026-10-31

Case Study 文案整理：七個作品的中英文介紹改為比較自然、好讀的文字，不再像制式 AI 專案報告。

- 重寫七個專案、共十四頁的介紹、段落標題、功能說明與圖片文字。先說明作品實際用途，再用日常語言描述功能、做法和遇到的問題。
- 移除每篇自動插入的「00 / Project framing」以及 Problem / Decision / Evidence / Next 四卡模板，並清掉不再使用的 JSON 資料、renderer 程式與 CSS。
- 移除 Case Study 各段落的報告式編號，保留必要的技術資料、介面截圖、實際使用背景與專案連結。
- 保留成大活動報到及加班管理的實際使用資訊、公開 Demo 與正式資料的隔離；AI 影片自動化仍明確註明品質檢查尚未接進發布流程。
- 未增加套件、框架或外部服務；既有建置、SEO、CSP、無障礙與版本驗證機制保留。

## v1.8.3 — 2026-10-31

Event check-in project context：補充活動報到系統的實際使用場合與個人負責範圍。

- 中英文作品卡說明此系統在成功大學主辦的 2026 臺灣綜合大學系統新進教師專業知能研習營實際使用。
- 專案詳細頁補上成大主辦背景，並將職責明確寫為報到系統後端開發，不再以「全端工具開發」概括。
- 同步更新 Case Study SEO 與分享摘要；既有官方活動來源、隱私安全公開 Demo、現場功能及技術內容不變。
- 只更動專案介紹與版本紀錄，不加入依賴套件或改動網站執行邏輯。

## v1.8.2 — 2026-10-31

Section 03 copy refresh：把首頁「Capabilities」從制式的能力宣示改成實際做過的事情。

- 中英文 03 區標題改為 WHAT I DO，拿掉 Data → Decision、Product → Production 等套版式標語。
- 三項內容直接描述資料分析、網站與系統、自動化工具的實際經驗，並以現有作品為例，減少技術名詞堆疊。
- 僅修改首頁中英文文字，不變更既有元件、功能、相依套件或安全規則。

## v1.8.1 — 2026-10-31

Homepage personal introduction and portrait fix：將首頁 AI 式口號改為自然的第一人稱自我介紹，右側照片改用完整直式原圖。

- 中英文首頁 Hero 改以個人姓名、興趣與實際專案類型介紹，不再堆砌抽象技術口號。
- 移除右側重複的 POSITIONING 卡片文案與多餘裝飾，改成簡潔的直式個人照。
- 修復原先 320×320 方形圖片已切到頭頂的問題，改用完整 428×592 WebP 人像，保留頭頂留白並減少檔案大小。
- 在網站品質檢查加入人像尺寸驗證，防止未來再將裁切照片當成原始直式圖片部署。
- 保留所有現有作品、成果、履歷連結、SEO、CSP 與無障礙規則，不新增相依套件。

## v1.8.0 — 2026-10-27

Sharegift-inspired Visual Redesign：重做 Portfolio 的整體視覺系統，參考 sharegift.tw 清楚的商業網站資訊層級與卡片節奏，但改用 Yu 自己的藍紫／青綠配色與工程作品內容。

- 全站由深色工程 Dashboard 風格改為淺色產品網站：白色卡片、柔和背景、清楚 CTA、較大的留白與一致圓角層級。
- Hero、Achievements、Selected Work、Capabilities、Contact、Case Study 與 Changelog 共用同一套新版視覺語言；中英文內容與既有資訊架構不變。
- 首頁個人照恢復原始 428×592 直式構圖，放大照片框並完整顯示，不再用 1:1 cover 裁切頭部。
- Portfolio 頁面固定 light theme；兩個 privacy-safe Demo 保留各自深色產品介面，CI 只對正式 Portfolio 頁面驗證 light theme。
- 更新 favicon、PWA theme color 與 OG social image，使品牌資產與新版配色一致。
- 不新增 framework、JavaScript、第三方字型或 runtime dependency；CSP、SEO、privacy、accessibility、reduced-motion、build manifest、Release identity 與 deployment smoke check 全部保留。

## v1.7.18 — 2026-09-14

Lean CI Checks：精簡網站品質流程，保留正式建置完整性檢查與部署後版本驗證。

- 移除 PR 與部署流程重複執行的 HTML 驗證及 Lighthouse CI，縮短 CI 時間並減少效能分數波動造成的阻擋。
- PR 保留 allowlisted build 與 `check_site.py`；正式部署仍執行相同檢查，並確認線上版本與 Git commit。
- 保留 VERSION / CHANGELOG 與不可變 Release tag 檢查，確保正式版本紀錄正確。

## v1.7.17 — 2026-09-13

AI Media Dashboard Evidence Patch：校正公開 Dashboard 與 Portfolio 預覽中的示範資料與平台名稱，讓介面只呈現 `autovideos` repository 可核對的能力邊界。

- 四條內容線改為實際的 `tech` / `consumer_money` / `cybersecurity` / `science_future` topic profiles。
- 發布介面改為 publisher registry 目前支援的 YouTube / Instagram Reels / Facebook Reels，移除未支援的 TikTok。
- 移除節省工時、production 成功率與其他缺乏固定 evidence 的成效數字；任務列與狀態數值皆明確標示為 synthetic Demo。
- Dashboard 與 `ai-media-pipeline.svg` 預覽同步呈現 `pending_upload.json` recovery、job / publish status、Email / Telegram 通知與 LLM → local scoring fallback。
- 不新增 dependency、framework、backend 或 network call；沿用 v1.7.15 的原生靜態 Demo 與既有 CSP / CI。

## v1.7.16 — 2026-09-13

Resume-oriented AI Media Summary：將首頁 Reliable AI Media Automation Pipeline 的專案介紹由功能與技術名詞清單，改成更適合履歷快速閱讀的成果導向敘述。

- 中文介紹改為聚焦「選題、內容生成、發布、任務追蹤」與「降低重複人工操作、提升多主題／多平台管理效率」。
- 英文介紹同步改寫，避免中英文首頁資訊落差。
- 僅更新 `data/projects.json` 的 card description；技術細節仍保留於 Case Study、tags 與公開 repository，不新增元件、dependency 或執行邏輯。

## v1.7.15 — 2026-09-13

AI Media Operations Dashboard：將 Reliable AI Media Automation Pipeline 從純架構圖提升為可操作的隱私安全公開 Dashboard，並同步讓首頁預覽圖改成接近實際操作介面的深色工程監控風格。

- 新增 `demos/ai-media-pipeline/`，以原生 HTML / CSS / JavaScript 實作總覽、內容管線、四條內容線、任務紀錄、待上傳恢復、平台發布狀態、日報與通知。
- Demo 支援側欄導覽、暫停／恢復管線、手動觸發示範任務與待上傳恢復操作；全部資料皆為虛構內容，不讀取 `autovideos` production 狀態、帳號、token 或平台憑證。
- `assets/projects/ai-media-pipeline.svg` 改為與新 Dashboard 相同視覺語言，沿用既有 `svg_render` media pipeline 與 `ai-media-pipeline.webp` / PNG 公開路徑，不新增 screenshot framework。
- `scripts/build_site.sh` 只在既有 privacy-reviewed allowlist 加入 `demos/ai-media-pipeline`；不新增 dependency、前端框架、外部 CDN 或 runtime network request。
- 正式內容生成與發布仍由 `yoya9933/autovideos` / MoneyPrinterTurbo orchestration 負責；Portfolio Demo 僅作產品介面與可靠性流程展示。

## v1.7.14 — 2026-09-13

Overtime Preview UI Fix：將加班管理與行政彙整系統的首頁／Case Study 預覽從抽象架構圖改為依實際系統版面重製的隱私安全 UI，讓作品縮圖更接近真正投入使用的產品。

- 沿用既有 `svg_render` media pipeline，只替換 `assets/projects/overtime-management.svg`，不新增 screenshot 工具、JavaScript 或 dependency。
- 預覽版面依原系統 `overtime-demo/src/App.jsx` 與 `styles.css` 的實際結構重製：深色側邊導覽、加班申請三步驟、日期／時段、事由、工時影響與送出操作。
- 預覽只使用測試管理者、示範日期與虛構加班事由，不包含教發中心人員姓名、Email、正式資料庫內容、production 帳號或營運入口。
- build 仍輸出原有 `overtime-management.webp` / PNG 路徑，因此首頁、OG 圖與 Case Study 不需要新增另一套媒體 wiring。

## v1.7.13 — 2026-09-13

Capability Focus：移除中文首頁重複且偏抽象的 WHAT I BUILD 區塊，將能力描述收斂成一個更具體的端到端交付區塊。

- 將「WHAT I BUILD」與「SKILLS」重複資訊合併為單一 `CAPABILITIES` 區塊。
- 三個能力主軸改為 `Data → Decision`、`Product → Production`、`Automation → Operations`，直接說明可完成的工作流程與對應技術。
- 中文與英文首頁同步使用相同資訊架構，導覽文字改為「能力 / Capabilities」，後續 Contact 編號同步前移。
- 不新增元件、JavaScript、dependency 或新的資料層；沿用既有 skill-group 版型。

## v1.7.12 — 2026-09-12

Unified Project Grid：將 Reliable AI Media Automation Pipeline 從獨立的 Additional System 區塊收回 Selected Work，讓它和其他作品使用同一套卡片、排序與導覽邏輯。

- Selected Work 由 6 個擴充為 7 個專案；AI Media Automation Pipeline 改為第 7 個一般作品，不再使用整頁寬的特殊展示區塊。
- 移除 `additional_title` / `additional_heading`、additional renderer、`#additional-work` 導覽與 placeholder，以及不再使用的 `secondary-project` CSS。
- 中英文首頁、README、首頁 JSON-LD 與 CI 驗證都改由同一份 Selected Work 清單驅動。
- 保留加班管理系統與股東紀念品 CMS 的最新實際使用證據；AI Media Automation 的 Case Study、架構圖、GitHub 與能力邊界也維持不變。
- 不新增 JavaScript、dependency 或額外 layout abstraction。

## v1.7.11 — 2026-09-12

Overtime Operations Case Study：將加班管理與行政彙整系統加入第六個 Selected Work，補上實際校內使用證據與雙語 Case Study。

- 首頁 Selected Work 由五個擴充為六個，新增「加班管理與行政彙整系統 / Overtime Operations System」。
- 明確標示系統目前由國立成功大學教務處教學發展中心實際使用，並區分「實際內部使用」與「成大官方加班系統／校方背書」兩種不同主張。
- 新增中英文 Case Study，整理加班申請、主管審核、角色權限、D1 persistence、時段與重複申請後端驗證等已完成範圍。
- Production 帳號、資料庫、正式人員資料與營運入口不公開；作品頁只連隱私清理後的公開 source snapshot。
- 使用既有 `svg_render` media pipeline 產生首頁與 OG 預覽圖，不新增 JavaScript、第三方服務或 build dependency。

## v1.7.10 — 2026-09-12

Shareholder CMS Production Evidence：將股東紀念品 CMS 從一般商業網站描述更新為大倉代領實際營運中的業界系統，讓首頁與 Case Study 明確反映真實使用狀態。

- `data/projects.json` 將第四個 Selected Work 標示為 `IN PRODUCTION`，首頁中英文同步顯示「業界使用中 · 大倉代領」。
- Case Study Status / Evidence 明確標示 `sharegift.tw` 由大倉代領實際營運，同時保留 repository 可核對的 CMS、Auth、Database、Storage 與 CI/CD 技術範圍。
- 不新增資料層、元件、dependency 或一次性 render patch；沿用現有 project manifest、renderer 與公開網站擷取流程。

## v1.7.9 — 2026-09-12

Chess Product Image Layout Fix：修正楚河棋局 Case Study 主視覺在產品展示框內因固定高度與 `object-fit: cover` 被左右裁切，導致「楚河棋局」文字與畫面內容超出可視範圍。

- 保留既有 product window、品牌主視覺與 build-time intrinsic dimensions，不重新製圖、不新增 JavaScript 或 dependency。
- `.case-shot--product img` 改為依原始比例完整顯示，使用 `height: auto` 與 `object-fit: contain`，桌面與手機都不再強制固定高度裁切。
- Buoy runtime 仍保留刻意的固定 viewport crop；只移除 Chess product 不必要的裁切規則。

## v1.7.8 — 2026-09-12

Case Study Screenshot Layout Fix：修正 Event Check-in Case Study 的公開 Demo 截圖在桌面窄欄位被固定 intrinsic height 與 `object-fit: cover` 橫向裁切的問題。

- 沿用既有 Case Study 圖片與 build-time intrinsic `width` / `height`，不重新截圖、不新增 JavaScript 或 dependency。
- 共用 `.case-shot img` 明確使用 `height: auto`，讓一般 Case Study 截圖維持原始比例並完整顯示左右內容。
- Buoy runtime 與 Chess product 既有專用 showcase 仍保留各自明確的固定高度與裁切規則，不受這次 generic 修正影響。

## v1.7.7 — 2026-09-12

EventOps Evidence & CV Cleanup：補上活動報到系統實際投入 2026 臺灣綜合大學系統新進教師專業知能研習營的使用證據，並同步更新中英履歷與精簡 CV build。

- Event Check-in Case Study 明確限定本人負責後端實作，補上 2026-08-28 成大活動的官方公開來源，正式 repository / database 仍維持 private，公開 Demo 僅使用虛構資料。
- 中英雙語履歷以 Event Check-in 實際活動後端取代已退役的 NCKU Return OS，並將中文 alias 統一為 `Yu`。
- `assets/Yu_CV_source.html` 直接保存最終正確內容，不再由 build-time regex 替換專案。
- CV QR 改用瀏覽器原生相對路徑解析 `/tmp/portfolio-qr.png`；刪除兩份內嵌 base64 與 `scripts/prepare_cv_html.py`。
- `scripts/build_site.sh` 成為網站驗證單一入口，GitHub Actions 不再重複執行同一批 checker；CSP、privacy、accessibility、Lighthouse、artifact integrity、release identity 與 production smoke test 全部保留。

## v1.7.6 — 2026-09-11

Profile Crop Fix：重新裁切首頁 Hero 個人照，保留頭頂上方留白，避免圓角方框切到頭髮。

- 直接替換既有 `assets/profile.jpg`，不增加 CSS hack、JavaScript、圖片 loader 或 dependency。
- 維持 320×320 本地 JPEG、既有 CSP 與圖片品質驗證。
- 這次修正的是圖片內容裁切，不再靠移動整個頭像區塊處理。

## v1.7.5 — 2026-09-11

Profile Position Patch：將首頁 Hero 的大頭照區塊往下移，改善照片在右側卡片內過度靠上的視覺重心。

- 沿用既有 `assets/profile.jpg`、HTML 與圖片品質，不重新裁切或壓縮照片。
- 直接在既有 CSS 加上最小的 `margin-top` 位移，不新增 JavaScript、dependency 或圖片處理流程。
- CSP、accessibility、Lighthouse 與既有圖片驗證維持不變。

## v1.7.4 — 2026-09-11

Brand Rename：將 Portfolio 對外品牌名稱統一改為 `Yu`，包含網站、SEO、Case Study、Contact、Release 文案與雙語履歷。

- 所有對外顯示的舊品牌名稱已改為 `Yu`，中英文頁面與 metadata 同步。
- 履歷 alias 改為 `Yu`，CV source / build output 改名為 `Yu_CV`，網站下載連結同步更新。
- GitHub 帳號 `yoya9933` 與正式網域 `yoya9933.page` 保持不變，因為它們是實際可用的技術識別與 URL。
- 不新增 dependency、redirect layer 或 alias abstraction；直接修改既有 source 與 build 路徑。

## v1.7.3 — 2026-09-11

Profile Image Quality Hotfix：改用原始上傳照片重新輸出高品質本地 JPEG，移除上一版救援縮圖造成的明顯模糊。

- `assets/profile.jpg` 直接由原始 428×592 照片重新輸出為高品質 JPEG，沿用既有圖片路徑、HTML、CSS 與 CSP。
- 不新增圖片 loader、第三方服務、AI 放大流程或 dependency；瀏覽器仍直接顯示既有本地靜態資產。
- 沿用 v1.7.2 的 JPEG 結構與最小尺寸 CI gate，避免損壞或尺寸不足的頭像再次通過部署。

## v1.7.2 — 2026-09-11

Visual Hotfix：修復正式站實際截圖暴露的首頁頭像破圖與 AI Media Automation 流程圖裁切問題，並補上最小必要的回歸檢查。

- 將損壞的 `assets/profile.jpg` 重新編碼為可正常解碼的本地 JPEG，沿用既有圖片路徑、HTML 與 CSP，不重新引入第三方頭像依賴。
- Additional System 的預覽圖片由 `object-fit: cover` 改為 `contain` 並置中，讓 AI Media Automation 的完整流程圖在桌面與手機版都不再被左右裁切。
- `check_performance.py` 新增 JPEG 結構與尺寸檢查，CI 會拒絕缺少 SOI / EOI、無有效 SOF 尺寸或過小的 Hero 頭像，避免「檔案存在但瀏覽器無法顯示」再次通過部署。
- 不新增套件、圖片 loader 或額外 render layer；修正仍沿用既有 build pipeline、local asset 與 performance gate。

## v1.7.1 — 2026-09-11

Portfolio Polish & Ponytail Cleanup：更新首頁個人照片與資訊順序，同時移除 dark-only 網站已不需要的 theme patch、legacy CSS 與第三方頭像 runtime 依賴。

- 首頁中英文改用 repository 內的 `assets/profile.jpg`，移除 GitHub avatar runtime request；CSP `img-src` 收緊為僅 `'self'`。
- 將「事蹟 / Achievements」移到 Selected Work 前方，並同步調整導覽與 section 編號。
- 移除 Hero 的 `$ build → test → improve_` 裝飾與對應 dead CSS。
- Contact、404、Buoy / Chess / Neon Arena 等 source HTML 直接固定 dark theme 與 theme-color，不再由 build-time regex 修補。
- `enhance_site.py` 刪除 theme runtime patch，只保留 SEO、accessibility、安全連結與 intrinsic image dimensions 等有價值的 build hardening。
- `p1.css` 刪除 legacy light-theme、theme-toggle` 與 `has-four-selected` 規則；專案版面由既有 `.project-card.featured` 自然支援五張卡。
- 首頁由 `render_projects.py` / `data/projects.json` 直接產生專案內容，刪除 source 中失去意義的重複卡片 markup。
- CSP、privacy、Lighthouse、artifact integrity、release identity、production smoke test 與 menu accessibility checks 全部保留。

## v1.7.0 — 2026-09-10

Achievements：把既有首頁成果區擴充成完整的個人重要事蹟，保留公開可核對來源，同時納入競賽、學業表現、技術認證與自行車挑戰紀錄。

- 中文首頁將「成果」改為「事蹟」，完整列出競賽與挑戰、學業與校內表現、技術認證三類紀錄。
- 英文首頁同步提供相同內容，避免中英文履歷資訊落差。
- 保留 NODASS、高通台灣 AI 黑客松、臺灣海洋國際青年論壇既有公開證據連結；其他項目明確以個人紀錄列示，不假裝已有第三方驗證。
- 沿用既有 timeline / heading / reveal 元件，不新增資料層、JavaScript 或第三方依賴。

## v1.6.5 — 2026-09-03

Ponytail Cleanup II：繼續依照 YAGNI / reuse-first 原則，刪除只修單一硬編碼問題的腳本、重複 checker 與未引用資產，讓既有 build / validation 流程承擔同一份責任。

- 修正中文 Contact 原始頁面的英文版連結後，刪除只做兩個字串 replacement 的 `fix_locale_links.py`。
- 將 P2 SEO / accessibility 與 robots 驗證收進既有 `check_site.py`，刪除 `check_p2.py` 與 `check_robots.py`，保留原本必要的 SEO、noopener/noreferrer、skip-link、structured data 與 robots 檢查。
- 刪除根目錄 `sitemap.xml` 重複來源；正式 sitemap 只由 `render_projects.py` 依 manifest 產生。
- 刪除未被 build 或公開頁面引用的 `buoy-ui.svg`、`buoy-source.svg`、`chess-source.svg`。
- README / manifest 文件同步目前五個 Selected Work 與實際 lean build 流程。
- CSP、privacy、Lighthouse、artifact integrity、release identity 與 production smoke test 全部保留。

## v1.6.4 — 2026-09-03

Ponytail Cleanup：依照 DietrichGebert/ponytail 的 YAGNI / reuse-first 規則，移除已被既有 build 流程覆蓋的補丁層與重複部署資產，不改變公開網站功能。

- 刪除 `enhance_runtime.py`，把真正必要的 dark-mode / theme-color / GitHub avatar hardening收進既有 `enhance_site.py`。
- 專案 WebP 只發布一份，不再同時保留 `assets/projects/*.webp` 與 `assets/projects/snapshots/*.webp` 兩份相同 deployment artifact。
- 移除已停用的 `avatar-fallback.svg` 與對應 build/checker wiring；GitHub 頭像的 privacy/performance 檢查仍保留。
- 移除 `has-four-selected` renderer flag 與五卡片特例 CSS，直接使用既有 `.project-card.featured` 版面規則。
- Light theme toggle 仍由 generic hardening 從舊 source 移除，但不再需要獨立 runtime patch stage。
- 保留 CSP、SEO、accessibility、privacy、Lighthouse、artifact integrity 與 release identity checks。

## v1.6.3 — 2026-09-02

CSP Security Hardening：盤點正式站瀏覽器實際載入的外部資源，並用最小權限 Content Security Policy 限制未列入來源的 script、style、image、network、frame 與 media 載入。

- 確認 Runtime 沒有外部 web font、CDN JavaScript / CSS、fetch / XHR / SSE / WebSocket、iframe、影音或 worker；相關 CSP directive 預設直接封鎖。
- Hero GitHub 頭像是目前唯一第三方 Runtime resource，`img-src` 僅額外允許 `https://github.com` 與可能的 avatar redirect `https://avatars.githubusercontent.com`。
- 新增 `apply_csp.py`，在所有發布 HTML 的 `<head>` 前段自動加入 CSP meta；本機 CSS / JS / 圖片 / manifest 維持 `'self'`。
- Inline JSON-LD 不使用 `'unsafe-inline'`，而是在每個最終頁面依實際內容產生 SHA-256 allowlist；同時封鎖 inline event handler、inline style attribute 與 `'unsafe-eval'`。
- `connect-src 'none'`、`frame-src 'none'`、`media-src 'none'`、`worker-src 'none'`、`object-src 'none'`，並啟用 `upgrade-insecure-requests`。
- 新增 `check_csp.py` build gate：未來若新增外部 script / stylesheet / image host、CSS import/url 或 JavaScript network API，CI 會要求先明確更新 CSP，而不是默默放寬 `default-src`。
- 新增 `docs/CSP.md`，記錄 Runtime 資源清單、Build-time-only 外站擷取、實際 CSP 規則與部署後 Console 手動驗證方式。
- GitHub Pages 目前使用 CSP meta，因此 `frame-ancestors` 無法由 meta 強制；若未來改由可設定 response headers 的 edge/proxy 提供服務，應在 HTTP CSP header 補上 `frame-ancestors 'none'`。

## v1.6.2 — 2026-08-31

Chess Product UI Patch：重新整理楚河棋局 Case Study 的產品主視覺，讓大型木質棋盤圖片更自然地融入深色 Portfolio 版面。

- 中英文 Chess Case Study 的 Product 區塊改為專用 product-window showcase，不再把大型主視覺直接浮在內容欄。
- 保留原本木質棋盤與品牌畫面，但加入深色產品框、title bar 與較克制的說明層級，和前面的 Metrics / Architecture / Engineering 區塊保持一致。
- 桌面版限制圖片展示高度與比例，避免主視覺壓過工程內容；手機版使用更短的 viewport，降低長頁面負擔。
- 新增 `LIVE PRODUCT · MULTIPLAYER WEB` 標籤與補充說明，明確把視覺展示和多人同步、重連、持久化等工程成果區分開來。
- 沿用 v1.6.1 的 showcase 語言，使 Buoy Runtime 與 Chess Product 在不同內容類型下仍共享一致的 Portfolio 視覺系統。

## v1.6.1 — 2026-08-31

Buoy Runtime UI Patch：重新整理浮標 Case Study 的實際 Streamlit 執行畫面，讓大面積白底截圖與深色 Portfolio 視覺更協調。

- 中英文 Buoy Case Study 的 Runtime UI 改為專用 product-window showcase，不再直接把白底截圖鋪滿內容欄。
- 截圖加入深色框架、runtime title bar 與更克制的說明層級，和 Metrics / Architecture 區塊維持一致的視覺語言。
- 桌面版限制 runtime capture 的展示高度並聚焦畫面頂部實際功能區，減少無內容白色區域的視覺重量。
- 手機版使用較短的 capture viewport 與更緊湊的 frame spacing，避免 Case Study 被單張截圖拉得過長。
- 保留原始 Streamlit runtime 截圖與其可驗證來源，不以重新設計的 mockup 取代實際產品畫面。

## v1.6.0 — 2026-08-31

Neon Arena Case Study：將即時多人德州撲克正式加入第五個 Selected Work，補上雙語案例、公開 Demo、媒體擷取與作品清單整合。

- 首頁 Selected Work 由四個擴充為五個，新增 `Neon Arena｜即時多人德州撲克`。
- 新增中英文 Neon Arena Case Study，聚焦 2–6 人即時多人、伺服器權威狀態、私牌隔離、18 秒回合、斷線重連與主池／邊池結算。
- Neon Arena 使用 Cloudflare Workers、Durable Objects、Hibernation WebSocket 與 SQLite 的多人架構；Portfolio 明確標示目前仍是朋友局測試版。
- 首頁與 Case Study 只連公開 Live Demo；原始 repository 為 private，因此不顯示 GitHub CTA，也不在公開網站暴露 private repository 名稱。
- 建置優先擷取公開 Neon Arena Demo 作為作品預覽，若外站暫時無法擷取則回退至 Portfolio repository 內已審核的霓虹牌桌 SVG。
- Demo 明確標示全部籌碼皆為虛擬數字，沒有付費、儲值或兌現；未把 commit/reveal、正式帳號或跨裝置身分恢復等未完成功能寫成既有能力。
- 五張 Selected Work 在桌面維持一張 lead card 加四張 2×2 卡片的平衡版面，並同步進首頁 JSON-LD、sitemap 與 CI manifest 驗證。

## v1.5.1 — 2026-08-29

Hero Avatar Patch：依照網站視覺偏好，將首頁右側的 `Y` 品牌 placeholder 恢復成原本 GitHub 帳號頭像。

- 首頁中英文 Hero 重新使用 `https://github.com/yoya9933.png` 作為頭像來源。
- `enhance_runtime.py` 不再把 GitHub 頭像強制替換成 `/assets/avatar-fallback.svg`。
- GitHub 頭像保留固定尺寸、async decoding 與 `no-referrer`，避免影響版面穩定性。
- Performance gate 改為驗證 GitHub 頭像存在，並防止 `Y` placeholder 再次成為首頁 Hero 主圖。

## v1.5.0 — 2026-08-29

Release / Observability 2.0：讓版本、部署產物與正式站狀態可以互相核對，並在發布後自動確認 production 已切到正確 commit。

- 正式 Release 改為 immutable version identity：若既有 Git tag 已鎖定其他 commit，同版本的新部署會直接失敗並要求升版。
- `/version.json` 新增 GitHub Actions workflow、run ID、run number、ref 與 workflow run URL，部署問題可直接追到來源執行紀錄。
- 新增 `/build-manifest.json`，列出部署檔案數量、大小與 SHA-256；CI 會重新計算並驗證 artifact 完整性。
- 新增 observability build gate，確認版本、commit、workflow metadata 與 build manifest 一致。
- GitHub Pages 部署完成後執行 production smoke test，驗證正式站 `/version.json`、`/build-manifest.json` 與核心頁面都已切到同一個版本與 commit。
- 股東紀念品 CMS 首頁卡片恢復使用 `sharegift.tw` 公開首頁快照；若公開站暫時無法擷取，會自動使用已審核的架構圖 fallback，且不存取登入後台。

## v1.4.0 — 2026-08-29

Performance & Quality：把圖片尺寸、第三方依賴、鍵盤操作與 Lighthouse 品質門檻納入可驗證的 build invariants。

- 專案圖片在 build 時從實際 PNG 產物取得 intrinsic width / height，避免以固定 1200×720 猜測尺寸造成 layout shift。
- Hero avatar 改為本地 `Yu` 品牌 SVG，不再在頁面載入 GitHub avatar，減少第三方 waterfall 與隱私依賴。
- 新增全站 `:focus-visible` 鍵盤 focus 樣式與 `prefers-reduced-motion` 降低動態效果規則。
- 新增 `check_performance.py`，驗證專案圖片尺寸、async decoding、本地 avatar 與 accessibility CSS 不會在後續 build 遺失。
- Lighthouse 仍採 3 次 median，但門檻提升為 Performance ≥ 75、Accessibility ≥ 95、Best Practices ≥ 90、SEO ≥ 95。

## v1.3.0 — 2026-08-29

Case Study 2.0：把作品頁從功能清單提升成可快速判讀的工程案例，同時保留可驗證證據與已知限制。

- 每篇中英文 Case Study 新增 Role / Scope / Status / Stack / Year，讓閱讀者快速理解實際工作範圍。
- 新增 Problem / Decision / Evidence / Next 標準化工程脈絡區，說明問題、技術判斷、可核對證據與下一步。
- Case Study framing 全部由 `data/projects.json` 驅動，中英文共用同一份專案事實來源。
- EventOps 明確保留公開 Demo 只有虛構資料的隱私邊界；AI Media Pipeline 明確標示 quality threshold 尚未被主流程強制為 publish blocker。
- 新增 `check_case_studies.py` build gate，避免後續更新遺漏標準欄位或把未完成能力寫成既有功能。

## v1.2.0 — 2026-08-29

Portfolio Architecture 2.0：把作品的公開資料、首頁 section、Case visual 與 media build plan 收斂到同一份 manifest。

- `data/projects.json` 新增中英文首頁標題、Additional System 文案與各專案 media build plan。
- `render_projects.py` 改為整段產生 Selected Work / Additional System，不再依賴舊文案逐字 replace 或卡片 closing marker。
- 專案 Card、Case Study actions、首頁 JSON-LD、sitemap 與可選 Case visual 都由同一份 project manifest 產生。
- 新增 `build_project_media.py`，統一處理 tracked snapshots、本機 synthetic demo capture 與 SVG architecture render；新增專案不再需要把 media 流程硬編碼進 shell script。
- Shareholder CMS 的 Case visual/caption 移入 manifest，不再在 renderer 裡用專案 slug 特判。
- 將 `project-cta-fix.css` 與 `header-nav-fix.css` 收斂為正式 `portfolio-layout.css` module，移除一次性 patch 檔案。

## v1.1.1 — 2026-08-29

Stability Patch：降低部署與品質檢查的偶發失敗，並移除外部網站對 production build 的依賴。

- GitHub Actions 升級到目前支援 Node 24 的主要版本，移除既有 Node 20 deprecation 技術債。
- Lighthouse 改為每頁執行 3 次並使用 median 判定，降低單次量測波動造成的 false negative。
- Site Quality 無論成功或失敗都保留 Lighthouse report artifact 7 天，方便診斷。
- 股東紀念品 CMS 的 production build 改用 repository 內已審核、可重現的架構 visual，不再於每次部署即時存取 `sharegift.tw`。
- 保留既有版本、SEO、隱私與 deployment artifact 驗證。

## v1.1.0 — 2026-08-29

建立完整的網站 Release Management 流程。

- 建立 Git tag 與 GitHub Release，讓正式版本固定對應到 Git commit。
- 新增 `/changelog/` 網站更新紀錄頁，並由 `CHANGELOG.md` 自動產生。
- GitHub Actions 在部署前驗證 `VERSION` / `CHANGELOG.md`，並自動建立缺少的 tag / release。
- `/version.json` 新增含時區的 build time 與 `production` / `ci` / `local` environment 資訊。
- README 加入版本、Release & Deploy、Site Quality 與正式網站 Badge。
- CSS / JavaScript 靜態資產加入以網站版本為基準的 cache-busting query。
- Changelog 提供相鄰正式版本的 GitHub Compare 連結。

## v1.0.0 — 2026-08-29

第一個正式追蹤的 Portfolio 網頁版本。

- 以 `data/projects.json` 集中管理作品名稱、順序、Demo、GitHub、標籤與 Case Study 路徑。
- 中英文首頁包含四個 Selected Work 與一個 Additional System。
- 提供 Case Study、公開 Demo、雙語 CV、SEO / JSON-LD、sitemap 與 GitHub Pages CI/CD。
- 加入網頁版本資訊：Footer、HTML metadata、`/version.json` 與 Git commit 對應。

之後網站內容或樣式的小幅修正增加 PATCH；新增向下相容功能增加 MINOR；若網站資訊架構或公開介面有不相容的大幅變更則增加 MAJOR。
