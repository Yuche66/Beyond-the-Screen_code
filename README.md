# Beyond the Screen V0.4 — Bilingual LLM Multi-Agent Recommendation

以 V0.3 原始專案升級，新增繁體中文／English 雙語切換。保留 15 個活動、原始 CSV 規則、LINE Quick Reply / Flex Carousel、FastAPI、ngrok、Gemma 及 Tavily 串接。仍使用同一個 LLM 扮演三個 Agent，不依賴 LLM 的歷史對話功能。

## 0. V0.4 新功能｜Bilingual mode

- 首次加入好友或輸入主選單（Main menu），先出現「繁體中文 / English」兩個選項。
- 選好語言後，全部選單、表單選項、處理提示、Top 3 卡片、三方向評分及家長確認後的活動指引會使用所選語言。
- 主選單永遠保留「繁體中文 / English」按鈕；亦可直接輸入 English、中文、繁體中文、Language 或 語言。輸入 Main menu／主選單可返回。
- 切換語言會保留已完成的表單答案，取消未完成的舊語言工作及舊推薦卡片；按 Recommend／活動推薦 才重新呼叫 API。已送達的舊訊息不會消失。Clear answers／清除資料 只清除答案，保留語言。
- 語言與答案由 server 記憶體中的每使用者 session 管理，互不影響。重啟 server 或閒置超過 4 小時後會重新選語言；沒有新增資料庫。
- 內部選項、CSV、活動 ID 仍使用原本的中文值，i18n.py 只負責顯示對照。Gemma 的評分規則、三方向配分及 100 分加總、硬性篩選原封不動。Mock 分數兩種語言完全相同；Live LLM 分數可能因生成及即時搜尋變動，不保證相同。
- 英文模式要求 LLM 用英文產生推薦理由、注意事項與步驟。網路搜尋詞仍使用繁體中文，以利搜尋台灣資源；實際來源標題與網址保留原文。英文模式接受 Taoyuan 或 Taoyuan, Guishan 等台灣縣市／行政區寫法（最多 20 字元），亦接受原本中文格式；不要輸入詳細地址。
- Streamlit 網頁上方也可選繁體中文／English；提交過的表單答案可帶到另一語言，但尚未提交的草稿不保證保留。切換不會自動發出 API 請求。
- 頭貼不在本專案控制範圍；可至 LINE Official Account Manager 自行更換。

### English quick start

1. Unzip this project into a new V0.4 folder. Copy your existing V0.3 .env file here. Keep the original API keys private.
2. Stop the old FastAPI process and start V0.4 using the commands in Section 1 and Section 3. No new LINE API keys are required.
3. Type Main menu in LINE, choose English, and complete Parent, Child and School. Press Recommend.
4. Select Confirm activity on a recommendation card. Return to Main menu to switch to Chinese.
5. Run python demo.py --lang en for an offline test, or python demo.py --live --lang en for live APIs (consumes quota).

## 1. 從 V0.3 升級（Windows／Anaconda Prompt）

**原 LINE 金鑰、ngrok authtoken、Webhook URL 不必重新申請或設定。**
舊的 server 如仍佔用 8000 port，先按 Ctrl+C 停止；解壓縮到新資料夾，不要覆蓋原專案。

```bat
conda activate beyond_line
cd 路徑\beyond_mock_v0.4
pip install -r requirements.txt
```

若沒有原本環境，先執行 `conda create -n beyond_line python=3.11 -y`。
既有環境已符合 requirements 時可省略 pip install。新版直接使用 HTTPX，不需要額外的 OpenAI 或 Tavily Python SDK。

把 V0.3 的 **.env** 原封不動複製到新版資料夾（沒有新增必填環境變數）（切勿把金鑰貼到程式碼、Notebook 或分享給組員）。
若沒有 .env，執行 `copy .env.example .env` 並填入既有 LINE 金鑰。
確認 .env 真的是 .env，並非 .env.txt。

先保留 AI_MODE=mock 即可測試，不需 LLM/Tavily 金鑰。
完成後參考下一節改成 live。

## 2. 真實 API 設定

若 V0.3 的 Live 模式已正常運行，直接沿用原 .env 即可。若尚未配置，請確認或新增以下欄位；不要重複寫入同名欄位。

```ini
AI_MODE=live
LLM_API_KEY=你的Gemma金鑰
LLM_BASE_URL=https://air.cgu.edu.tw/mercuryapi/v1
LLM_MODEL=gemma-4-26b-a4b-it
LLM_API_STYLE=chat
TAVILY_API_KEY=你的Tavily金鑰
```

- LLM_BASE_URL 預設為你上傳 V0.2 測試 Notebook 使用的服務網址；若 Gemma 金鑰來自另一供應商，需改成相應的 OpenAI-compatible base URL（通常以 /v1 結尾，不含 /chat/completions）。
- 預設 `chat` 會使用 POST /chat/completions，單一 user message 含完整指令與資料，可避免部分 Gemma 後端不支援 system role 的問題。沒有設定 conversation、previous_response_id 或歷史訊息。
- 若供應商只提供 Responses API 而且支援 store=false，可設 `LLM_API_STYLE=responses`。如不相容請改回 chat 或依服務商調整 llm_client.py。
- Gemma 的實際 model ID、API endpoint、max_tokens 上限及可同時呼叫數量以供應商提供為準。
- 程式不在本機硬碟寫入使用者資料；但對外 API 可能依供應商自己的政策保留請求紀錄，無法由本程式保證零保留。

### Tavily 取得金鑰

1. 到 https://app.tavily.com/ 註冊／登入。
2. 在控制台取得或建立 API key，複製到 .env 的 TAVILY_API_KEY。
3. Tavily 官方文件：https://docs.tavily.com/ ，搜尋端點：https://api.tavily.com/search 。
4. 確認帳號的可用額度及計費規則；預設每次活動推薦使用 9 次 basic search，重試推薦會新增 API 呼叫。

Tavily 只負責網路搜尋，Gemma 负责產生搜尋詞及解讀搜尋結果；不是 Gemma 自帶搜尋功能。
不將 LINE UID、姓名、住址或其他自由文字需求送往搜尋詞規劃。搜尋詞規劃仍接收結構化偏好、年齡與選填縣市。
Live 評分會把包含其他需求的全部表單傳給 LLM，請只輸入示範資料、勿輸入真實兒童個資。

## 3. 建議依序測試

### A. 不用 API、不用 LINE

```bat
python demo.py
python demo.py --lang en
python -m unittest discover -s tests -v
```

demo 顯示全部 15 個活動、四項分數、CSV 匹配程度、排除原因、Top 3 和確認後指引。
Mock 是固定規則演示，明確標示未使用 AI 或網路，不會編造外部來源。

### B. 測試實際 API（需金鑰與額度）

可在 AI_MODE=mock 下先填入一個 API key 並逐一做連線測試。
Live 模式必須有兩個 key。

```bat
python check_api.py llm
python check_api.py search
python check_api.py both
```

兩個成功後將 AI_MODE 改為 live：

```bat
python demo.py --live
python demo.py --live --lang en
```

這會執行完整推薦與確認第一名的生成流程，消耗 API 額度。

### C. Streamlit（選用）

```bat
streamlit run app.py
```

先在頁面上方選擇語言。預設 Mock；勾選 Live 才呼叫 .env 中配置的實際 API。可查看所有活動與評分矩陣。
Streamlit 與 LINE 不共用使用者 session。

### D. 啟動 LINE（使用原本環境）

終端機 1：

```bat
conda activate beyond_line
cd 路徑\beyond_mock_v0.4
uvicorn server:app --host 127.0.0.1 --port 8000
```

使用瀏覽器開啟 http://127.0.0.1:8000/ 檢查 version=0.4 及 ai_mode。
終端機 2（如已有運行中的 ngrok 轉發 8000，保留即可）：

```bat
ngrok http 8000
```

若 ngrok 的 HTTPS 網址與之前相同，Webhook URL 完全不必改；若不同，到 LINE Developers 將 Webhook URL 改為新 HTTPS 網址 + /webhook/line，Verify 並啟用 Use webhook。
LINE 中輸入「主選單」或「Main menu」，選擇繁體中文 / English，填寫家長、兒童、學校端，再按「活動推薦」或「Recommend」。

- 家長、兒童各增加 20 字內的其他需求（可略過或清空）。
- 家長額外增加選填縣市／行政區，例如桃園市龜山區。不是 GPS，勿輸入詳細地址。
- 先收到小松鼠處理中訊息，背景完成後由 Push API 主動發送 Top 3 Flex 卡片。
- 按「家長確認此活動」後會生成 3–4 步任務、個人化安全提醒與有證據的外部資源。
- 按「停止／先休息」可取消本次工作；重新填寫或清除資料也會取消過期的工作。已發出的 API 請求仍可能計費；已送達的 LINE 訊息無法撤回。
- 原 LINE Reply token 只使用一次，用於立即回應；慢速任務使用 Push API。推送可能計入 LINE 訊息額度。
- 更改 .env 後重啟 server。請保持單一 worker 且不要使用 --reload，避免 in-memory session 清除。

## 4. 資料流與評分

1. 讀取 activities.csv（15 個候選活動）和 scores.csv，依原規則取得家長、兒童、學校匹配度及硬性限制。
2. LLM 批次產生三組搜尋關鍵字，預設每方向 3 條；僅使用結構化資料／公開活動內容，不將自由文字需求用於搜尋關鍵字。
3. Tavily 三方向平行搜尋，取得可驗證格式的 URL、標題及摘要，保留來源 ID。搜尋無法保證場館今天開放或可用。
4. 三 Agent 各批次評分所有 15 個活動，輸入皆包含當前表單、活動規格、匹配度與各方向的搜尋證據；JSON 格式或分數不符會重新呼叫一次。
5. Python 加總四項分數，再排除時間不足、超出預算、年齡不符及室內外不符者。
6. 依總分降序、費用升序、活動 ID 排序，選最多 3 個；不足不補入違規活動。
7. 一次 LLM 呼叫生成 Top 3 的短理由與安全注意；確認活動時再一次呼叫生成詳細指引。原始 CSV 安全提醒一定保留。

| 方向 | 子項配分 |
|---|---|
| Family needs & child preferences | 需求匹配 10、兒童理解 5、易於使用 5、自主減衝突 10 |
| Learning & resource relevance | 課程相關 10、資源相關 10、可及性與證據 10 |
| Feasibility & practical constraints | 準備便利 10、安全限制 10、執行可行 10 |
| Offline duration | 10 × min(活動分鐘數 / 120, 1) |

總分 = 三個 Agent 的各 30 分 + 離線時間 10 分；原本的 CSV 家長/40、兒童/45、學校/15 分轉為匹配百分比，僅供顯示及判斷，不再重複加入總分。
離線分鐘數由活動 minutes 欄位估計（並不代表真實測量的離開螢幕時間）；120 分鐘滿分基準可調整。
沒有來源 ID 時，Learning 的 access_verification 子分數上限自動限制為 3/10。這是證據不足處理的初始設計，不代表來源已被獨立查證。

Live 每次推薦正常 5 次 LLM（搜尋詞 1 + Agent 3 + Top 3 文字 1）和 9 次 Tavily（設定可調），家長確認另 1 次 LLM。JSON 不符合規格時額外重試一次。Tavily 某方向全部失敗會停止 Live 推薦；部分失敗／無結果會標示證據不足。AI 短摘要失敗可保留已驗證格式的評分及 Agent 理由，絕不偷偷用 Mock 分數冒充 Live。來源網址須確實出現在 Tavily 回傳清單中；不表示其內容、可信度、時效或與活動的相關性經人工驗證。

## 5. 檔案架構

| 檔案 | 功能 |
|---|---|
| server.py | FastAPI webhook、簽章、事件去重、背景工作、LINE reply/push |
| line_handler.py | 語言選擇、三端點表單、其他需求、選填地區、推薦及確認事件 |
| i18n.py | 中英文對照表（表單、15 個活動、安全提醒、硬性限制） |
| message_builder.py | LINE Quick Reply、Flex Carousel、選擇後文字 |
| session_store.py | 記憶體 session、工作識別碼、四小時閒置清理 |
| agents.py | 保留 CSV 評分與硬性限制，增加表單欄位 |
| config.py | 從 .env 讀取 API、分數、搜尋及並行設定 |
| llm_client.py | 無歷史的相容 API 呼叫、JSON 解析與重試 |
| search_client.py | Tavily Search API 並行搜尋 |
| prompts.py | 各 Agent System-style 指令及 JSON 格式、配分 |
| ai_agents.py | 各方向獨立搜尋與評估 |
| recommendation_pipeline.py | 整合 15 活動、三方向評分、來源、Top 3 及詳細指引 |
| app.py | Streamlit 測試介面 |
| demo.py / check_api.py | 完整流程與單項 API 連通測試 |
| tests/test_v03.py、tests/test_v04.py | 原功能回歸及雙語自動測試 |
| activities.csv / scores.csv | 原始檔案保留 |
| generate_data.py | 原始重建 CSV 腳本（注意可能覆蓋手動修改） |

舊版 API 測試 Notebook 未打包（避免其輸出或硬編碼金鑰被意外分享）；已提供 check_api.py 替代。

## 6. 常見問題

| 症狀 | 建議 |
|---|---|
| LLM 401/403 | 確認金鑰、服務商授權、base URL |
| LLM 404 | 檢查模型 ID、base URL 是否重複加 /v1 或 endpoint |
| LLM 400 | 確認 chat/responses 相容性、max_tokens 限制；由服務商調整 llm_client |
| LLM 429 或 timeout | 降低 LLM_PARALLEL=1、增加 API_TIMEOUT_SECONDS、查看額度與限流 |
| JSON 反覆失敗 | 確認模型輸出能力，調整 LLM_MAX_OUTPUT_TOKENS 或 prompts.py；不接受缺漏或非法分數 |
| Tavily 401/429 | 檢查 Tavily key / 額度 |
| LINE 有處理中、未收到結果 | 查看 FastAPI log、LINE access token、Push 額度及好友狀態 |
| LINE verify 失敗 | 確認 ngrok 轉發的 8000 與 webhook 路徑、LINE secret |
| API 設定沒變 | 重新啟動 Python；確認使用的是新資料夾 .env |
| 想降低搜尋成本 | SEARCH_QUERIES_PER_AGENT=2（共 6 次）；預設 3 |
| 想回到無金鑰測試 | AI_MODE=mock，重啟 server |

## 7. 範圍與限制

- 課堂 MVP：三角色仍是同一 LINE 使用者模擬，**不是真正不同帳號或身分驗證**。
- 沒有 LLM 對話歷史、資料庫或跨伺服器持久化；只在記憶體暫存當前使用者表單、評分及搜尋結果。過期或重啟會清除。課堂示範不要輸入真實兒童個資。
- 沒有持久化搜尋快取；每次請求重新搜尋。可依後續需求再加入不包含個資的公開查詢快取。
- 網路搜尋為有限的共同主題查詢、摘要證據，不能保證針對 15 個候選活動逐一核實全部場館及實際費用、開放時間和可及性。沒有地區時只能提供一般資源線索；爸媽仍應確認安全、天氣、交通及最新資訊。
- AI 分數是模型判斷，並未進行臨床／教育實證驗證；可因模型版本或搜尋結果而異。活動不強迫完成，能休息或停止。
- 目前 11 組自動測試通過，涵蓋中英文 Mock 完整流程、模擬 HTTP Gemma/Tavily、語言切換、資料驗證及模擬 LINE webhook/reply/push；沒有使用你的真實金鑰或 LINE 帳號進行端到端測試。執行環境未安裝 Streamlit，這部分已完成語言切換程式及語法檢查，但未實際渲染測試。
- 語言對照涵蓋現在的 15 個活動及原始 CSV 各選項和安全提醒；若日後新增活動/修改原文，請同步更新 i18n.py，未知自訂文字會保留原文。LLM 仍可能產生混合語言文字；English 模式配有基本英文字元檢查與一次重試，不保證語言純度。
- 正式部署需加入真實角色認證、持久化工作佇列、資料保護及稽核、請求限流、明確同意及人工審核等。

官方參考：
- LINE Messaging API：https://developers.line.biz/en/reference/messaging-api/
- Tavily Docs：https://docs.tavily.com/
