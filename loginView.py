
r"""
Author: 6yy66yy
Date: 2025-04-23 15:21:19
LastEditors: 6yy66yy
LastEditTime: 2025-05-15 10:49:11
FilePath: \legod-auto-pause\loginView.py
Description:
"""

import json
import webview
import requests
import threading
from threading import Timer, Thread

# 用于保存 token 的全局变量
result_token = None



loading_title = "正在打开官网，请稍等"
login_scripts_running = False
detection_started = False


def start_timer(interval, func, args=()):
    timer = Timer(interval, func, args=args)
    timer.daemon = True
    timer.start()


def set_login_title(text):
    if not login_window or not text:
        return
    try:
        login_window.set_title(str(text))
    except Exception:
        pass



def native_js(window, script, parse_json=False):
    """直接执行脚本，不等待 pywebview 的 loaded。第二次打开登录窗时 loaded 可能一直不来。"""
    from webview.platforms import winforms
    return winforms.evaluate_js(script, window.uid, parse_json)


def login_flow_js():
    return """
        (function () {
            if (window.__legodLoginFlow) return;
            window.__legodLoginFlow = true;
            const phoneNum = %s;
            const password = %s;
            function setInput(el, value) {
                const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
                setter.call(el, value);
                el.dispatchEvent(new Event("input", { bubbles: true }));
                el.dispatchEvent(new Event("change", { bubbles: true }));
            }
            function setProgress(text) {
                window.__legodProgress = text;
                const el = document.getElementById("legod-progress");
                if (el) el.textContent = text;
                try {
                    if (window.pywebview && window.pywebview.api && window.pywebview.api.set_login_progress) {
                        window.pywebview.api.set_login_progress(text);
                    }
                } catch (e) {}
            }
            setProgress("正在打开官网，请稍等");
            const timer = setInterval(function () {
                if (window.__legodLoginDone) return;
                const promoClose = document.querySelector("button.panel-close");
                if (promoClose && promoClose.offsetWidth) promoClose.click();
                const pwd = document.querySelector('.login-modal input[type="password"]');
                if (pwd) {
                    const phone = document.querySelector('.login-modal input[placeholder="请输入手机号"]');
                    if (phoneNum && phone && phone.value === "") setInput(phone, phoneNum);
                    if (password && pwd.value === "") setInput(pwd, password);
                    if (phoneNum && phone && phone.value) setProgress("已打开登录框并填好用户名，请完成登录");
                    else setProgress("已打开密码登录，请完成登录");
                    return;
                }
                const modal = document.querySelector(".login-modal");
                if (modal) {
                    setProgress("正在切换到密码登录，请稍等");
                    const lock = Array.from(modal.querySelectorAll(".handle-bottom svg")).find(function (el) {
                        return (el.outerHTML || "").indexOf("M15 8H9V7") !== -1;
                    });
                    if (lock) lock.dispatchEvent(new MouseEvent("click", { bubbles: true }));
                    return;
                }
                const avatar = document.querySelector("img.user-not");
                if (avatar) {
                    setProgress("正在打开登录框，请稍等");
                    const clickable = avatar.closest(".cursor-pointer") || avatar;
                    clickable.click();
                }
            }, 500);
        })();
        """ % (json.dumps(phoneNum).replace("</", "<\\/"), json.dumps(passwordValue).replace("</", "<\\/"))


def inject_login_scripts(window):
    try:
        native_js(window, login_flow_js())
        native_js(window, LOGIN_BAR)
    except Exception as e:
        print("注入登录脚本失败:", e)
        return
    try:
        progress = native_js(window, "window.__legodProgress || ''", True)
    except Exception:
        progress = ""
    if progress:
        set_login_title(progress)


def keep_login_scripts(window):
    global login_scripts_running
    if login_window is not window or done_shown:
        login_scripts_running = False
        return
    try:
        if window.events.closed.is_set():
            login_scripts_running = False
            return
    except Exception:
        pass
    inject_login_scripts(window)
    start_timer(1, keep_login_scripts, (window,))


def ensure_login_scripts(window):
    global login_scripts_running
    if login_scripts_running:
        return
    login_scripts_running = True
    keep_login_scripts(window)


def ensure_detection(window):
    global detection_started
    if detection_started:
        return
    detection_started = True
    start_timer(2, detection, (window, 0))


def on_login_shown(window):
    set_login_title(loading_title)
    ensure_login_scripts(window)
    ensure_detection(window)


def onload(window):
    '''
    当浏览器加载完毕时执行
    '''
    print("loaded!!")
    inject_login_scripts(window)
    ensure_login_scripts(window)
    ensure_detection(window)


def detection(window, retries=0):
    '''
    检测 account_token
    '''
    global result_token

    if done_shown or retries >= 300:
        return
    print("开始检测Token")
    try:
        result = native_js(window, 'JSON.parse(localStorage.getItem("account_token"))', True)
        print("检测执行完成了")

        if result and "account_token" in result:
            result_token = result["account_token"]
            print("Account token found and valid")
            show_login_done(window, result_token)
        else:
            print("Account token not found or invalid")
            start_timer(2, detection, (window, retries + 1))
    except Exception as e:
        print(f"JS 执行错误: {e}")
        start_timer(2, detection, (window, retries + 1))





done_shown = False


def fetch_account_summary(token):
    try:
        response = requests.post(
            "https://webapi.leigod.com/api/user/info",
            data={"account_token": token, "lang": "zh_CN", "os_type": 4},
            timeout=8,
        )
        msg = response.json()
    except Exception:
        return "已登录"
    if msg.get("code") != 0 or not isinstance(msg.get("data"), dict):
        return "已登录"
    data = msg["data"]
    parts = []
    for key, label in (("nickname", "昵称"), ("mobile", "手机号"), ("mobile_num", "手机号"), ("nn_number", "NN号")):
        value = data.get(key)
        if value and not any(str(value) == item.split("：", 1)[-1] for item in parts):
            parts.append("%s：%s" % (label, value))
    return "，".join(parts) if parts else "已登录"


def show_login_done(window, token):
    global done_shown
    if done_shown or not token:
        return
    done_shown = True
    summary = fetch_account_summary(token)
    payload = json.dumps({"info": summary, "token": token}, ensure_ascii=False).replace("</", "<\\/")
    native_js(window, """
    (function () {
      const data = %s;
      window.__legodLoginDone = true;
      let panel = document.getElementById("legod-done");
      if (!panel) {
        panel = document.createElement("div");
        panel.id = "legod-done";
        panel.style.cssText = "position:fixed;inset:0;z-index:2147483647;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;font:14px 'Microsoft YaHei',sans-serif;";
        panel.innerHTML = '<div style="width:420px;max-width:calc(100%% - 32px);background:#1b1b1b;color:#f2f2f2;border:1px solid #3a3a3a;border-radius:12px;padding:22px;">'
          + '<div style="font-size:18px;font-weight:650;margin-bottom:12px;">登录成功</div>'
          + '<div id="legod-done-info" style="margin-bottom:10px;word-break:break-all;"></div>'
          + '<div style="color:#aaa;margin-bottom:4px;">token</div>'
          + '<div id="legod-done-token" style="margin-bottom:16px;word-break:break-all;color:#f5a623;"></div>'
          + '<button id="legod-done-close" type="button" style="width:100%%;height:38px;border:0;border-radius:8px;background:#f5a623;color:#1a1205;font-weight:650;cursor:pointer;">关闭（5）</button>'
          + '</div>';
        document.body.appendChild(panel);
      }
      document.getElementById("legod-done-info").textContent = data.info;
      document.getElementById("legod-done-token").textContent = data.token;
      let left = 5;
      const btn = document.getElementById("legod-done-close");
      btn.textContent = "关闭（" + left + "）";
      btn.onclick = function () { window.pywebview.api.close_login(); };
      if (window.__legodDoneTimer) clearInterval(window.__legodDoneTimer);
      window.__legodDoneTimer = setInterval(function () {
        left -= 1;
        if (left <= 0) {
          clearInterval(window.__legodDoneTimer);
          window.pywebview.api.close_login();
          return;
        }
        btn.textContent = "关闭（" + left + "）";
      }, 1000);
      setInterval(function () {
        if (!document.body.contains(panel)) document.body.appendChild(panel);
      }, 500);
    })();
    """ % payload)


login_window = None


def normalize_token(raw):
    text = "" if raw is None else str(raw).strip()
    if not text or text == "null":
        return ""
    if text.startswith("{"):
        try:
            data = json.loads(text)
        except Exception:
            return ""
        if isinstance(data, dict):
            return str(data.get("account_token") or "").strip()
        return ""
    return text


LOGIN_BAR = r"""
(function () {
  if (window.__legodTokenBar) return;
  window.__legodTokenBar = true;
  const bar = document.createElement("div");
  bar.style.cssText = "position:fixed;left:16px;right:16px;bottom:16px;z-index:2147483647;background:#1b1b1b;color:#f2f2f2;border:1px solid #3a3a3a;border-radius:10px;padding:10px 12px;font:14px 'Microsoft YaHei',sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.35);";
  bar.innerHTML = '<div id="legod-progress" style="margin-bottom:8px;color:#f5a623;">正在打开官网，请稍等</div>'
    + '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">'
    + '<button id="legod-manual" type="button" style="height:34px;padding:0 12px;border:0;border-radius:8px;background:#333;color:#fff;cursor:pointer;">手动输入 token</button>'
    + '<button id="legod-confirm" type="button" style="height:34px;padding:0 12px;border:0;border-radius:8px;background:#f5a623;color:#1a1205;cursor:pointer;font-weight:650;">确定已登录</button>'
    + '<span id="legod-token-msg" style="color:#f5a623;"></span></div>'
    + '<div id="legod-manual-box" style="display:none;margin-top:8px;gap:8px;">'
    + '<input id="legod-token-input" placeholder="粘贴 account_token" style="flex:1;height:34px;border:1px solid #444;border-radius:8px;background:#111;color:#fff;padding:0 10px;">'
    + '<button id="legod-token-use" type="button" style="height:34px;padding:0 12px;border:0;border-radius:8px;background:#f5a623;color:#1a1205;cursor:pointer;">使用这个 token</button></div>';
  document.body.appendChild(bar);
  setInterval(function () {
    if (!document.body.contains(bar)) document.body.appendChild(bar);
    const progress = document.getElementById("legod-progress");
    if (progress && window.__legodProgress) progress.textContent = window.__legodProgress;
  }, 500);
  const box = document.getElementById("legod-manual-box");
  const msg = document.getElementById("legod-token-msg");
  document.getElementById("legod-manual").onclick = function () {
    box.style.display = box.style.display === "flex" ? "none" : "flex";
  };
  document.getElementById("legod-confirm").onclick = async function () {
    const result = await window.pywebview.api.confirm_logged_in();
    if (result && !result.ok) msg.textContent = result.msg;
  };
  document.getElementById("legod-token-use").onclick = async function () {
    const result = await window.pywebview.api.use_token(document.getElementById("legod-token-input").value);
    if (result && !result.ok) msg.textContent = result.msg;
  };
})();
"""


class LoginApi:
    def set_login_progress(self, text):
        set_login_title(text)
        return {"ok": True}

    def confirm_logged_in(self):
        global result_token
        try:
            raw = native_js(login_window, 'localStorage.getItem("account_token")', True)
        except Exception:
            return {"ok": False, "msg": "读取登录状态失败"}
        token = normalize_token(raw)
        if not token:
            return {"ok": False, "msg": "还没有读到 token，请先完成登录"}
        result_token = token
        show_login_done(login_window, token)
        return {"ok": True}

    def use_token(self, token):
        global result_token
        token = normalize_token(token)
        if not token:
            return {"ok": False, "msg": "token 为空"}
        result_token = token
        show_login_done(login_window, token)
        return {"ok": True}

    def close_login(self):
        login_window.destroy()
        return {"ok": True}


# 官网首页要桌面版，手机 UA 不会出现下载中心旁边的头像
user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"
#  设置传入的用户名
phoneNum = ""
passwordValue = ""

def get_account_token(userName,
    url="https://www.leigod.com/",
    password=""
):
    """对外暴露的方法，用于启动 GUI 并获取 token"""
    global phoneNum, passwordValue, login_window, result_token, done_shown
    phoneNum = userName or ""
    passwordValue = password or ""
    result_token = None
    done_shown = False
    global login_scripts_running, detection_started
    login_scripts_running = False
    detection_started = False
    # 检测线程不是 MainThread。pywebview 会在 create_window 里立刻弹出窗口并等到关闭，
    # 这时 shown/loaded 还没挂上，登录脚本不会注入，窗口就停在充值页。
    caller = threading.current_thread()
    old_name = caller.name
    if old_name != "MainThread":
        caller.name = "MainThread"
    try:
        window = webview.create_window(loading_title, url, js_api=LoginApi())
        login_window = window
        window.events.shown += on_login_shown
        window.events.loaded += onload
        webview.start(user_agent=user_agent)
    finally:
        caller.name = old_name

    return result_token


if __name__ == "__main__":
    # 单独运行时自动启动并输出 token 后退出
    token = get_account_token(userName="")
    print("【调试模式】获取到的 token 是:", token)
