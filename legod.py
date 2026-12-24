###############
# @Author: 6yy66yy
# @Date: 2021-07-26 16:44:05
# @LastEditors: 6yy66yy
# @LastEditTime: 2024-08-17 17:32:48
# @FilePath: \legod-auto-pause\legod.py
# @Description: 雷神加速器时长自动暂停，暂停程序，可以独立运行。
###############
from concurrent.futures import ThreadPoolExecutor
import requests
import json
import os
import re
import configparser
import loginView

# from hyper.contrib import HTTP20Adapter
import win32com.client
import time

# import logging #log记录组件，目前没啥用
import hashlib  # md5 加密
from sys import gettrace
import sys
from urllib.parse import urlencode

# 雷神返回值定义
# HTTP_SUCCESS_NET_CODE: 0,
# HTTP_TOKEN_EXPIRE: 400006,
# HTTP_LOGIN_ERROR_CODE: 400003,
# HTTP_ERROR_NEW_CODE: -5e4,
# HTTP_ERROR_NOT_PAY: 400877,
# HTTP_ERROR_WX_NOBIND: 400617,
# HTTP_ERROR_JYCODE: 400857

class legod(object):
    def __init__(self, first, filedir="None"):
        self.version = "v2.3.0"
        self.pause_url = "https://webapi.leigod.com/api/user/pause"
        self.info_url = "https://webapi.leigod.com/api/user/info"
        self.key = "5C5A639C20665313622F51E93E3F2783"
        self.header = {
            # ':authority': 'webapi.nn.com',
            # ':method':'POST',
            # ':path':'/api/user/pause',
            # ':scheme': 'https',
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.96 Safari/537.36 Edg/88.0.705.53",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Connection": "keep-alive",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "DNT": "1",
            "Referer": "https://www.legod.com/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-site",
        }
        self.Dir = filedir
        self.stopp = False
        self.conf = self.load()
        print(
            """
***************************************************
*                                                 *
*                                                 *
*              雷神加速器自动暂停工具             *
*                     正在运行                    *
*                   作者:6yy66yy                  *
*   https://github.com/6yy66yy/legod-auto-pause   *
*                                                 *
*************************************************** 当前版本：%s"""
            % self.version
        )
    # 对密码生成md5进行判断
    def encrypt_password_in_config(self, password):
        """
        创建md5对象
        """
        # 已经md5加密过的密码
        if self.md5 == "1":
            print("密码已加密,无需再次加密")
            return password
        password = self.generate_md5(password)
        self.save_config_values({"md5": "1", "password": password})
        print("原密码已加密,已写入新的密码")
        return password

    def save_config_values(self, values):
        """逐行更新配置项，保留 config.ini 中的注释"""
        with open(self.configPath, encoding="utf-8-sig") as f:
            lines = f.readlines()
        newline = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
        seen = set()
        out = []
        for line in lines:
            match = re.match(r"^([ \t]*)([A-Za-z0-9_]+)([ \t]*=[ \t]*)(.*?)(\r?\n)?$", line)
            if match and match.group(2) in values:
                key = match.group(2)
                seen.add(key)
                out.append("%s%s%s%s%s" % (
                    match.group(1), key, match.group(3), str(values[key]), match.group(5) or ""
                ))
            else:
                out.append(line)
        for key, value in values.items():
            if key not in seen:
                if out and not out[-1].endswith(("\n", "\r")):
                    out[-1] += newline
                out.append("%s = %s%s" % (key, value, newline))
        with open(self.configPath, "w", encoding="utf-8", newline="") as f:
            f.writelines(out)
        for key, value in values.items():
            self.conf.set("config", key, str(value))

    def generate_md5(self, str):
        hl = hashlib.md5()
        # Tips
        # 此处必须声明encode
        # 否则报错为：hl.update(str)    Unicode-objects must be encoded before hashing
        hl.update(str.encode(encoding="utf-8"))
        return hl.hexdigest()


    def token_usable(self, token):
        """启动时检查 token。只有接口明确返回未登录才算不可用。"""
        try:
            response = requests.post(
                self.info_url,
                data={"account_token": token, "lang": "zh_CN", "os_type": 4},
                headers=self.header,
                timeout=8,
            )
            msg = response.json()
            return msg.get("code") != 400006 if isinstance(msg, dict) else True
        except Exception:
            return True

    def login(self, uname, password,getNewToken=False):
        """
        登录函数，当token无效的时候调用登录函数获取新的token

        Return:
            成功:True+新的token
            失败:False+错误信息
        """
        token = self.conf.get("config", "account_token")
        print("配置文件中的token为：%s"%token)
        print("检测参数getNewToken的值为：%s,token的值为%s"%(getNewToken,token))
        if not getNewToken and token != "null" and token != "":
            if self.token_usable(token):
                return True, token
            print("配置里的 token 不可用，重新登录")
        # 配置里 md5=1 时 password 已是摘要，网页密码框要明文，这种不填
        plain = "" if str(self.md5) == "1" else (password or "")
        token = loginView.get_account_token(userName=uname, password=plain)
        print("获取到的token为：%s"%token)
        if token == "null" or token == "":
            print("获取token失败，请在弹窗中登录后等待其自动关闭")
            return False, "获取token失败，请在弹窗中登录后等待其自动关闭"

        self.save_config_values({"account_token": token})
        return True, token
        # if uname == "" or password == "":
        #     return False
        # token = ""
        # # body={
        # #     'username':uname,
        # #     'password':self.genearteMD5(password),
        # #     'user_type':'0',
        # #     'src_channel':'guanwang',
        # #     'country_code':86,
        # #     'lang':'zh_CN',
        # #     'region_code':1,
        # #     'account_token':'null'}
        # body = {
        #     "account_token": "null",
        #     "country_code": 86,
        #     "lang": "zh_CN",
        #     "mobile_num": uname,
        #     "os_type": 4,
        #     "password": self.genearteMD5(password),
        #     "region_code": 1,
        #     "src_channel": "guanwang",
        #     "username": uname,
        # }
        # # 对请求体做签名
        # self.legod_sign(body)

        # r = requests.post(
        #     "https://webapi.leigod.com/api/auth/login/v1",
        #     data=body,
        #     headers=self.header,
        # )
        # msg = json.loads(r.text)
        # if msg["code"] == 0:
        #     token = msg["data"]["login_info"]["account_token"]
        #     return True, token
        # else:
        #     print(msg["msg"])
        #     return False, msg["msg"]

    def legod_sign(self, bodyToSign):
        """
        官方的“签名方法” 实际是对请求体转字符串后做了一个md5（流汗
        """
        bodyToSign["ts"] = int(time.time())
        str_to_sign = urlencode(sorted(bodyToSign.items())) + '&key=' + self.key
        print("sign:" + str_to_sign)
        bodyToSign["sign"] = self.generate_md5(str_to_sign)

    def get_token(self, payload) -> tuple:
        """重新登录并写入token到config.ini
        Returns
        --------
        :class:`bool`
           True 登录成功 False  登录失败
        :class:`str`
            登录成功返回新token，登录失败返回错误msg
        """
        result = self.login(self.uname, self.password, True)
        ok, token_or_err = result[0], result[1]
        if ok:
            print("原token失效,已写入新的token")
            payload["account_token"] = token_or_err
            return True, token_or_err
        return False, token_or_err

    def check_exsit(self):
        """
        查询进程中是否存在游戏列表中的进程
        """
        WMI = win32com.client.GetObject("winmgmts:")
        for i in self.applist:
            processCodeCov = WMI.ExecQuery(
                'select * from Win32_Process where Name like "%{}%"'.format(i + ".exe")
            )
            if len(processCodeCov) > 0:
                return "检测到{}".format(i)
        return False

    def get_account_info(self) -> tuple:
        """
        获取账号信息
        Returns
        --------
        :class:`tuple`
            (True,账号信息) or (False,错误信息)
        """
        payload = {
            "account_token": self.conf.get("config", "account_token"),
            "lang": "zh_CN",
            "os_type": 4,
        }
        try:
            for i in range(2):
                r = requests.post(self.info_url, data=payload, headers=self.header, timeout=8)
                msg = json.loads(r.text)
                # code:400006  msg: '账号未登录'说明token失效，需要重新登录获取token
                if msg.get("code") == 400006:
                    ok, token_or_err = self.get_token(payload)
                    if not ok:
                        return False, token_or_err
                    payload["account_token"] = token_or_err
                elif msg.get("code") == 0:
                    return True, msg["data"]
                else:
                    return False, msg.get("msg", "获取账号信息失败")
            return False, "获取账号信息失败"
        except Exception as e:
            return False, "获取账号信息失败:%s" % e

    def check_stop_status(self) -> bool:
        """
        通过账号信息判断是否暂停
        0:正常,1:暂停
        """
        ok, info = self.get_account_info()
        if not ok or not isinstance(info, dict):
            return False
        return info.get("pause_status_id") == 1

    def pause(self):
        """
        暂停加速,调用官网api

        Returns:
            官网返回的信息
        """
        # sessions=requests.session()
        # sessions.mount('https://webapi.nn.com', HTTP20Adapter())
        # r =sessions.post(url,data=payload,headers = header)
        i = 0
        token = self.conf.get("config", "account_token")
        print("暂停加速从配置文件中获取的token为：%s"%token)
        tmp_msg = ""
        while i < 3:
            i += 1
            payload = {
                "account_token": token,
                "lang": "zh_CN",
                "os_type": 4,
            }
            # todo: 如果有用户名密码，看看能不能自动填入
            if (
                token == "" and (self.uname == "" or self.password == "")
            ):
                print("没填用户名密码或者是token无效,获取新的token")
                ok, token_or_err = self.get_token(payload)
                if not ok:
                    return token_or_err or "获取token失败"
                token = token_or_err
                payload["account_token"] = token
                tmp_msg = "没填用户名密码或者是token无效,获取新的token"
            # 检查是否暂停，如果暂停则不再暂停
            if self.check_stop_status():
                tmp_msg = "已经暂停"
                print(tmp_msg)
                break
            # 状态检查可能已经刷新并写入了新 token，暂停请求要用刷新后的
            latest = self.conf.get("config", "account_token")
            if latest and latest != token:
                token = latest
                payload["account_token"] = token
            # 请求暂停
            response = requests.post(self.pause_url, data=payload, headers=self.header, timeout=8)
            if response.status_code == 403:
                try:
                    ok, token_or_err = self.login(self.uname, self.password, True)
                    if not ok:
                        return token_or_err or "获取token失败"
                    token = token_or_err
                    payload["account_token"] = token
                except Exception:
                    print("未知错误，可能是请求频繁或者是网址更新")
                    tmp_msg = "未知错误，可能是请求频繁或者是网址更新"
                    break
                continue
            msg = json.loads(response.text)
            print("暂停结果：", msg.get("msg", ""))
            if msg.get("code") != 400006:
                tmp_msg = msg.get("msg", "暂停请求完成")
                return tmp_msg
            else:
                ok, token_or_err = self.get_token(payload)
                # 获取token失败直接退出
                if not ok:
                    tmp_msg = token_or_err
                    break
                token = token_or_err
                payload["account_token"] = token
        return tmp_msg

    def load(self):
        """
        加载配置文件

            文件名:configfile(在文件头定义,默认为config.ini)

        Returns:
            conf元组
        """
        # 当前文件路径
        if __name__ == "__main__":
            proDir = os.path.dirname(sys.argv[0])
        elif self.Dir != "None":
            proDir = self.Dir
        else:
            e = Exception("调用此函数需要导入主函数所在路径")
            raise e
        # global appname,sec,uname,password,update,account_token,configPath,lepath,conf # 大概没用注释一下
        if isDebug:  # 在当前文件路径下查找.ini文件
            # print("debug模式开启,密码不加密传输")
            print("debug模式开启")
            print("当前加载配置为" + configfile)
        self.configPath = os.path.join(proDir, configfile)
        self.conf = configparser.ConfigParser()

        # 读取.ini文件
        self.conf.read(self.configPath, encoding="UTF-8-sig")
        # 捕获异常并打印错误信息
        try:
            # get()函数读取section里的参数值
            appname = self.conf.get("config", "games").replace(
                "，", ","
            )  # 先对字符串中的中文逗号进行替换
            self.sec = int(
                self.conf.get("config", "looptime")
            )  # 允许游戏关闭的时间（在此时间内切换游戏不会关闭加速器）单位：秒
            self.uname = self.conf.get("config", "uname")  # 用户名/手机号
            self.md5 = self.conf.get("config", "md5")  # 密码是否已经md5加密
            self.password = self.conf.get("config", "password")  # 密码
            self.update = int(
                self.conf.get("config", "update")
            )  # 检测时间，多少秒检测一次程序
            self.lepath = self.conf.get("config", "path").strip(
                '"'
            )  # 雷神路径,替换掉外部的\"

            self.applist = appname.split(",")  # 英文逗号分割成列表
            print("目前检测游戏列表:{}".format(appname))

            # account_token=login(self.uname,self.password)
            account_token = self.conf.get("config", "account_token")
            return self.conf
        except Exception as e:
            print("文件加载地址为" + self.configPath)
            print("配置文件加载失败,请检查配置文件是否正确")
            print(e)

    def detection(self):
        sw = 1
        while 1 == 1:
            game = self.check_exsit()
            if game:
                if sw == 1:
                    print(game)
                    sw = 0
            elif sw == 0:
                for i in range(1, self.sec):
                    game = self.check_exsit()
                    time.sleep(1)
                if game is False:
                    self.pause()
                sw = 1
            time.sleep(self.update)


# 常量定义区
## 是否为debug模式
isDebug = True if gettrace() else False
## 配置config文件名
configfile = "config.ini" if not isDebug else "config-dev.ini"

## 配置日志
# logging.basicConfig(filename='log.log')

if __name__ == "__main__":
    t = legod(True)
    t.login(t.uname,t.password)
    t.detection()
