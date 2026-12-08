#!/usr/bin/env python3
"""Yemekhane yardımcı uygulaması.  Çalıştır: python3 run.py  ->  http://127.0.0.1:5055"""
import hmac
from urllib.parse import urlsplit
import os
import secrets
import threading
import time
from collections import OrderedDict
from datetime import date, timedelta

import base64
import contextvars
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("TZ", "Europe/Istanbul")
if hasattr(time, "tzset"):
    time.tzset()

from flask import Flask, Response, g, redirect, render_template, request, session, url_for
from werkzeug.local import LocalProxy
from jinja2 import DictLoader

import bildirim
import estu
import ui
from sablonlar import TPL

app = Flask(__name__)
app.jinja_loader = DictLoader(TPL)
app.jinja_env.autoescape = True  # şablon adları .html değil, otomatik kaçış elle açılır
app.jinja_env.filters["trtitle"] = ui.tr_title
# Vercel gibi sunucusuz ortamda (VERCEL=1) disk/arka plan yok: okul sitesi oturumu şifreli çerezde tutulur.
SUNUCUSUZ = bool(os.environ.get("VERCEL"))
_tek_istemci = None if SUNUCUSUZ else estu.Client()
client = LocalProxy(lambda: g.istemci if SUNUCUSUZ else _tek_istemci)
lock = threading.Lock()

RESMI = "https://yemekhane.eskisehir.edu.tr"
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]

# ---------------- uygulama şifresi ----------------
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")
if os.environ.get("SECRET_KEY"):
    app.secret_key = os.environ["SECRET_KEY"]
else:
    _key_file = os.path.join(estu.DIR, ".secret_key")
    if not os.path.exists(_key_file):
        with open(_key_file, "w") as _f:
            _f.write(secrets.token_hex(32))
        os.chmod(_key_file, 0o600)
    app.secret_key = open(_key_file).read().strip()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30)


# ---------------- sunucusuz mod: şifreli oturum çerezi ----------------
OTURUM_CEREZI = "ys"
OTURUM_OMRU = 60 * 60 * 24 * 30


def _fernet():
    from cryptography.fernet import Fernet
    anahtar = hashlib.sha256(("yemekhane-oturum:" + app.secret_key).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(anahtar))


@app.before_request
def _istemci_yukle():
    if not SUNUCUSUZ or request.endpoint in ("css_dosyasi", "sw", "manifest", "ikon", "cron"):
        return None
    st = {}
    ham = request.cookies.get(OTURUM_CEREZI)
    if ham:
        try:
            st = json.loads(_fernet().decrypt(ham.encode(), ttl=OTURUM_OMRU))
        except Exception:
            st = {}
    g.istemci = estu.Client(state=st)
    g.ilk_durum = json.dumps(st, sort_keys=True)
    return None


@app.after_request
def _istemci_kaydet(resp):
    if SUNUCUSUZ and "istemci" in g:
        g.istemci.save()
        yeni = json.dumps(g.istemci.st, sort_keys=True)
        if yeni != g.ilk_durum:
            resp.set_cookie(OTURUM_CEREZI, _fernet().encrypt(yeni.encode()).decode(), max_age=OTURUM_OMRU,
                            secure=True, httponly=True, samesite="Lax")
    return resp


# ---------------- önbellek ----------------
CACHE = {}
TTL = 150          # sn: bu süreden eski veri yeniden çekilir
YENILEME = 100     # sn: arka planda tazeleme aralığı


def _uid():
    """Önbelleği kişiye ayırır (sunucusuz modda birden çok tarayıcı olabilir)."""
    if not SUNUCUSUZ:
        return ""
    c = client.st.get("cookies", {})
    return hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:16]


def cached(key, fn, force=False):
    """lock içinde çağrılmalı."""
    key = (_uid(), key)
    now = time.time()
    v = CACHE.get(key)
    if v and not force and now - v[0] < TTL:
        return v[1]
    val = fn()
    if len(CACHE) > 300:
        CACHE.clear()
    CACHE[key] = (now, val)
    return val


def kart_al(force=False):
    return cached("kart", client.card, force)


def paralel(*fns):
    """Okul sitesine giden bağımsız istekleri aynı anda yapar (istek bağlamı korunur)."""
    if len(fns) == 1:
        return [fns[0]()]
    with ThreadPoolExecutor(max_workers=len(fns)) as havuz:
        isler = [havuz.submit(contextvars.copy_context().run, f) for f in fns]
        return [i.result() for i in isler]


def _takvim_guvenli(yil, ay):
    try:
        return client.takvim(yil, ay)
    except estu.LoggedOut:
        raise
    except Exception:
        return {"menu": {}, "rez": []}


def sayfa_al(ay=0, force=False):
    ay = int(ay)

    def getir():
        # Ay sırası bugünkü aydan başlıyor; takvimi tahminle aynı anda çek, tutmazsa düzelt.
        bugun = date.today()
        t_yil, t_ay = bugun.year + (bugun.month - 1 + ay) // 12, (bugun.month - 1 + ay) % 12 + 1
        s, takvim = paralel(lambda: client.reservation_page(ay), lambda: _takvim_guvenli(t_yil, t_ay))
        etik = dict(s["aylar"]).get(s["secili_ay"])
        if etik and ay_yil(etik) != (t_yil, t_ay):
            takvim = _takvim_guvenli(*ay_yil(etik))
        return takvim_birlestir(s, takvim)
    return cached(("sayfa", ay), getir, force)


def _secenek_guvenli(y, m, yem):
    try:
        return cached(("secenek", y, m, yem), lambda: client.options(y, m, yem))
    except estu.LoggedOut:
        raise
    except Exception:
        return None


def _sayfa_guvenli(ay, force=False):
    try:
        return sayfa_al(ay, force)
    except estu.LoggedOut:
        raise
    except Exception:
        return None


def takvim_birlestir(s, takvim):
    """Rezervasyon sayfası kapanan günlerin menüsünü ve rezervasyonlarını göstermiyor;
    ana sayfa takviminde olanlarla tamamlar."""
    for g in s["gunler"]:
        if not g["menuler"] and takvim["menu"].get(g["gun"]):
            g["menuler"] = takvim["menu"][g["gun"]]
    var = {(r["tarih"], r["yer"]) for r in s["rezervasyonlar"]}
    for r in takvim["rez"]:
        if (r["tarih"], r["yer"]) not in var:
            s["rezervasyonlar"].append(r)
    return s


def temizle():
    u = _uid()
    for k in [k for k in CACHE if k[0] == u]:
        del CACHE[k]


CSS_SURUM = str(abs(hash(ui.CSS)) % 10 ** 8)


@app.route("/app.css")
def css_dosyasi():
    return Response(ui.CSS, mimetype="text/css", headers={"Cache-Control": "public, max-age=31536000, s-maxage=31536000, immutable"})


@app.context_processor
def _ctx():
    return {"css_surum": CSS_SURUM, "ic": ui.ic, "kic": ui.kic, "IC": ui.IC, "KAT_AD": ui.KAT_AD, "AYLAR": AYLAR,
            "resmi": RESMI}


def mesaj(baslik, err="", ok=""):
    return render_template("mesaj", baslik=baslik, err=err, ok=ok)


@app.before_request
def _ayni_kaynak():
    """POST isteklerinde başka siteden gelen formları reddet (CSRF)."""
    if request.method != "POST" or request.endpoint == "cron":
        return None
    kaynak = request.headers.get("Origin") or request.headers.get("Referer")
    if kaynak and urlsplit(kaynak).netloc != request.host:
        return Response("Geçersiz istek kaynağı.", status=403)
    return None


@app.before_request
def _kilit_kontrol():
    if not APP_PASSWORD or request.endpoint in ("kilit", "css_dosyasi", "sw", "manifest", "ikon", "cron") or session.get("ok"):
        return None
    return redirect(url_for("kilit", next=request.path))


@app.route("/kilit", methods=["GET", "POST"])
def kilit():
    err = ""
    if request.method == "POST":
        if hmac.compare_digest(request.form.get("sifre", ""), APP_PASSWORD):
            session.permanent = True
            session["ok"] = True
            nxt = request.args.get("next", "/")
            u = urlsplit(nxt)
            guvenli = nxt.startswith("/") and "\\" not in nxt and not u.scheme and not u.netloc
            return redirect(nxt if guvenli else "/")
        time.sleep(1.5)
        err = "Şifre yanlış."
    return render_template("kilit", err=err, alt="Devam etmek için uygulama şifresini gir.")


@app.route("/kilitle", methods=["POST"])
def kilitle():
    session.clear()
    return redirect(url_for("kilit"))


# ---------------- veri hazırlama ----------------
def ay_yil(label):
    yil, ad = [x.strip() for x in label.split("-")]
    return int(yil), AYLAR.index(ad) + 1


def tl(u):
    return u.replace(" TL", " ₺").replace(".", ",")


def rez_listesi(s, *ekler):
    out, gorulen = [], set()
    kayitlar = [r for x in (s, *ekler) if x for r in x["rezervasyonlar"]]
    for r in kayitlar:
        if (r["tarih"], r["yer"]) in gorulen:
            continue
        gorulen.add((r["tarih"], r["yer"]))
        d = date.fromisoformat(r["tarih"])
        yer, _, ogun = r["yer"].partition(" / ")
        out.append({**r, "d": d, "ogun": ogun.replace(" Yemeği", "") or yer,
                    "yerad": yer.replace(" Yemekhanesi", ""), "ucret_tl": tl(r["ucret"])})
    out.sort(key=lambda r: (r["d"], 0 if "Öğle" in r["ogun"] else 1))
    gun = OrderedDict()
    for r in out:
        gun.setdefault(r["tarih"], []).append(r)
    return out, gun


def arama_metni(t):
    return t.replace("İ", "i").replace("I", "ı").lower()


def menu_gunleri(s, rez_gun):
    today = date.today()
    etik = dict(s["aylar"]).get(s["secili_ay"])
    yil, ayno = ay_yil(etik) if etik else (today.year, today.month)
    gunler = []
    for g in s["gunler"]:
        if not g["menuler"]:
            continue
        d = date(yil, ayno, g["gun"])
        yem = []
        for m in g["menuler"]:
            for i, y in enumerate(m["yemekler"]):
                yem.append({**y, "kat": ui.kategori(y["ad"], i)})
        rez = rez_gun.get(d.isoformat(), [])
        ogunler = [{"ad": ad, "kat": kat, "r": next((r for r in rez if r["ogun"].startswith(ad)), None)}
                   for ad, kat in (("Öğle", "ogle"), ("Akşam", "aksam"))]
        gunler.append({"d": d, "iso": d.isoformat(), "bugun": d == today, "gecmis": d < today,
                       "kisa": KISA[d.weekday()], "gun_adi": GUNLER[d.weekday()], "yemekler": yem,
                       "kcal": sum(y["kcal"] or 0 for y in yem),
                       "ozet": " · ".join(ui.tr_title(y["ad"]) for y in yem[:3]),
                       "ara": arama_metni(" ".join(y["ad"] + " " + (y["icerik"] or "") for y in yem)),
                       "rez": [r["ogun"] for r in rez], "ogunler": ogunler,
                       "kapali": bildirim.son_gun(d) < today})
    return gunler


def bekleyen_sepet(s):
    oz = s.get("ozet", {})
    if oz.get("Rezervasyon Adet", "0") in ("", "0"):
        return None
    top = oz.get("Rezervasyon Toplam", "")
    return {"adet": oz["Rezervasyon Adet"], "toplam": top, "ucretsiz": top in ("0.00", "0,00")}


def gun_adi_kisa(d, today):
    if d == today:
        return "Bugün"
    if d == today + timedelta(days=1):
        return "Yarın"
    return f"{d.day} {AYLAR[d.month - 1]}"


# ---------------- sekmeler ----------------
@app.route("/")
def home():
    today = date.today()
    try:
        with lock:
            yenile = request.args.get("yenile") == "1"
            # Gelecek ayı da gerekiyorsa (ay sonu / bildirimler açık) aynı anda çek.
            ikinci = bool(client.st.get("bildirim")) or today.day >= 22
            isler = [lambda: kart_al(yenile), lambda: sayfa_al(0, yenile)]
            if ikinci:
                isler.append(lambda: _sayfa_guvenli(1, yenile))
            kart, s0, *s1 = paralel(*isler)
            s1 = s1[0] if s1 else None
            gunler0 = menu_gunleri(s0, {})
            if s1 is None and len(s0["aylar"]) > 1 and len([g for g in gunler0 if not g["gecmis"]]) < 6:
                s1 = sayfa_al(int(s0["aylar"][1][0]), yenile)
            rez, rez_gun = rez_listesi(s0, s1)
            gunler = menu_gunleri(s0, rez_gun)
            if s1 and len([g for g in gunler if not g["gecmis"]]) < 6:
                gunler += menu_gunleri(s1, rez_gun)
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    son_uyari = son_gun_uyarisi(gunler, today)
    bildirim_guncelle(gunler, rez_gun, s0)
    gorunen = [g for g in gunler if not g["gecmis"]] or gunler[-7:]
    iso = request.args.get("gun", "")
    secili = (next((g for g in gorunen if g["iso"] == iso), None)
              or (gorunen[0] if gorunen else None))
    yaklasan = [r for r in rez if r["d"] >= today]
    sir = None
    if yaklasan:
        r = yaklasan[0]
        sir = {"gun": gun_adi_kisa(r["d"], today), "ogun": r["ogun"], "yer": r["yerad"]}
    odeme_ok = request.args.get("odeme") == "ok"
    return render_template("home", tab="home", kart=kart, gunler=gorunen, secili=secili, siradaki=sir,
                           bekleyen=None if odeme_ok else bekleyen_sepet(s0), odeme_ok=odeme_ok, son_uyari=son_uyari,
                           bugun_etiket=f"{today.day} {AYLAR[today.month - 1]} {GUNLER[today.weekday()]}")


def son_gun_uyarisi(gunler, today):
    """Son günü bugün/yarın olan, açık ama rezervasyonsuz günler."""
    bugun, yarin = [], []
    for g in gunler:
        if g["rez"] or g["gecmis"]:
            continue
        sg = bildirim.son_gun(g["d"])
        if sg == today:
            bugun.append(g)
        elif sg == today + timedelta(days=1):
            yarin.append(g)
    if not (bugun or yarin):
        return None
    return {"bugun": bugun, "yarin": yarin, "ilk": (bugun or yarin)[0]["iso"]}


def bildirim_guncelle(gunler, rez_gun, s0):
    """Bildirim açıksa açık/rezervasyonlu günlerin özetini sunucudaki kayda yazar (cron bunu kullanır)."""
    if not client.st.get("bildirim") or not bildirim.aktif() or not client.st.get("onayli_no"):
        return
    try:
        tum = list(gunler)
        gorulen = {g["iso"] for g in tum}
        for ay, _etiket in s0["aylar"]:
            if ay != s0["secili_ay"]:
                for g in menu_gunleri(sayfa_al(int(ay)), rez_gun):
                    if g["iso"] not in gorulen:
                        tum.append(g)
        rez_hepsi = set(rez_gun)
        for ay, _etiket in s0["aylar"]:
            if ay != s0["secili_ay"]:
                rez_hepsi |= set(rez_listesi(sayfa_al(int(ay)))[1])
        acik = sorted(g["iso"] for g in tum if not g["gecmis"])
        rez = sorted(i for i in rez_hepsi if i >= date.today().isoformat())
        ozet = hashlib.sha256(json.dumps([acik, rez]).encode()).hexdigest()[:16]
        if client.st.get("bildirim_ozet") == ozet:
            return
        uid = bildirim.kimlik(client.st["onayli_no"])
        veri = bildirim.oku(uid) or {"abonelikler": []}
        if not veri.get("abonelikler"):
            client.st["bildirim"] = False
            return
        veri.update(acik=acik, rez=rez)
        bildirim.yaz(uid, veri)
        client.st["bildirim_ozet"] = ozet
    except estu.LoggedOut:
        raise
    except Exception:
        pass


@app.route("/menu")
def menu():
    ay = request.args.get("ay", "0")
    try:
        with lock:
            s = sayfa_al(int(ay) if ay.isdigit() else 0)
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    _rez, rez_gun = rez_listesi(s)
    gunler = menu_gunleri(s, rez_gun)
    if s["secili_ay"] == "0":
        gunler = [g for g in gunler if not g["gecmis"]] or gunler
    for g in gunler:
        g["ac"] = g["bugun"]
    if gunler and not any(g["ac"] for g in gunler):
        gunler[0]["ac"] = True
    return render_template("menu", tab="menu", gunler=gunler, aylar=s["aylar"], secili_ay=s["secili_ay"])


@app.route("/rezervasyonlar")
def rezervasyonlar():
    gecmis_mod = request.args.get("t") == "gecmis"
    try:
        with lock:
            s = sayfa_al(0)
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    rez, rez_gun = rez_listesi(s)
    today = date.today()
    hafta0 = today - timedelta(days=today.weekday())
    tarihler = [t for t in rez_gun if (date.fromisoformat(t) < today) == gecmis_mod]
    if gecmis_mod:
        tarihler = list(reversed(tarihler))[:40]
    gruplar = OrderedDict()
    for t in tarihler:
        items = rez_gun[t]
        d = date.fromisoformat(t)
        fark = (d - hafta0).days // 7
        if not gecmis_mod and fark == 0:
            grup = "Bu hafta"
        elif not gecmis_mod and fark == 1:
            grup = "Gelecek hafta"
        else:
            bas = d - timedelta(days=d.weekday())
            son = bas + timedelta(days=6)
            grup = f"{bas.day} {AYLAR[bas.month - 1]} – {son.day} {AYLAR[son.month - 1]}"
        toplam, bilinen = 0.0, any(r["ucret"] for r in items)
        for r in items:
            try:
                toplam += float(r["ucret"].split()[0].replace(",", "."))
            except (ValueError, IndexError):
                pass
        og = " + ".join(r["ogun"].lower() for r in items)
        gruplar.setdefault(grup, []).append({
            "d": d, "kisa": KISA[d.weekday()], "kayitlar": items, "yer": items[0]["yerad"],
            "ogunler": og[:1].upper() + og[1:],
            "toplam": ("iptal süresi geçti" if not bilinen else "ücretsiz" if toplam == 0
                       else f"{toplam:.2f} ₺".replace(".", ","))})
    return render_template("rez", tab="rez", gruplar=gruplar, gecmis_mod=gecmis_mod,
                           yaklasan_sayi=len([r for r in rez if r["d"] >= today]))


@app.route("/hesap")
def hesap():
    try:
        with lock:
            kart = kart_al()
            if not kart.get("ad"):
                sayfa_al(0)
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    return render_template("hesap", tab="hesap", kart=kart, kilitli=bool(APP_PASSWORD),
                           vapid=bildirim.acik_anahtar() if bildirim.aktif() else "", bildirim_acik=bool(client.st.get("bildirim")))


# ---------------- giriş (öğrenci no + resimdeki kod) ----------------
@app.route("/giris", methods=["GET", "POST"])
def giris():
    err, sms = "", False
    if request.method == "POST":
        with lock:
            if "sms" in request.form:
                ok, err = client.sms(request.form["sms"].strip())
                temizle()
                if ok:
                    client.st["onayli_no"] = client.st.get("bekleyen_no", "")
                    return redirect(url_for("home"))
                sms = True
            else:
                no = request.form.get("no", "").strip() or client.st.get("no", "")
                client.st["no"] = no
                ok, err, sms = client.login(no, request.form.get("captcha", "").strip())
                temizle()
                if ok:
                    client.st["bekleyen_no"] = no
                if ok and not sms:
                    client.st["onayli_no"] = no
                    return redirect(url_for("home"))
    return render_template("login", err=err, sms=sms, no=client.st.get("no", ""), t=str(time.time()),
                           alt="Eskişehir Teknik Üniversitesi")


@app.route("/captcha.png")
def captcha():
    with lock:
        png = client.new_captcha()
    return Response(png, mimetype="image/png", headers={"Cache-Control": "no-store"})


@app.route("/cikis", methods=["POST"])
def cikis():
    with lock:
        client.logout()
        client.st.pop("onayli_no", None)
        client.st.pop("bekleyen_no", None)
        temizle()
    return redirect(url_for("giris"))


# ---------------- rezervasyon ----------------
def ay_listesi(s):
    out = []
    for _v, label in s.get("aylar", []):
        try:
            out.append(ay_yil(label))
        except (ValueError, IndexError):
            continue
    if not out:
        t = date.today()
        out = [(t.year, t.month)]
    return out


def ogun_listesi(o):
    out = []
    for vid, ad in o["ogunler"]:
        parca = ad.split()
        saat = parca[-1] if parca and "-" in parca[-1] else ""
        out.append((vid, ad.replace(" Yemeği", "").replace(saat, "").strip(), saat.replace("-", "–")))
    return out


@app.route("/rezervasyon/yeni")
def rez_yeni():
    y = request.args.get("y", type=int)
    m = request.args.get("m", type=int)
    yem = request.args.get("yem", type=int)
    og = request.args.get("ogun", 0, type=int)
    og_ad = request.args.get("og", "")
    sec = request.args.get("sec", "")
    if sec and y is None:
        try:
            _d = date.fromisoformat(sec)
            y, m = _d.year, _d.month
        except ValueError:
            sec = ""
    if yem is None:
        yem = int(client.st.get("son_yem", 0) or 0)
    try:
        with lock:
            # Ay verilmediyse ilk ay (bu ay) varsayılır; sayfa ve seçenekler aynı anda çekilir.
            if y is None or m is None:
                y, m = date.today().year, date.today().month
            ty, tm = y, m
            s, o = paralel(lambda: sayfa_al(0), lambda: _secenek_guvenli(ty, tm, yem))
            aylar = ay_listesi(s)
            if (y, m) not in aylar:
                y, m = aylar[0]
                o = None
            if o is None:
                o = cached(("secenek", y, m, yem), lambda: client.options(y, m, yem))
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    except estu.ReservationError as e:
        return mesaj("Rezervasyon yap", err=str(e))
    ogunler = ogun_listesi(o)
    if yem and not og and og_ad:
        og = next((vid for vid, ad, _s in ogunler if ad.startswith(og_ad)), 0)
    ogun_ad = next((ad for vid, ad, _s in ogunler if vid == og), "")
    _rez, rez_gun = rez_listesi(s)
    today = date.today()
    gunler = []
    for d in o["gunler"]:
        dt = date(y, m, d)
        if dt < today:
            continue
        var = bool(ogun_ad) and any(r["ogun"].startswith(ogun_ad) for r in rez_gun.get(dt.isoformat(), []))
        gunler.append({"d": dt, "iso": dt.isoformat(), "kisa": KISA[dt.weekday()], "var": var})
    return render_template("yeni", y=y, m=m, yem=yem, og=og, sec=sec, aylar=aylar,
                           yemekhaneler=o["yemekhaneler"], ogunler=ogunler, gunler=gunler)


@app.route("/rezervasyon/sepet", methods=["POST"])
def rez_sepet():
    f = request.form
    try:
        y, m, yem, og = (int(f[k]) for k in ("y", "m", "yem", "ogun"))
        gunler = sorted({int(d) for d in f.getlist("d")})
    except (KeyError, ValueError):
        return mesaj("Rezervasyon yap", err="Eksik seçim.")
    try:
        with lock:
            o = cached(("secenek", y, m, yem), lambda: client.options(y, m, yem))
            temizle()
            cart = client.cart_add_many(y, m, gunler, yem, og)
            client.st["son_yem"] = yem
            client.save()
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    except estu.ReservationError as e:
        return mesaj("Rezervasyon yap", err=str(e))
    ogun_ad = next((ad for vid, ad, _s in ogun_listesi(o) if vid == og), "")
    etik = [f"{d} {KISA[date(y, m, d).weekday()]}" for d in gunler]
    return render_template("onay", baslik="Onayla", geri=url_for("rez_yeni", y=y, m=m, yem=yem, ogun=og),
                           yemekhane=dict(o["yemekhaneler"]).get(yem, ""), ogun=ogun_ad,
                           gunler=etik, tutar=cart["tutar"], ucretsiz=cart["tutar"] in ("0.00", "0,00"))


@app.route("/rezervasyon/ode", methods=["POST"])
def rez_ode():
    tutar = request.form.get("tutar", "")
    try:
        with lock:
            temizle()
            once = len(sayfa_al(0)["rezervasyonlar"])
            adet = len(client.cart()["items"])
            p = client.start_payment(tutar)
            client.st["odeme"] = {"t": time.time(), "once": once, "adet": adet, "son": 0, "durum": "bekliyor"}
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    except estu.ReservationError as e:
        return mesaj("Ödeme", err=str(e))
    return render_template("banka", baslik="Ödeme", action=p["action"], fields=p["fields"], tutar=p["tutar"])


@app.route("/api/odeme-durum")
def odeme_durum():
    """Ödeme bitti mi? Sepet boşalıp rezervasyon sayısı artınca 'tamam'."""
    ODEME = client.st.get("odeme")
    if not ODEME:
        return {"durum": "yok"}
    if time.time() - ODEME["t"] > 20 * 60:
        return {"durum": "zaman"}
    if ODEME["durum"] != "tamam" and time.time() - ODEME["son"] >= 3:
        try:
            with lock:
                ODEME["son"] = time.time()
                s = sayfa_al(0, force=True)
                kalan = s.get("ozet", {}).get("Rezervasyon Adet", "0")
                if kalan in ("", "0") and len(s["rezervasyonlar"]) >= ODEME["once"] + ODEME["adet"]:
                    ODEME["durum"] = "tamam"
                    CACHE.pop((_uid(), "kart"), None)
        except estu.LoggedOut:
            return {"durum": "giris"}
        except Exception:
            pass
    return {"durum": ODEME["durum"]}


@app.route("/rezervasyon/onayla", methods=["POST"])
def rez_onayla():
    try:
        with lock:
            temizle()
            client.cart_confirm_free()
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    except estu.NeedsPayment as e:
        return render_template("onay", baslik="Onayla", yemekhane="—", ogun="—", gunler=["sepetteki öğünler"],
                               tutar=str(e), ucretsiz=False, err="Sepet ücretli çıktı; ücretsiz olarak onaylanmadı.")
    except estu.ReservationError as e:
        return mesaj("Rezervasyon", err=str(e))
    return mesaj("Rezervasyon", ok="Rezervasyon yapıldı ✓")


@app.route("/rezervasyon/vazgec", methods=["POST"])
def rez_vazgec():
    try:
        with lock:
            temizle()
            client.cart_clear()
    except estu.LoggedOut:
        return redirect(url_for("giris"))
    return redirect(url_for("home"))


@app.route("/rezervasyon/iptal/<rid>", methods=["GET", "POST"])
def iptal(rid):
    a = request.values
    try:
        dt = date.fromisoformat(a.get("tarih", ""))
    except ValueError:
        return mesaj("İptal", err="Geçersiz tarih.")
    if request.method == "POST":
        try:
            with lock:
                temizle()
                client.cancel(rid, dt.year, dt.month, dt.day)
        except estu.LoggedOut:
            return redirect(url_for("giris"))
        except estu.ReservationError as e:
            return mesaj("İptal", err=str(e))
        return mesaj("İptal", ok=f"{dt.day} {AYLAR[dt.month - 1]} {a.get('ogun', '')} iptal edildi.")
    return render_template("iptal", baslik="Rezervasyonu iptal et", geri=url_for("rezervasyonlar"),
                           tarih=f"{dt.day} {AYLAR[dt.month - 1]} {GUNLER[dt.weekday()]}", iso=dt.isoformat(),
                           yer=a.get("yer", ""), ogun=a.get("ogun", ""), ucret=tl(a.get("ucret", "")))


@app.route("/api/ozet")
def api_ozet():
    try:
        with lock:
            kart = client.card()
            s = client.reservation_page(0)
    except estu.LoggedOut:
        return {"giris": False}, 401
    today = date.today().isoformat()
    return {"giris": True, "bakiye": kart["bakiye"],
            "rezervasyonlar": [r for r in s["rezervasyonlar"] if r["tarih"] >= today], "aylar": s["aylar"]}


# ---------------- bildirimler (PWA + Web Push) ----------------
SW_JS = """self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(_){d={title:'ESTÜ Yemekhane',body:e.data?e.data.text():''}}
 e.waitUntil(self.registration.showNotification(d.title||'ESTÜ Yemekhane',{body:d.body||'',icon:'/ikon-192.png',badge:'/ikon-192.png',
 tag:'yemekhane-son-gun',renotify:true,data:{url:d.url||'/'}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const u=(e.notification.data&&e.notification.data.url)||'/';
 e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{for(const c of l){if('focus' in c){c.navigate(u);return c.focus()}}
 return clients.openWindow(u)}))});
"""


@app.route("/sw.js")
def sw():
    return Response(SW_JS, mimetype="application/javascript",
                    headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@app.route("/manifest.webmanifest")
def manifest():
    m = {"name": "ESTÜ Yemekhane", "short_name": "ESTÜ Yemekhane", "start_url": "/", "scope": "/", "display": "standalone",
         "background_color": "#f2542d", "theme_color": "#f2542d", "lang": "tr",
         "icons": [{"src": "/ikon-192.png", "sizes": "192x192", "type": "image/png"},
                   {"src": "/ikon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    return Response(json.dumps(m), mimetype="application/manifest+json",
                    headers={"Cache-Control": "public, max-age=86400, s-maxage=86400"})


@app.route("/ikon-<int:boy>.png")
def ikon(boy):
    from ikonlar import IKON
    if boy not in IKON:
        return Response(status=404)
    return Response(IKON[boy], mimetype="image/png", headers={"Cache-Control": "public, max-age=604800, s-maxage=604800"})


PUSH_HOSTLARI = ("fcm.googleapis.com", "updates.push.services.mozilla.com", ".push.apple.com",
                 ".notify.windows.com")


def _push_adresi_gecerli(ep):
    u = urlsplit(str(ep))
    h = (u.hostname or "").lower()
    return u.scheme == "https" and any(h == p or (p.startswith(".") and h.endswith(p)) for p in PUSH_HOSTLARI)


def _bildirim_kullanici():
    # Formdan yazılan numaraya değil, okul sitesinde girişi tamamlanmış numaraya bağla.
    no = client.st.get("onayli_no")
    if not no or not bildirim.aktif():
        return None
    return bildirim.kimlik(no)


@app.route("/api/bildirim/abone", methods=["POST"])
def bildirim_abone():
    uid = _bildirim_kullanici()
    sub = request.get_json(silent=True) or {}
    if not uid or not _push_adresi_gecerli(sub.get("endpoint", "")) or not sub.get("keys"):
        return {"ok": False, "hata": "Önce giriş yap."}, 400
    try:
        with lock:
            sayfa_al(0)
    except estu.LoggedOut:
        return {"ok": False, "hata": "Oturum kapanmış, tekrar giriş yap."}, 401
    veri = bildirim.oku(uid) or {"abonelikler": []}
    veri["abonelikler"] = [a for a in veri.get("abonelikler", []) if a.get("endpoint") != sub["endpoint"]][-4:]
    veri["abonelikler"].append({"endpoint": sub["endpoint"], "keys": sub["keys"]})
    bildirim.yaz(uid, veri)
    client.st["bildirim"] = True
    client.st.pop("bildirim_ozet", None)
    return {"ok": True}


@app.route("/api/bildirim/iptal", methods=["POST"])
def bildirim_iptal():
    uid = _bildirim_kullanici()
    client.st["bildirim"] = False
    client.st.pop("bildirim_ozet", None)
    if not uid:
        return {"ok": True}
    ep = (request.get_json(silent=True) or {}).get("endpoint", "")
    veri = bildirim.oku(uid)
    if veri:
        veri["abonelikler"] = [a for a in veri.get("abonelikler", []) if ep and a.get("endpoint") != ep]
        if veri["abonelikler"]:
            bildirim.yaz(uid, veri)
            client.st["bildirim"] = True
        else:
            bildirim.sil(uid)
    return {"ok": True}


@app.route("/api/bildirim/test", methods=["POST"])
def bildirim_test():
    uid = _bildirim_kullanici()
    veri = bildirim.oku(uid) if uid else None
    if not veri or not veri.get("abonelikler"):
        return {"ok": False, "hata": "Bu hesapta açık bildirim yok."}, 400
    n = 0
    for a in veri["abonelikler"]:
        try:
            bildirim.gonder(a, "Bildirimler açık ✓", "Rezervasyonun olmayan bir günün son günü yaklaşınca haber vereceğim.")
            n += 1
        except Exception:
            pass
    return {"ok": n > 0, "adet": n}


@app.route("/api/cron/<ne>")
def cron(ne):
    """Vercel Cron: 'bugun' (sabah) → bugün son gün olanlar, 'yarin' (akşam) → yarın son gün olanlar."""
    gizli = os.environ.get("CRON_SECRET", "")
    if not gizli or not hmac.compare_digest(request.headers.get("Authorization", ""), "Bearer " + gizli):
        return {"ok": False}, 401
    if ne not in ("bugun", "yarin") or not bildirim.aktif():
        return {"ok": False}, 400
    today = date.today()
    fark = 0 if ne == "bugun" else 1
    gonderilen, kullanici = 0, 0
    for uid, veri in bildirim.hepsi():
        kullanici += 1
        gunler = bildirim.eksik_gunler(veri, today, fark)
        if not gunler or not veri.get("abonelikler"):
            continue
        baslik, govde = bildirim.mesaj(gunler, ne)
        url = "/rezervasyon/yeni?sec=" + gunler[0].isoformat()
        kalan, degisti = [], False
        for a in veri["abonelikler"]:
            try:
                bildirim.gonder(a, baslik, govde, url)
                gonderilen += 1
                kalan.append(a)
            except bildirim.AbonelikBitti:
                degisti = True
            except Exception:
                kalan.append(a)
        if degisti:
            veri["abonelikler"] = kalan
            bildirim.yaz(uid, veri) if kalan else bildirim.sil(uid)
    return {"ok": True, "kullanici": kullanici, "gonderilen": gonderilen}


def _keepalive():
    """Oturumu canlı tutar ve önbelleği tazeler; sayfalar beklemeden açılır."""
    while True:
        try:
            with lock:
                kart_al(force=True)
                sayfa_al(0, force=True)
        except Exception:
            pass
        time.sleep(YENILEME)


if __name__ == "__main__":
    threading.Thread(target=_keepalive, daemon=True).start()
    app.run(host="127.0.0.1", port=5000)
