"""Rezervasyon son gün hatırlatmaları: Web Push + Vercel Blob (şifreli) kayıt.

Her kullanıcı için tek dosya: push/<hmac(öğrenci no)>.bin  (Fernet ile şifreli JSON)
  {"abonelikler": [push subscription...], "acik": [iso...], "rez": [iso...], "guncel": ts}
Rezervasyon son günü: D tarihi için D-3 (sitenin kuralı).
"""
import base64
import hashlib
import hmac
import json
import os
import time
from datetime import date, timedelta

import requests

BLOB = "https://blob.vercel-storage.com"
SON_GUN_FARK = 3  # D günü için en geç D-3'te rezervasyon yapılabiliyor
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık"]


def aktif():
    return bool(os.environ.get("BLOB_READ_WRITE_TOKEN") and os.environ.get("VAPID_PRIVATE")
                and os.environ.get("VAPID_PUBLIC") and len(_sir()) >= 32)


def acik_anahtar():
    return os.environ.get("VAPID_PUBLIC", "")


def _sir():
    return os.environ.get("SECRET_KEY", "")


def _fernet():
    from cryptography.fernet import Fernet
    k = hashlib.sha256(("yemekhane-bildirim:" + _sir()).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(k))


def kimlik(ogrenci_no):
    return hmac.new(_sir().encode(), ("ogr:" + ogrenci_no).encode(), hashlib.sha256).hexdigest()[:32]


def _h(**ek):
    h = {"authorization": "Bearer " + os.environ["BLOB_READ_WRITE_TOKEN"], "x-api-version": "11"}
    h.update(ek)
    return h


def _yol(uid):
    return f"push/{uid}.bin"


def _listele():
    out, cursor = [], None
    while True:
        p = {"prefix": "push/", "limit": 1000}
        if cursor:
            p["cursor"] = cursor
        r = requests.get(BLOB + "/", headers=_h(), params=p, timeout=20)
        r.raise_for_status()
        j = r.json()
        out += j.get("blobs", [])
        if not j.get("hasMore"):
            return out
        cursor = j.get("cursor")


def _oku_url(url, surum=""):
    r = requests.get(url, params={"v": surum} if surum else None, timeout=20)
    r.raise_for_status()
    return json.loads(_fernet().decrypt(r.content))


def oku(uid):
    for b in _listele():
        if b["pathname"] == _yol(uid):
            try:
                return _oku_url(b["url"], b.get("uploadedAt", ""))
            except Exception:
                return None
    return None


def yaz(uid, veri):
    veri["guncel"] = time.time()
    r = requests.put(BLOB + "/", params={"pathname": _yol(uid)}, timeout=20,
                     headers=_h(**{"x-add-random-suffix": "0", "x-allow-overwrite": "1",
                                   "x-content-type": "application/octet-stream",
                                   "x-cache-control-max-age": "60"}),
                     data=_fernet().encrypt(json.dumps(veri).encode()))
    r.raise_for_status()


def sil(uid):
    for b in _listele():
        if b["pathname"] == _yol(uid):
            requests.post(BLOB + "/delete", headers=_h(**{"content-type": "application/json"}),
                          data=json.dumps({"urls": [b["url"]]}), timeout=20)


def hepsi():
    for b in _listele():
        uid = b["pathname"][len("push/"):-len(".bin")]
        try:
            yield uid, _oku_url(b["url"], b.get("uploadedAt", ""))
        except Exception:
            continue


# ---------------- push ----------------
class AbonelikBitti(Exception):
    pass


def gonder(abonelik, baslik, govde, url="/"):
    from pywebpush import WebPushException, webpush
    try:
        webpush(abonelik, json.dumps({"title": baslik, "body": govde, "url": url}),
                vapid_private_key=os.environ["VAPID_PRIVATE"],
                vapid_claims={"sub": "https://yemekhane-woad.vercel.app"}, ttl=12 * 3600, timeout=20)
    except WebPushException as e:
        kod = getattr(e.response, "status_code", None)
        if kod in (404, 410):
            raise AbonelikBitti() from e
        raise


# ---------------- hatırlatma mantığı ----------------
def son_gun(d):
    return d - timedelta(days=SON_GUN_FARK)


def eksik_gunler(veri, bugun, kac_gun_sonra_son):
    """Son günü (bugün + kac_gun_sonra_son) olan, açık ama rezervasyonsuz günler."""
    hedef = bugun + timedelta(days=kac_gun_sonra_son)
    rez = set(veri.get("rez", []))
    out = []
    for iso in veri.get("acik", []):
        d = date.fromisoformat(iso)
        if son_gun(d) == hedef and iso not in rez:
            out.append(d)
    return sorted(out)


def etiket(d):
    return f"{d.day} {AYLAR[d.month - 1]} {GUNLER[d.weekday()]}"


def mesaj(gunler, ne_zaman):
    liste = ", ".join(etiket(d) for d in gunler)
    if ne_zaman == "bugun":
        return "Bugün son gün!", f"{liste} için rezervasyonun yok. Bugün yapmazsan kapanacak."
    return "Yarın son gün", f"{liste} için rezervasyonun yok. Son gün yarın."


# ---------------- menü arşivi (herkese açık yemek listesi, şifresiz) ----------------
_ARSIV = {}
_ARSIV_TTL = 600


def _arsiv_dosya():
    import estu
    return os.path.join(estu.DIR, "menu_arsiv.json")


def menu_arsivi(ym):
    """ym='2026-12' → {"9": [menuler...], ...}"""
    v = _ARSIV.get(ym)
    if v and time.time() - v[0] < _ARSIV_TTL:
        return v[1]
    veri = {}
    try:
        if os.environ.get("BLOB_READ_WRITE_TOKEN"):
            r = requests.get(BLOB + "/", headers=_h(), params={"prefix": f"menu/{ym}.json"}, timeout=15)
            r.raise_for_status()
            for b in r.json().get("blobs", []):
                if b["pathname"] == f"menu/{ym}.json":
                    veri = requests.get(b["url"], params={"v": b.get("uploadedAt", "")}, timeout=15).json()
        elif os.path.exists(_arsiv_dosya()):
            veri = json.load(open(_arsiv_dosya())).get(ym, {})
    except Exception:
        veri = (v or (0, {}))[1]
    _ARSIV[ym] = (time.time(), veri)
    return veri


def menu_arsivle(ym, yeni):
    eski = menu_arsivi(ym)
    if all(eski.get(k) == m for k, m in yeni.items()):
        return
    birlesik = {**eski, **yeni}
    try:
        if os.environ.get("BLOB_READ_WRITE_TOKEN"):
            requests.put(BLOB + "/", params={"pathname": f"menu/{ym}.json"}, timeout=15,
                         headers=_h(**{"x-add-random-suffix": "0", "x-allow-overwrite": "1",
                                       "x-content-type": "application/json", "x-cache-control-max-age": "60"}),
                         data=json.dumps(birlesik, ensure_ascii=False).encode()).raise_for_status()
        else:
            hepsi_ = json.load(open(_arsiv_dosya())) if os.path.exists(_arsiv_dosya()) else {}
            hepsi_[ym] = birlesik
            with open(_arsiv_dosya(), "w") as f:
                json.dump(hepsi_, f, ensure_ascii=False)
        _ARSIV[ym] = (time.time(), birlesik)
    except Exception:
        pass
