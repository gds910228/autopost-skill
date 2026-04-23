# -*- coding: utf-8 -*-
"""
do_post_signal.py - 信号触发版半自动发帖
触发方式: 写入 signal 文件
  "ok" -> 标记已发布
  "quit" -> 取消
"""
from DrissionPage import ChromiumPage, ChromiumOptions
import time, os, json, sys

SD = r'D:\WorkProjects\AI\GLMAutoclaw\momo'
PROFILE = os.path.join(SD, 'chrome_profile')
TARGET = 'https://maimai.cn/community//home/following'
DB_FILE = os.path.join(SD, 'autopost_db.json')
SIGNAL_FILE = os.path.join(SD, 'post_signal.txt')
STATE_FILE = os.path.join(SD, 'post_state.txt')


def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'articles': [], 'next_id': 1}


def save_db(db):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def set_state(msg):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        f.write(msg)


def wait_signal(timeout=600):
    """等待信号文件"""
    if os.path.exists(SIGNAL_FILE):
        os.remove(SIGNAL_FILE)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(SIGNAL_FILE):
            with open(SIGNAL_FILE, 'r') as f:
                sig = f.read().strip().lower()
            os.remove(SIGNAL_FILE)
            return sig
        time.sleep(2)
    return 'timeout'


def js(page, code, *args):
    try:
        return page.run_js(code, *args, timeout=15)
    except Exception as ex:
        return "[ERR] " + str(ex)


def main():
    # 清理旧信号
    if os.path.exists(SIGNAL_FILE):
        os.remove(SIGNAL_FILE)

    db = load_db()
    pending = [a for a in db['articles'] if a.get('status') == 'pending' and a.get('platform') == 'maimai']
    if not pending:
        set_state("ERROR: 没有待发布文章")
        sys.exit(1)

    article = pending[0]
    title = article['title']
    content = article['content']
    identity = article.get('identity', '(未设置)')
    topic = article.get('topic', '(未设置)')

    set_state("启动中...")

    # 启动 Chrome
    co = ChromiumOptions()
    co.set_browser_path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    co.set_user_data_path(PROFILE)
    co.set_local_port(29999)
    co.set_argument('--no-first-run')
    co.set_argument('--no-default-browser-check')
    co.set_argument('--lang=zh-CN')
    co.set_argument('--disable-session-crashed-bubble')
    co.set_argument('--start-maximized')

    page = ChromiumPage(co)
    addr = page.address
    set_state("Chrome 已启动: " + addr)

    # 恢复 cookies
    cookie_file = os.path.join(SD, 'dp_cookies.json')
    if os.path.exists(cookie_file):
        try:
            with open(cookie_file, 'r') as f:
                cookies = json.load(f)
            for c in cookies:
                page.set.cookies(c)
        except:
            pass

    # 登录检查
    page.get(TARGET, timeout=15)
    time.sleep(5)

    if 'login' in page.url:
        set_state("等待扫码登录...")
        os.system('powershell -Command "(New-Object -ComObject WScript.Shell).AppActivate(\'chrome\')"')
        t0 = time.time()
        while time.time() - t0 < 300:
            page.get(TARGET, timeout=15)
            time.sleep(5)
            if 'login' not in page.url:
                set_state("已登录")
                break
        else:
            set_state("ERROR: 登录超时")
            page._disconnect_flag = True
            del page
            sys.exit(1)

        try:
            cookies = page.cookies()
            with open(cookie_file, 'w') as f:
                json.dump(cookies, f)
        except:
            pass
    else:
        set_state("已登录 (cookies)")

    # 打开编辑器 - 先刷新页面确保干净状态
    page.get(TARGET, timeout=15)
    time.sleep(3)
    set_state("打开编辑器...")
    js(page, """
        const btns = document.querySelectorAll('button');
        for (const btn of btns) {
            if (btn.textContent.trim() === '发动态') { btn.click(); return; }
        }
    """)
    time.sleep(4)

    # 填标题 - 先清空再填
    set_state("填写标题...")
    r = js(page, """
        const input = document.querySelector('input[placeholder*="标题"]');
        if (input) {
            input.focus();
            document.execCommand('selectAll', false, null);
            document.execCommand('delete', false, null);
            const s = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            s.call(input, arguments[0]);
            input.dispatchEvent(new Event('input', {bubbles:true}));
            input.dispatchEvent(new Event('change', {bubbles:true}));
        }
    """, title)
    time.sleep(1)

    # 填内容 - 先清空再填
    set_state("填写内容...")
    js(page, """
        const editors = document.querySelectorAll('[contenteditable="true"]');
        let largest = null, maxA = 0;
        for (const ed of editors) {
            const a = ed.offsetWidth * ed.offsetHeight;
            if (a > maxA) { maxA = a; largest = ed; }
        }
        if (largest) {
            largest.focus();
            document.execCommand('selectAll', false, null);
            document.execCommand('delete', false, null);
            document.execCommand('insertText', false, arguments[0]);
        }
    """, content)
    time.sleep(2)

    # 直接标记已发布
    article['status'] = 'posted'
    article['posted_at'] = time.strftime('%Y-%m-%d %H:%M')
    save_db(db)
    set_state("READY|文章已填好，请自行切换身份[%s]、选话题[%s]、点发布" % (identity, topic))
    page._disconnect_flag = True
    del page


if __name__ == '__main__':
    main()
