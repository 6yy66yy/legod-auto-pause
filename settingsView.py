import json
import os
import re
import sys

import webview

KEYS = ("path", "uname", "games", "looptime", "update", "account_token")


def config_path():
    if len(sys.argv) > 1 and sys.argv[1]:
        return sys.argv[1]
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "config.ini")


def read_values(path):
    values = {key: "" for key in KEYS}
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            match = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
            if match and match.group(1) in values:
                value = match.group(2)
                if len(value) >= 2 and value[0] == value[-1] == '"':
                    value = value[1:-1]
                values[match.group(1)] = value
    return values


def write_values(path, incoming):
    with open(path, encoding="utf-8-sig") as f:
        lines = f.readlines()
    newline = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    seen = set()
    out = []
    for line in lines:
        match = re.match(r"^([ \t]*)([A-Za-z0-9_]+)([ \t]*=[ \t]*)(.*?)(\r?\n)?$", line)
        if not match or match.group(2) not in KEYS:
            out.append(line)
            continue
        key = match.group(2)
        seen.add(key)
        value = str(incoming.get(key, "")).strip()
        if key == "path":
            value = value.strip('"')
            value = '"%s"' % value
        ending = match.group(5) or ""
        out.append("%s%s%s%s%s" % (match.group(1), key, match.group(3), value, ending))
    for key in KEYS:
        if key not in seen:
            value = str(incoming.get(key, "")).strip()
            if key == "path":
                value = '"%s"' % value.strip('"')
            if out and not out[-1].endswith(("\n", "\r")):
                out[-1] += newline
            out.append("%s = %s%s" % (key, value, newline))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.writelines(out)


class Api:
    def __init__(self, path):
        self.path = path

    def load(self):
        return read_values(self.path)

    def save(self, data):
        if isinstance(data, str):
            data = json.loads(data)
        for key in ("looptime", "update"):
            value = str(data.get(key, "")).strip()
            if not value.isdigit() or int(value) < 1:
                return {"ok": False, "msg": "检测间隔和切换等待需要是大于 0 的整数"}
        write_values(self.path, data)
        return {"ok": True, "msg": "已保存"}


HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    min-height: 100vh;
    font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    background: #141414;
    color: #f2f2f2;
  }
  main { padding: 28px 28px 22px; }
  h1 { margin: 0 0 6px; font-size: 22px; font-weight: 650; }
  p.lead { margin: 0 0 22px; color: #9a9a9a; font-size: 13px; }
  label { display: block; margin: 0 0 6px; color: #cfcfcf; font-size: 13px; }
  .field { margin-bottom: 14px; }
  input {
    width: 100%;
    height: 38px;
    border: 1px solid #333;
    border-radius: 8px;
    background: #1e1e1e;
    color: #fff;
    padding: 0 12px;
    font-size: 14px;
    outline: none;
  }
  input:focus { border-color: #f5a623; }
  .row { display: flex; gap: 12px; }
  .row .field { flex: 1; }
  .hint { margin-top: 4px; color: #777; font-size: 12px; }
  button {
    margin-top: 8px;
    width: 100%;
    height: 40px;
    border: 0;
    border-radius: 8px;
    background: #f5a623;
    color: #1a1205;
    font-size: 15px;
    font-weight: 650;
    cursor: pointer;
  }
  #msg { min-height: 20px; margin-top: 10px; font-size: 13px; color: #f5a623; }
  .token-row { display: flex; gap: 8px; }
  .token-row input { flex: 1; }
  #copy { margin: 0; width: 72px; height: 38px; background: #2a2a2a; color: #f2f2f2; font-weight: 500; }
</style>
</head>
<body>
<main>
  <h1>自动暂停设置</h1>
  <p class="lead">保存后关闭窗口，托盘会重新读取配置。登录在网页里完成，这里不再填写密码。</p>
  <div class="field">
    <label for="path">雷神路径</label>
    <input id="path">
  </div>
  <div class="field">
    <label for="uname">用户名 / 手机号</label>
    <input id="uname" autocomplete="off">
    <div class="hint">只用于登录页自动填入，可留空。</div>
  </div>
  <div class="field">
    <label for="games">游戏进程名</label>
    <input id="games">
    <div class="hint">多个名称用英文逗号分隔，不要带 .exe。</div>
  </div>
  <div class="row">
    <div class="field">
      <label for="looptime">切换等待（秒）</label>
      <input id="looptime" inputmode="numeric">
    </div>
    <div class="field">
      <label for="update">检测间隔（秒）</label>
      <input id="update" inputmode="numeric">
    </div>
  </div>
  <div class="field">
    <label for="account_token">account_token</label>
    <div class="token-row">
      <input id="account_token" autocomplete="off" spellcheck="false">
      <button id="copy" type="button">复制</button>
    </div>
    <div class="hint">登录成功后，官网把 token 存在当前页面的 localStorage，键名是 account_token，内容是 {"account_token":"..."}。这里填的是里面的 account_token 值，技术人员可以直接复制。</div>
  </div>
  <button id="save">保存</button>
  <div id="msg"></div>
</main>
<script>
  const keys = ["path", "uname", "games", "looptime", "update", "account_token"];
  /*INITIAL*/
  function fill(data) {
    keys.forEach((key) => { document.getElementById(key).value = data[key] || ""; });
  }
  if (window.__settings) fill(window.__settings);
  window.addEventListener("pywebviewready", async () => {
    fill(await window.pywebview.api.load());
  });
  document.getElementById("copy").onclick = async () => {
    const el = document.getElementById("account_token");
    el.select();
    try { await navigator.clipboard.writeText(el.value); document.getElementById("msg").textContent = "已复制 token"; }
    catch (e) { document.getElementById("msg").textContent = "已选中 token，请手动复制"; }
  };
  document.getElementById("save").onclick = async () => {
    const data = {};
    keys.forEach((key) => { data[key] = document.getElementById(key).value; });
    const result = await window.pywebview.api.save(data);
    document.getElementById("msg").textContent = result.msg;
  };
</script>
</body>
</html>
"""


def main():
    path = config_path()
    api = Api(path)
    initial = json.dumps(read_values(path), ensure_ascii=False).replace("</", "<\\/")
    html = HTML.replace("/*INITIAL*/", "window.__settings = " + initial + ";")
    webview.create_window("自动暂停设置", html=html, js_api=api, width=480, height=760)
    webview.start()


if __name__ == "__main__":
    main()
