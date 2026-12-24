# legod-auto-pause

雷神加速器时长自动暂停。检测到配置里的游戏退出后，自动暂停雷神加速时长。

## 下载

- 程序：[Releases](https://github.com/6yy66yy/legod-auto-pause/releases)
- 图文教程：[新手上路](https://github.com/6yy66yy/legod-auto-pause/wiki/新手上路)。

源码放在仓库里供查看。要直接用程序，请下载 Releases 里的 zip。

## 快速开始

1. 解压后运行 `legodpause-NonCommand.exe`，程序会留在系统托盘。
2. 右键托盘图标，点「设置」，打开设置窗口。
3. 填好雷神路径和游戏进程名，点「保存」，然后关闭设置窗口。
4. 需要登录时，程序会打开官网登录窗。可以在窗口里登录，也可以手动填入 token。

`legodpause-Settings.exe` 是设置窗口，由托盘打开，要和主程序放在同一目录。`legodpause-CommandLine.exe` 是命令行版。

## 设置

![设置窗口](_Imag/settings-window.png)

设置窗口可以改这些项：

| 项目 | 说明 |
| --- | --- |
| 雷神路径 | 雷神加速器主程序的路径 |
| 用户名 / 手机号 | 只用于登录页自动填入，可以留空 |
| 游戏进程名 | 多个名称用英文逗号分隔，不要带 `.exe` |
| 切换等待 | 游戏关闭后，在这段时间内又打开游戏，就不暂停。单位是秒，默认 30 |
| 检测间隔 | 每隔多少秒检查一次游戏进程。单位是秒，默认 1 |
| account_token | 优先于用户名使用。填的是 token 本身，不是整段 JSON |

设置窗口里没有密码和 `md5`。这两项仍要直接编辑 `config.ini`。

`config.ini` 示例：

```ini
[config]
# 雷神路径
path = "C:\Program Files (x86)\LeiGod_Acc\leigod.exe"
# 用户名/手机号
uname =
# MD5加密，1为开启，0为关闭。如果开启，密码请填写MD5加密后的密码。
md5 = 0
# 密码
password =
# 游戏名称（游戏程序在任务管理器中的名称）
games = GTA5,Overwatch,notepad
# 允许游戏关闭的时间（在此时间内切换游戏不会关闭加速器）单位：秒
looptime = 30
# 检测时间，多少秒检测一次程序
update = 1
# token，优先度大于密码
account_token =
```

### 怎么查游戏进程名

打开任务管理器，在游戏上右键，选择「转到详细信息」。详细信息里的名称去掉 `.exe`，就是要填的进程名。下图里战地的进程名是 `bfv`。

![在任务管理器中转到详细信息](_Imag/HowToGetGameName1.png)

![详细信息中的进程名](_Imag/HowToGetGameName2.png)

## 登录

![官网密码登录窗](_Imag/login-window.png)

- 没有可用 token 时，程序打开官网登录窗。打开过程中，进度写在窗口标题上，例如「正在打开官网，请稍等」。
- 配置了用户名时，登录页会自动填入用户名。密码只有在 `config.ini` 里是明文、并且 `md5 = 0` 时才会填入。`md5 = 1` 表示保存的是摘要，不会填进网页密码框。
- token 的优先级高于用户名和密码。只填 token、不填账号密码也可以用。
- token 会过期。失效时会再次打开登录窗。也可以自己登录，或在设置里填入新的 token。

## 暂停

游戏退出后，程序直接请求暂停，不再弹出需要点击的确认窗口。暂停结果显示在托盘通知里。暂停完成后，程序继续留在托盘，不会退出。

右键托盘菜单有：

- 打开雷神加速器
- 暂停时长
- 设置
- 退出并暂停时长

## 已知问题

- 如果把 `config.ini` 的内容删空，程序不会自动恢复，请重新下载一份。

## 免责

本项目仅为兴趣使然，边学边写，如有雷同，纯属巧合。禁止商用。

可以转载使用，也可以帮忙优化。发布时请署名。

## 觉得好用的可以给点个星星

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=6yy66yy/legod-auto-pause&type=Date)](https://star-history.com/#6yy66yy/legod-auto-pause&Date)
