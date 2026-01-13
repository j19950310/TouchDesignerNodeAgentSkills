# TouchDesigner API Lookup Skill

> **說明**：本工具之所有資料來源皆來自官方 [TouchDesigner Wiki](https://docs.derivative.ca/)。

這是一個專為 AI Agent (如 Claude/Cursor) 設計的工具組，能夠查詢本地的 TouchDesigner API 文件與 Class 參考資料。它包含了一組 Python 腳本與預先抓取的 JSON 資料庫。

## ✨ 功能 (Features)

*   **本地查詢**：無需聯網即可快速查詢 TouchDesigner 的 Operator 參數與 Python Class 方法。
*   **AI 整合**：附帶 `SKILL.md`，可直接作為 Cursor 或 Claude 的 Agent Skill 使用。
*   **自動更新**：內建 `scrape_docs.py` 爬蟲，可從 TouchDesigner Wiki 同步最新文件。

## 📦 安裝 (Installation)

1. Clone 此 Repo 到你的專案 Skill 目錄中 (例如 `.cursor/skills/` 或 `.claude/skills/`)：
   ```bash
   git clone https://github.com/j19950310/TouchDesignerNodeAgentSkills.git
   ```

2. 安裝 Python 依賴：
   ```bash
   pip install -r requirements.txt
   ```

## 🚀 使用方式 (Usage)

### 作為 Agent Skill
將此資料夾放置於 AI 編輯器指定的 skills 目錄下，並確保 AI 能讀取 `SKILL.md`。

**注意：請根據你實際放置此 Skill 的位置，調整 `SKILL.md` 中的檔案路徑。**

### 手動執行腳本
你也可以直接在終端機使用腳本查詢：

*   **列出 Class 成員與方法：**
    ```bash
    python scripts/list_class.py NoisePOP
    ```

*   **查詢詳細資訊：**
    ```bash
    python scripts/get_detail.py NoisePOP seed
    ```

*   **更新文件資料庫：**
    ```bash
    python scripts/scrape_docs.py NoisePOP
    # 或同步所有類別
    python scripts/scrape_docs.py --category --limit 10
    ```

## 📂 檔案結構

*   `SKILL.md`: 定義 Agent 如何使用此工具的 Prompt。
*   `scripts/`: 包含查詢與爬蟲的核心 Python 程式碼。
*   `references/`: 存放爬取後的 JSON 文件資料。

## License
MIT
