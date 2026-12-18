
"""
Author: 6yy66yy
Date: 2025-04-23 15:21:19
LastEditors: 6yy66yy
LastEditTime: 2025-05-15 10:49:11
FilePath: \legod-auto-pause\loginView.py
Description:
"""

import json
import webview
from threading import Timer

# 用于保存 token 的全局变量
result_token = None


def onload(window):
    '''
    当浏览器加载完毕时执行
    '''
    print("loaded!!")
    
    window.run_js("""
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
            const timer = setInterval(function () {
                const promoClose = document.querySelector("button.panel-close");
                if (promoClose && promoClose.offsetWidth) promoClose.click();
                const pwd = document.querySelector('.login-modal input[type="password"]');
                if (pwd) {
                    const phone = document.querySelector('.login-modal input[placeholder="请输入手机号"]');
                    if (phoneNum && phone && phone.value === "") setInput(phone, phoneNum);
                    if (password && pwd.value === "") setInput(pwd, password);
                    return;
                }
                const modal = document.querySelector(".login-modal");
                if (modal) {
                    const lock = Array.from(modal.querySelectorAll(".handle-bottom svg")).find(function (el) {
                        return (el.outerHTML || "").indexOf("M15 8H9V7") !== -1;
                    });
                    if (lock) lock.dispatchEvent(new MouseEvent("click", { bubbles: true }));
                    return;
                }
                const avatar = document.querySelector("img.user-not");
                if (avatar) {
                    const clickable = avatar.closest(".cursor-pointer") || avatar;
                    clickable.click();
                }
            }, 500);
        })();
        """ % (json.dumps(phoneNum), json.dumps(passwordValue)))

    # 开始检测 account_token
    Timer(2, detection, args=(window,)).start()


def detection(window):
    '''
    检测 account_token
    '''
    global result_token

    print("开始检测Token")
    try:
        result = window.evaluate_js('JSON.parse(localStorage.getItem("account_token"))')
        print(f"检测执行完成了: {result}")

        if result and "account_token" in result:
            result_token = result["account_token"]
            print(f"Account Token: {result_token}")
            print("Account token found and valid")

            # 成功获取 token 后关闭窗口
            window.destroy()
        else:
            print("Account token not found or invalid")
            Timer(2, detection, args=(window,)).start()
    except Exception as e:
        print(f"JS 执行错误: {e}")
        Timer(2, detection, args=(window,)).start()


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
    global phoneNum, passwordValue
    phoneNum = userName or ""
    passwordValue = password or ""
    window = webview.create_window("请进行登录操作" + url, url)
    window.events.loaded += onload
    # menu_items = [
    #     wm.Menu('Nothing Here', [wm.MenuAction('This will do nothing', do_nothing)]),
    # ]
    webview.start(user_agent=user_agent)

    return result_token


if __name__ == "__main__":
    # 单独运行时自动启动并输出 token 后退出
    token = get_account_token(userName="")
    print("【调试模式】获取到的 token 是:", token)
