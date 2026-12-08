"""ESTÜ Kampüs Kart platformu için küçük istemci kütüphanesi."""
import io
import json
import os
import random
import re
import wave
from datetime import date

import requests
from bs4 import BeautifulSoup

try:
    import lxml  # noqa: F401
    PARSER = "lxml"
except ImportError:
    PARSER = "html.parser"

BASE = "https://yemekhane.eskisehir.edu.tr"
DIR = os.environ.get("YEMEKHANE_DATA") or ("/tmp/yemekhane" if os.environ.get("VERCEL") else None) or os.path.dirname(os.path.abspath(__file__))
os.makedirs(DIR, exist_ok=True)
STATE = os.path.join(DIR, "session.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
AJAX = {"X-Requested-With": "XMLHttpRequest"}
# WAF, captcha ses ucunu yalnızca tarayıcı gibi göründüğünde verir
MEDIA = {"Referer": BASE + "/User/Login", "Accept": "*/*",
         "Sec-Fetch-Dest": "audio", "Sec-Fetch-Mode": "no-cors", "Sec-Fetch-Site": "same-origin"}
IMG_MEDIA = {**MEDIA, "Sec-Fetch-Dest": "image"}

_whisper = None


def _whisper_model():
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel("small", device="cpu", compute_type="int8")
    return _whisper


class LoggedOut(Exception):
    pass


def _token(html):
    m = re.search(r'name="__RequestVerificationToken" type="hidden" value="([^"]+)"', html)
    return m.group(1) if m else ""


def _clean(t):
    return re.sub(r"\s+", " ", t).strip()


class Client:
    def __init__(self, state=None):
        """state verilirse dosya kullanılmaz (sunucusuz mod); durum self.st içinde döner."""
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.st = {}
        self.dosya = state is None
        if state is not None:
            self.st = dict(state)
            self.s.cookies.update(self.st.get("cookies", {}))
        elif os.path.exists(STATE):
            try:
                self.st = json.load(open(STATE))
                self.s.cookies.update(self.st.get("cookies", {}))
            except (OSError, ValueError):
                self.st = {}

    def save(self):
        self.st["cookies"] = self.s.cookies.get_dict()
        if not self.dosya:
            return
        with open(STATE, "w") as f:
            json.dump(self.st, f)
        os.chmod(STATE, 0o600)

    # ---- giriş ----
    def new_captcha(self):
        """Yeni bir giriş oturumu başlatır, captcha PNG baytlarını döndürür."""
        self.s.cookies.clear()
        r = self.s.get(BASE + "/User/Login", timeout=20)
        self.st["token"] = _token(r.text)
        img = self.s.get(BASE + "/Captcha/CaptchaImage", params={"I": "0.5"}, timeout=20)
        self.save()
        return img.content

    def login(self, no, captcha):
        """(ok, mesaj, sms_gerekli) döndürür."""
        data = {"__RequestVerificationToken": self.st.get("token", ""), "LOGIN_FIELD": "SICILNO",
                "SICILNO": no, "TCKIMLIKNO": "", "EPOSTA": "", "SIFRE": "", "CAPTCHA": captcha}
        r = self.s.post(BASE + "/User/LoginControl", files={k: (None, v) for k, v in data.items()},
                        headers={**AJAX, "Referer": BASE + "/User/Login"}, timeout=20)
        self.save()
        j = r.json()
        if j.get("Err"):
            return False, j["Err"], False
        return True, "", j.get("Data") == "SmsDogrula"

    def sms(self, code):
        r = self.s.post(BASE + "/User/CheckSmsCode", data={"SmsDogrulamaKodu": code},
                        headers={**AJAX, "Referer": BASE + "/User/Login"}, timeout=20)
        self.save()
        j = r.json()
        return not j.get("Err"), j.get("Err", "")

    # ---- captcha otomatik çözme (ses + whisper) ----
    _SAYI = {"sıfır": "0", "sifir": "0", "bir": "1", "iki": "2", "üç": "3", "uc": "3",
             "dört": "4", "dort": "4", "beş": "5", "bes": "5", "altı": "6", "alti": "6",
             "yedi": "7", "sekiz": "8", "dokuz": "9",
             "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
             "six": "6", "seven": "7", "eight": "8", "nine": "9"}

    @classmethod
    def _digits(cls, text):
        out = []
        for w in re.findall(r"[a-zçğıöşüâîû]+|\d+", text.lower()):
            if w in cls._SAYI:
                out.append(cls._SAYI[w])
            elif w.isdigit():
                out.extend(w)
        return "".join(out)

    def solve_captcha(self):
        """Ses captcha'sını whisper ile okuyup kodu döndürür; çözülemezse None."""
        try:
            i = f"0.{random.randint(100, 999)}"
            # önce görüntü istenir: WAF ses ucunu ancak oturum ısınınca verir
            self.s.get(BASE + "/Captcha/CaptchaImage", params={"I": i}, headers=IMG_MEDIA, timeout=20)
            r = self.s.get(BASE + "/Captcha/CaptchaAudio",
                           params={"I": f"0.{random.randint(100, 999)}"}, headers=MEDIA, timeout=20)
            if r.content[:4] != b"RIFF":
                return None
            w = wave.open(io.BytesIO(r.content), "rb")
            import numpy as np
            audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            model = _whisper_model()
            text = ""
            for lang in ("tr", "en"):
                segs, _ = model.transcribe(audio, language=lang, beam_size=5)
                text = " ".join(sg.text for sg in segs)
                if self._digits(text):
                    break
            code = self._digits(text)
            return code if 3 <= len(code) <= 8 else None
        except Exception:
            return None

    def auto_login(self, no, max_deneme=6):
        """Captcha'yı kendisi çözüp giriş dener.
        ("ok"|"sms"|"hata"|"captcha", mesaj) döndürür."""
        for _ in range(max_deneme):
            r = self.s.get(BASE + "/User/Login", timeout=20)
            self.st["token"] = _token(r.text)
            self.st["no"] = no
            code = self.solve_captcha()
            if not code:
                self.save()
                return "captcha", ""
            data = {"__RequestVerificationToken": self.st.get("token", ""), "LOGIN_FIELD": "SICILNO",
                    "SICILNO": no, "TCKIMLIKNO": "", "EPOSTA": "", "SIFRE": "", "CAPTCHA": code}
            r = self.s.post(BASE + "/User/LoginControl", files={k: (None, v) for k, v in data.items()},
                            headers={**AJAX, "Referer": BASE + "/User/Login"}, timeout=20)
            self.save()
            try:
                j = r.json()
            except ValueError:
                continue
            err = j.get("Err") or ""
            if not err:
                return ("sms" if j.get("Data") == "SmsDogrula" else "ok"), ""
            low = err.lower()
            if "doğrulama" in low or "dogrulama" in low or "captcha" in low:
                continue
            return "hata", err
        return "captcha", ""

    def logout(self):
        try:
            self.s.get(BASE + "/User/Logout", timeout=20)
        finally:
            self.s.cookies.clear()
            self.save()

    # ---- veri ----
    def _check(self, r):
        if "/User/Login" in r.url or 'id="FormLogin"' in r.text:
            raise LoggedOut()
        return r

    def card(self):
        r = self._check(self.s.post(BASE + "/Home/Kartlar", headers=AJAX, timeout=20))
        b = BeautifulSoup(r.text, PARSER)
        body = b.find(class_="card-body")
        bal = b.find("td", attrs={"width": "100%"})
        lines = [_clean(x) for x in body.find_all(string=True, recursive=False)] if body else []
        return {
            "kartno": (b.find("input", attrs={"name": "KARTNO"}) or {}).get("value", ""),
            "ad": next((x for x in lines if x), ""),
            "bakiye": _clean(bal.get_text()) if bal else "?",
        }

    def takvim(self, year, month):
        """Ana sayfa takvimi: rezervasyonu kapanmış günler dahil tüm günlerin menüsü. {gün: menuler}"""
        r = self._check(self.s.post(BASE + "/Home/Takvim", data={"MONTH": month, "YEAR": year},
                                    headers=AJAX, timeout=30))
        return parse_takvim(r.text, year, month)

    def reservation_page(self, ay=0):
        r = self.s.get(BASE + "/Yemek/Rezervasyon", timeout=30)
        if ay != 0:
            self._check(r)
            tok = _form_token(r.text, "FORM_MONTH")
            r = self.s.post(BASE + "/Yemek/Rezervasyon",
                            data={"AY": ay, "YEMEKHANE_ID": 0, "OGUN_ID": 0, "__RequestVerificationToken": tok},
                            timeout=30)
        self._check(r)
        self.save()
        return parse_reservation(r.text)


def _takvim_satir(satir):
    satir = _clean(satir)
    m = re.match(r"^(.*?)\s*(\d+)\s*kcal\s*(?:\((.*)\))?\s*$", satir, re.I)
    if not m:
        return {"ad": satir, "kcal": None, "icerik": ""} if satir else None
    return {"ad": m.group(1).strip(), "kcal": int(m.group(2)), "icerik": (m.group(3) or "").strip()}


def parse_takvim(html, year, month):
    """{"menu": {gün: menuler}, "rez": [rezervasyon...]} — rezervasyonlar iptal süresi geçmişler dahil."""
    b = BeautifulSoup(html, PARSER)
    out, rez = {}, []
    for btn in b.find_all("button", attrs={"data-message": True}):
        kap = btn.find_parent(attrs={"title": re.compile(r"^\d{1,2} ")})
        if not kap:
            continue
        gun = int(kap["title"].split()[0])
        if btn.get("data-title", "").strip() != "Günün Menüsü":
            parca = [_clean(x) for x in re.split(r"<br\s*/?>", btn["data-message"])]
            if parca and parca[0].startswith("Rezervasyon"):
                for p in parca[1:]:
                    yer, _, ogun = p.rpartition(" - ")
                    if yer and ogun:
                        rez.append({"id": "", "tarih": date(year, month, gun).isoformat(), "gun_adi": "",
                                    "yer": f"{yer} / {ogun}", "ucret": "", "durum": "KAPANDI"})
            continue
        yemekler = [y for y in (_takvim_satir(x) for x in btn["data-message"].split("\n")) if y]
        if yemekler:
            out[gun] = [{"baslik": "GÜNÜN MENÜSÜ", "yemekler": yemekler}]
    return {"menu": out, "rez": rez}


def parse_reservation(html):
    b = BeautifulSoup(html, PARSER)
    months = [(o["value"], _clean(o.get_text())) for o in b.select("#nMonth option")]
    selected = (b.find("input", id="AY") or {}).get("value", "0")

    days = []
    cal = b.find(id="calender")
    for td in (cal.find_all("td") if cal else []):
        d = td.find(class_="day")
        if not d:
            continue
        menus = [{"baslik": btn.get("data-title", ""),
                  "yemekler": [parse_dish(x) for x in btn.get("data-message", "").split("\n") if x.strip()]}
                 for btn in td.find_all("button", class_="ymenu")]
        cls = d.get("class", [])
        days.append({"gun": int(d.get_text(strip=True)), "baslik": d.get("title", ""),
                     "bugun": "today" in cls, "acik": "border-success" in cls, "menuler": menus})

    rez = []
    for a in b.select('a[data-role="del"]'):
        td = a.find_parent("td").find_previous_sibling("td")
        parts = [_clean(x) for x in td.stripped_strings]
        y, m, d = int(a["data-year"]), int(a["data-month"]), int(a["data-day"])
        rez.append({"id": a.get("data-id", ""), "tarih": date(y, m, d).isoformat(), "gun_adi": parts[0].split()[-1] if parts else "",
                    "yer": parts[1] if len(parts) > 1 else "", "ucret": parts[2] if len(parts) > 2 else "",
                    "durum": a.get("data-durum", "")})

    labels = {}
    for lab in b.select("#FormRezervasyonOnay label"):
        t = _clean(lab.get_text())
        if ":" in t:
            k, v = t.split(":", 1)
            labels[k.strip()] = v.strip()
    return {"aylar": months, "secili_ay": selected, "gunler": days, "rezervasyonlar": rez, "ozet": labels}


def parse_dish(line):
    line = _clean(line)
    m = re.match(r"^(.*?)\s*(\d+)\s*kcal\s*(?:\((.*)\))?\s*$", line)
    if not m:
        return {"ad": line, "kcal": None, "icerik": ""}
    return {"ad": m.group(1).strip(), "kcal": int(m.group(2)), "icerik": (m.group(3) or "").strip()}


# ---------------- rezervasyon işlemleri ----------------
class NeedsPayment(Exception):
    pass


class ReservationError(Exception):
    pass


def _form_token(html, form_id):
    b = BeautifulSoup(html, PARSER)
    f = b.find("form", id=form_id)
    inp = f.find("input", attrs={"name": "__RequestVerificationToken"}) if f else None
    return inp["value"] if inp else _token(html)


def _cart(html):
    b = BeautifulSoup(html, PARSER)
    labels = {}
    for lab in b.select("#FormRezervasyonOnay label"):
        t = _clean(lab.get_text())
        if ":" in t:
            k, v = t.split(":", 1)
            labels[k.strip()] = v.strip()
    tutar = (b.find("input", id="TUTAR") or {}).get("value", "")
    items = [{"id": a["data-id"], "y": int(a["data-year"]), "m": int(a["data-month"]), "d": int(a["data-day"])}
             for a in b.select('a[data-role="del"]') if a.get("data-durum") == "EKLENDI"]
    return {"adet": labels.get("Rezervasyon Adet", "0"), "toplam": labels.get("Rezervasyon Toplam", ""),
            "tutar": tutar, "items": items}


def _ctx(b):
    return {k: (b.find("input", id=k) or {}).get("value", "0").split(".")[0] for k in ("AY", "YEMEKHANE_ID", "OGUN_ID")}


def _month_index(html, year, month):
    b = BeautifulSoup(html, PARSER)
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
             "Kasım", "Aralık"]
    for o in b.select("#nMonth option"):
        t = _clean(o.get_text())
        if t == f"{year} - {aylar[month - 1]}":
            return int(o["value"])
    raise ReservationError("Bu ay için rezervasyon açık değil.")


def _rez_methods():
    def select(self, year, month, yemekhane=0, ogun=0):
        """Takvimi verilen ay/yemekhane/öğüne getirir; sayfa HTML'ini döndürür."""
        r = self._check(self.s.get(BASE + "/Yemek/Rezervasyon", timeout=30))
        ay = _month_index(r.text, year, month)
        steps = [(ay, yemekhane, 0)] + ([(ay, yemekhane, ogun)] if ogun else [])
        for a, y, o in steps:
            r = self._check(self.s.post(BASE + "/Yemek/Rezervasyon",
                                        data={"AY": a, "YEMEKHANE_ID": y, "OGUN_ID": o,
                                              "__RequestVerificationToken": _form_token(r.text, "FORM_MONTH")},
                                        timeout=30))
        ctx = _ctx(BeautifulSoup(r.text, PARSER))
        if ctx["AY"] != str(ay) or ctx["YEMEKHANE_ID"] != str(yemekhane) or ctx["OGUN_ID"] != str(ogun):
            raise ReservationError(f"Seçim uygulanamadı: {ctx}")
        self.save()
        return r.text

    def options(self, year, month, yemekhane=0):
        html = self.select(year, month, yemekhane)
        b = BeautifulSoup(html, PARSER)
        yem = [(int(o["value"]), _clean(o.get_text())) for o in b.select("#nYemekhane option") if o["value"] != "0"]
        ogun = [(int(o["value"]), _clean(o.get_text())) for o in b.select("#nOgun option") if o["value"] != "0"]
        days = sorted({int(a["data-day"]) for a in b.select('#calender a[data-role="add"]')})
        return {"yemekhaneler": yem, "ogunler": ogun, "gunler": days, "sepet": _cart(html)}

    def _islem(self, html, role, year, month, day, id_=0, durum="-1"):
        b = BeautifulSoup(html, PARSER)
        ctx = _ctx(b)
        data = {"ID": id_, "ROLE": role, "YEMEKHANE_ID": ctx["YEMEKHANE_ID"], "OGUN_ID": ctx["OGUN_ID"],
                "AY": ctx["AY"], "YEAR": year, "MONTH": month, "DAY": day, "DURUM": durum,
                "__RequestVerificationToken": _form_token(html, "FormRezervasyon")}
        r = self._check(self.s.post(BASE + "/Yemek/RezervasyonIslemi", data=data, timeout=30))
        self.save()
        return r.text

    def cart_add(self, year, month, day, yemekhane, ogun):
        """Sadece sepete ekler (para çekilmez). Sepet durumunu döndürür."""
        html = self.select(year, month, yemekhane, ogun)
        if _cart(html)["items"]:
            raise ReservationError("Sepette bekleyen başka kayıt var; önce onu temizle.")
        html = self._islem(html, "add", year, month, day)
        cart = _cart(html)
        if not any((i["y"], i["m"], i["d"]) == (year, month, day) for i in cart["items"]):
            raise ReservationError("Sepete eklenemedi (gün dolu ya da kapalı olabilir).")
        self._last = html
        return cart

    def cart_clear(self):
        html = self._check(self.s.get(BASE + "/Yemek/Rezervasyon", timeout=30)).text
        for it in _cart(html)["items"]:
            html = self._islem(html, "del", it["y"], it["m"], it["d"], it["id"], "EKLENDI")
        return _cart(html)

    def cart_confirm_free(self):
        """Sepeti onaylar — SADECE toplam 0.00 ise. Ücretliyse NeedsPayment."""
        html = self._check(self.s.get(BASE + "/Yemek/Rezervasyon", timeout=30)).text
        cart = _cart(html)
        if not cart["items"]:
            raise ReservationError("Sepet boş.")
        if cart["tutar"] not in ("0.00", "0,00") or cart["toplam"] not in ("0.00", "0,00"):
            raise NeedsPayment(cart["tutar"])
        r = self.s.post(BASE + "/Yemek/RezervasyonPay",
                        data={"TUTAR": cart["tutar"], "Odeme": "KrediKarti",
                              "__RequestVerificationToken": _form_token(html, "FormRezervasyonOnay")},
                        timeout=30, allow_redirects=False)
        self.save()
        if r.status_code not in (200, 302):
            raise ReservationError(f"Onay başarısız: HTTP {r.status_code}")
        return True

    def cancel(self, rez_id, year, month, day):
        """ALINDI durumundaki bir rezervasyonu iptal eder (açık rezervasyona dönüşür)."""
        html = self.select(year, month)
        b = BeautifulSoup(html, PARSER)
        a = b.select_one(f'a[data-role="del"][data-id="{int(rez_id)}"]')
        if not a or a.get("data-durum") != "ALINDI":
            raise ReservationError("Rezervasyon bulunamadı.")
        html = self._islem(html, "del", year, month, day, int(rez_id), "ALINDI")
        still = BeautifulSoup(html, PARSER).select_one(
            f'a[data-role="del"][data-id="{int(rez_id)}"][data-durum="ALINDI"]')
        if still:
            raise ReservationError("İptal edilemedi (süresi geçmiş olabilir).")
        return _cart(html)

    for f in (select, options, _islem, cart_add, cart_clear, cart_confirm_free, cancel):
        setattr(Client, f.__name__, f)


_rez_methods()


# ---------------- ücretli ödeme (banka 3D Pay Hosting) ----------------
BANK_ACTION_PREFIX = "https://sanalpos2.ziraatbank.com.tr/"


def _payment_methods():
    from urllib.parse import urlparse, parse_qs

    def cart(self):
        html = self._check(self.s.get(BASE + "/Yemek/Rezervasyon", timeout=30)).text
        return _cart(html)

    def start_payment(self, expected_tutar):
        """Sepeti onaylar ve bankanın ödeme formunu döndürür: {"action", "fields", "tutar"}.

        Kart bilgisi burada hiç işlenmez; kullanıcı onları bankanın kendi sayfasında girer.
        Sepet tutarı kullanıcının onayladığı tutarla aynı değilse hiçbir şey yapılmaz."""
        html = self._check(self.s.get(BASE + "/Yemek/Rezervasyon", timeout=30)).text
        c = _cart(html)
        if not c["items"]:
            raise ReservationError("Sepet boş.")
        if c["tutar"] != expected_tutar or c["toplam"] != expected_tutar:
            raise ReservationError(f"Sepet tutarı değişmiş ({c['tutar']} ₺); işlem yapılmadı.")
        r = self.s.post(BASE + "/Yemek/RezervasyonPay",
                        data={"TUTAR": c["tutar"], "Odeme": "KrediKarti",
                              "__RequestVerificationToken": _form_token(html, "FormRezervasyonOnay")},
                        timeout=30, allow_redirects=False)
        self.save()
        loc = r.headers.get("Location", "")
        guid = (parse_qs(urlparse(loc).query).get("PAYMENT_GUID") or [""])[0]
        if r.status_code != 302 or not guid:
            raise ReservationError("Site ödeme oturumu açmadı.")
        self.s.get(BASE + loc, timeout=30)  # sitenin kendi akışı: önce GUID adresi, sonra çerçeve
        p = self.s.get(BASE + "/Payment/FrameIndex", params={"PAYMENT_GUID": guid}, timeout=30)
        self.save()
        if "Provizyon_Hatasi" in p.text or "Provizyon" in p.text and "<form" not in p.text:
            raise ReservationError("Site ödeme sayfasını açamadı (provizyon hatası). Biraz sonra tekrar dene; "
                                   "sepetteki öğün ana sayfadan temizlenebilir.")
        f = BeautifulSoup(p.text, PARSER).find("form")
        action = (f.get("action") or "") if f else ""
        if not action.startswith(BANK_ACTION_PREFIX):
            raise ReservationError("Beklenmeyen ödeme adresi; güvenlik için durduruldu.")
        fields = [(i.get("name"), i.get("value", "")) for i in f.find_all("input") if i.get("name")]
        amount = dict(fields).get("amount", "")
        if amount.replace(",", ".") != expected_tutar.replace(",", "."):
            raise ReservationError(f"Bankaya gidecek tutar ({amount}) onaylanan tutarla uyuşmuyor; durduruldu.")
        return {"action": action, "fields": fields, "tutar": amount, "guid": guid}

    for f in (cart, start_payment):
        setattr(Client, f.__name__, f)


_payment_methods()


# ---------------- çoklu gün sepete ekleme ----------------
def _multi_methods():
    def cart_add_many(self, year, month, days, yemekhane, ogun):
        """Birden fazla günü sepete ekler (para çekilmez). Biri eklenemezse sepeti temizler."""
        days = sorted({int(d) for d in days})
        if not days:
            raise ReservationError("Gün seçilmedi.")
        html = self.select(year, month, yemekhane, ogun)
        if _cart(html)["items"]:
            raise ReservationError("Sepette bekleyen başka kayıt var; önce onu tamamla ya da temizle.")
        for d in days:
            html = self._islem(html, "add", year, month, d)
            cart = _cart(html)
            if not any((i["y"], i["m"], i["d"]) == (year, month, d) for i in cart["items"]):
                self.cart_clear()
                raise ReservationError(f"{d}. gün sepete eklenemedi (dolu ya da kapalı olabilir); sepet temizlendi.")
        return _cart(html)

    setattr(Client, "cart_add_many", cart_add_many)


_multi_methods()
