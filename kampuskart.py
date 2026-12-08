#!/usr/bin/env python3
"""ESTÜ Kampüs Kart kişisel istemcisi.

Adımlar:
  python3 kampuskart.py captcha              -> captcha.png indirir
  python3 kampuskart.py login NO CAPTCHA     -> SMS kodu gönderilir
  python3 kampuskart.py auto NO              -> captcha'yı sesle kendisi çözer
  python3 kampuskart.py sms KOD              -> oturum açılır
  python3 kampuskart.py get /Yol             -> giriş sonrası sayfayı çeker
Oturum çerezleri session.json'da tutulur.
"""
import json
import os
import re
import sys

import requests

BASE = "https://yemekhane.eskisehir.edu.tr"
DIR = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(DIR, "session.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def load():
    s = requests.Session()
    s.headers["User-Agent"] = UA
    st = {}
    if os.path.exists(STATE):
        st = json.load(open(STATE))
        s.cookies.update(st.get("cookies", {}))
    return s, st


def save(s, st):
    st["cookies"] = s.cookies.get_dict()
    with open(STATE, "w") as f:
        json.dump(st, f)
    os.chmod(STATE, 0o600)


def token(html):
    m = re.search(r'name="__RequestVerificationToken" type="hidden" value="([^"]+)"', html)
    return m.group(1) if m else None


def cmd_captcha(s, st):
    s.cookies.clear()
    r = s.get(BASE + "/User/Login")
    st["token"] = token(r.text)
    img = s.get(BASE + "/Captcha/CaptchaImage", params={"I": "0.5"})
    path = os.path.join(DIR, "captcha.png")
    open(path, "wb").write(img.content)
    print(path)


def cmd_login(s, st, no, captcha):
    data = {
        "__RequestVerificationToken": st.get("token", ""),
        "LOGIN_FIELD": "SICILNO",
        "SICILNO": no,
        "TCKIMLIKNO": "",
        "EPOSTA": "",
        "SIFRE": "",
        "CAPTCHA": captcha,
    }
    r = s.post(BASE + "/User/LoginControl", files={k: (None, v) for k, v in data.items()},
               headers={"X-Requested-With": "XMLHttpRequest", "Referer": BASE + "/User/Login"})
    print(r.status_code, r.text[:500])


def cmd_sms(s, st, code):
    r = s.post(BASE + "/User/CheckSmsCode", data={"SmsDogrulamaKodu": code},
               headers={"X-Requested-With": "XMLHttpRequest", "Referer": BASE + "/User/Login"})
    print(r.status_code, r.text[:500])


def cmd_auto(s, st, no):
    import estu
    c = estu.Client()
    durum, msg = c.auto_login(no)
    s.cookies.clear()
    s.cookies.update(c.s.cookies)
    print(durum, msg)


def cmd_get(s, st, path):
    r = s.get(BASE + path)
    print(r.status_code, r.url, file=sys.stderr)
    sys.stdout.write(r.text)


if __name__ == "__main__":
    s, st = load()
    c, args = sys.argv[1], sys.argv[2:]
    {"captcha": cmd_captcha, "login": cmd_login, "auto": cmd_auto, "sms": cmd_sms, "get": cmd_get}[c](s, st, *args)
    save(s, st)
