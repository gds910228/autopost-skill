---
name: autopost
description: >
  Semi-automated article publishing to Maimai (脉脉) using DrissionPage + Chrome.
  Use when user says: 发帖, 发脉脉, 写一篇, autopost, maimai post, publish article.
  Workflow: (1) Generate or accept article content -> (2) Store in article DB ->
  (3) Launch Chrome via DrissionPage -> (4) Auto-fill title + content ->
  (5) User manually switches identity, selects topic, clicks publish ->
  (6) Mark article as posted.
  Supports: article library management, style-configured writing, cookie-persistent login.
---

# AutoPost - Semi-automated Maimai Publishing

## Overview

Publish articles to Maimai (脉脉) with minimal manual effort. Agent generates/accepts content, launches Chrome, fills in title and body, user only needs to switch identity, pick topic, and click publish.

## File Locations

- **DB**: `D:\WorkProjects\AI\GLMAutoclaw\momo\autopost_db.json`
- **Chrome profile**: `D:\WorkProjects\AI\GLMAutoclaw\momo\chrome_profile`
- **Cookies**: `D:\WorkProjects\AI\GLMAutoclaw\momo\dp_cookies.json`
- **Signal file**: `D:\WorkProjects\AI\GLMAutoclaw\momo\post_signal.txt`
- **State file**: `D:\WorkProjects\AI\GLMAutoclaw\momo\post_state.txt`
- **Post script**: `D:\WorkProjects\AI\GLMAutoclaw\momo\do_post.py`

## Article Writing Style

When generating articles, follow these rules:

- Role: 技术架构师 + 产品经理 + AI博主
- Tone: 口语化, 有深度, 个性化, 像跟朋友聊天
- Length: 400-600 words
- NO single quotes, double quotes, or dashes (——)
- Include personal examples from tech/architecture/PM/AI blogging
- Have opinions and attitude, not news rewriting
- Short sentences, can be slightly sarcastic
- End with thought-provoking question or insight

## Default Publishing Config

- Platform: maimai
- Identity: 每日新知识汇
- Topic: AI创作者AMA知无不言

## Workflow

### When user says "发帖" / "写一篇" / "autopost":

1. Check `autopost_db.json` for pending articles first
2. If no pending article, generate one based on current AI industry hot topics
3. Show the article to user for approval
4. On user approval, add to DB and launch the post flow

### Post Flow (via `do_post.py`):

1. Launch Chrome with persistent profile (port 29999)
2. Restore cookies if available
3. Navigate to `https://maimai.cn/community//home/following`
4. If not logged in, prompt user to scan QR code
5. Save cookies after login
6. Click "发动态" button via JS
7. Fill title via React-compatible `HTMLInputElement.value` setter
8. Fill content via `document.execCommand('insertText')`
9. Write state to `post_state.txt`: `READY|instructions for user`
10. Wait for signal file `post_signal.txt` containing `ok` or `quit`
11. On `ok`: mark article as posted in DB, write `DONE` to state file
12. On `quit`/timeout: keep article as pending
13. **CRITICAL**: Set `page._disconnect_flag = True` then `del page` to prevent Chrome from closing

### Article DB Schema (`autopost_db.json`):

```json
{
  "articles": [
    {
      "id": 1,
      "title": "string",
      "content": "string (markdown)",
      "platform": "maimai",
      "identity": "每日新知识汇",
      "topic": "AI创作者AMA知无不言",
      "status": "pending|posted|draft",
      "created_at": "YYYY-MM-DD HH:MM",
      "posted_at": ""
    }
  ],
  "next_id": 2
}
```

## Key Technical Notes

### DrissionPage Setup

```python
from DrissionPage import ChromiumPage, ChromiumOptions

co = ChromiumOptions()
co.set_browser_path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
co.set_user_data_path(PROFILE)
co.set_local_port(29999)
co.set_argument('--no-first-run')
co.set_argument('--no-default-browser-check')
co.set_argument('--lang=zh-CN')
co.set_argument('--disable-session-crashed-bubble')
co.set_argument('--start-maximized')
```

### React-Compatible Input (Critical)

Maimai uses React. Normal `.value =` or `.click()` won't trigger state updates.

**Title input:**
```javascript
const s = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
s.call(input, value);
input.dispatchEvent(new Event('input', {bubbles:true}));
input.dispatchEvent(new Event('change', {bubbles:true}));
```

**Content (contenteditable div):**
```javascript
editor.focus();
document.execCommand('insertText', false, content);
```

### Prevent Chrome Auto-Close

DrissionPage's `__del__` destructor closes Chrome on script exit. To prevent this:

```python
page._disconnect_flag = True
del page
```

### Signal-Based Communication

The post script runs as a background process. Communication via files:

- Agent writes `ok` or `quit` to `post_signal.txt`
- Script writes status to `post_state.txt`
- Script checks signal file every 2 seconds (600s timeout)
