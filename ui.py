"""Yemekhane arayüzü: renkler, ikonlar ve sayfa şablonları."""
from markupsafe import Markup

CSS = """
:root{--p:#f2542d;--ps:#fff0eb;--ink:#14213d;--mut:#6b7385;--line:#edf0f4;--bg:#f5f6f8;--card:#fff;
 --ok:#14a05a;--oks:#e5f7ee;--red:#dc3b2f;--reds:#fdecea;--shadow:0 8px 24px rgba(20,33,61,.1)}
@media (prefers-color-scheme:dark){:root{--ps:#3b1d13;--ink:#f1f3f7;--mut:#9aa3b2;--line:#262a33;--bg:#0e1014;--card:#171a20;
 --ok:#35c27a;--oks:#13291d;--reds:#341815;--shadow:0 8px 24px rgba(0,0,0,.4)}}
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
html{background:var(--bg);-webkit-text-size-adjust:100%}
body{font-family:'Plus Jakarta Sans',system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink);
 font-size:15px;line-height:1.4;max-width:560px;margin:0 auto;padding-bottom:calc(86px + env(safe-area-inset-bottom))}
body.notab{padding-bottom:calc(110px + env(safe-area-inset-bottom))}
a{color:inherit;text-decoration:none}
button{font:inherit;border:0;background:none;color:inherit;cursor:pointer}
svg{display:block;flex:none}
.sec{padding:0 16px}
.st{display:flex;justify-content:space-between;align-items:baseline;margin:24px 0 12px;gap:10px}
.st h3{font-size:18px;font-weight:800;letter-spacing:-.02em}
.st a,.st .lnk{font-size:13px;font-weight:700;color:var(--p)}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px}
.hd{background:var(--p);color:#fff;padding:calc(18px + env(safe-area-inset-top)) 18px 64px}
.hd .r1{display:flex;justify-content:space-between;align-items:center}
.hd .hi{font-size:13px;opacity:.85;font-weight:500}
.hd .nm{font-size:21px;font-weight:800;letter-spacing:-.02em;margin-top:1px}
.hd .ib{width:40px;height:40px;border-radius:13px;background:rgba(255,255,255,.18);display:grid;place-items:center}
.wal{margin:-48px 16px 0;background:var(--card);border-radius:20px;padding:16px;box-shadow:var(--shadow);position:relative}
.wal .r{display:flex;justify-content:space-between;align-items:center;gap:10px}
.wal .l{font-size:12.5px;color:var(--mut);font-weight:600}
.wal .v{font-size:30px;font-weight:800;letter-spacing:-.03em;margin-top:2px}
.wal .sub{display:flex;gap:7px;margin-top:14px;padding-top:12px;border-top:1px solid var(--line);font-size:12.5px;color:var(--mut);font-weight:600;align-items:center;flex-wrap:wrap}
.wal .sub b{color:var(--ink)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--ok);flex:none}
.btn{background:var(--p);color:#fff;font-weight:700;font-size:14px;padding:11px 16px;border-radius:13px;display:inline-flex;align-items:center;justify-content:center;gap:6px}
.btn.wide{width:100%;padding:15px;font-size:15px;font-weight:800;border-radius:15px}
.btn.ghost{background:var(--card);color:var(--ink);border:1.5px solid var(--line)}
.btn.red{background:var(--red)}
.btn[disabled]{opacity:.4;pointer-events:none}
[hidden]{display:none!important}
.days{display:flex;gap:8px;overflow-x:auto;padding:2px 16px 4px;scrollbar-width:none}
.days::-webkit-scrollbar{display:none}
.day{flex:0 0 58px;background:var(--card);border-radius:16px;padding:9px 0 10px;text-align:center;border:1.5px solid var(--line)}
.day .w{font-size:11.5px;color:var(--mut);font-weight:600}
.day .n{font-size:19px;font-weight:800;margin-top:2px}
.day .ds{display:flex;justify-content:center;gap:3px;margin-top:5px;height:6px}
.day .ds i{width:6px;height:6px;border-radius:50%;background:var(--ok)}
.day.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.day.today .w{color:var(--p)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.dish{background:var(--card);border-radius:18px;padding:14px;border:1px solid var(--line)}
.dish .ic{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;margin-bottom:12px}
.dish .k{font-size:11px;font-weight:700;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
.dish .n{font-size:15px;font-weight:800;letter-spacing:-.01em;margin-top:2px;line-height:1.25}
.dish .c{font-size:12.5px;color:var(--mut);font-weight:600;margin-top:6px}
.dish .g{font-size:11.5px;color:var(--mut);margin-top:6px;line-height:1.35;display:none}
.grid.acik .dish .g{display:block}
.empty{text-align:center;color:var(--mut);padding:26px 16px;font-weight:600;font-size:14px}
.meal{background:var(--card);border-radius:18px;border:1px solid var(--line);padding:2px 14px}
.mr{display:flex;align-items:center;gap:12px;padding:12px 0;border-top:1px solid var(--line);width:100%}
.mr:first-child{border:0}
.ico{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;flex:none}
.mr .t{flex:1;min-width:0;text-align:left}.mr .t b{font-size:15px;font-weight:700;display:block}.mr .t span{font-size:12.5px;color:var(--mut);font-weight:500}
.tag{font-size:12px;font-weight:700;padding:7px 11px;border-radius:10px;white-space:nowrap}
.tag.ok{background:var(--oks);color:var(--ok)}
.tag.go{background:var(--p);color:#fff}
.note{margin:16px 16px 0;padding:14px;border-radius:18px;background:var(--ps);border:1.5px solid var(--p)}
.note b{font-size:14.5px}.note p{font-size:12.5px;color:var(--mut);margin:3px 0 12px;font-weight:500}
.note .row{display:flex;gap:8px}.note .row>*{flex:1}
.msg{margin:14px 16px 0;padding:13px 14px;border-radius:14px;font-weight:600;font-size:14px}
.msg.err{background:var(--reds);color:var(--red)}.msg.ok{background:var(--oks);color:var(--ok)}
.tab{position:fixed;left:0;right:0;bottom:0;z-index:20;background:var(--card);border-top:1px solid var(--line);padding:9px 6px calc(10px + env(safe-area-inset-bottom))}
.tab nav{max-width:560px;margin:0 auto;display:flex;justify-content:space-around}
.tab a{display:flex;flex-direction:column;align-items:center;gap:3px;font-size:11px;font-weight:600;color:#9aa1af;min-width:64px}
.tab a.on{color:var(--p)}
.top2{display:flex;align-items:center;gap:12px;padding:calc(14px + env(safe-area-inset-top)) 16px 14px;background:var(--card);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:10}
.top2.col{flex-direction:column;align-items:stretch;gap:12px}
.top2 .bk{width:38px;height:38px;border-radius:12px;background:var(--bg);display:grid;place-items:center}
.top2 h2{font-size:18px;font-weight:800;letter-spacing:-.02em}
.lbl{font-size:13px;font-weight:700;color:var(--mut);margin:20px 0 9px}
.opt{background:var(--card);border:1.5px solid var(--line);border-radius:16px;padding:13px 14px;display:flex;align-items:center;gap:12px;margin-bottom:8px;cursor:pointer}
.opt input,.seg input,.cd input{position:absolute;opacity:0;pointer-events:none}
.opt .rd{width:20px;height:20px;border-radius:50%;border:2px solid #c9ced8;flex:none}
.opt:has(input:checked){border-color:var(--p);background:var(--ps)}
.opt:has(input:checked) .rd{border:6px solid var(--p)}
.opt b{font-size:14.5px;font-weight:700}
.seg{display:flex;gap:8px}
.seg label{flex:1;background:var(--card);border:1.5px solid var(--line);border-radius:14px;padding:11px 12px;cursor:pointer;position:relative}
.seg label b{font-size:14.5px;font-weight:700;display:block}.seg label span{font-size:12px;color:var(--mut);font-weight:500}
.seg label:has(input:checked){border-color:var(--p);background:var(--ps)}
.chips{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}
.chips a{flex:none;padding:8px 14px;border-radius:12px;background:var(--card);border:1.5px solid var(--line);font-size:13.5px;font-weight:700;color:var(--mut)}
.chips a.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.cal{display:grid;grid-template-columns:repeat(5,1fr);gap:7px}
.cd{background:var(--card);border:1.5px solid var(--line);border-radius:13px;text-align:center;padding:8px 0;cursor:pointer;position:relative;user-select:none}
.cd .w{font-size:11px;color:var(--mut);font-weight:600}.cd .n{font-size:16px;font-weight:800}
.cd.has{background:var(--oks);border-color:transparent;color:var(--ok);cursor:default}.cd.has .w{color:var(--ok)}
.cd:has(input:checked){background:var(--p);border-color:var(--p);color:#fff}.cd:has(input:checked) .w{color:#ffd9cc}
.legend{display:flex;gap:14px;margin-top:10px;font-size:12px;color:var(--mut);font-weight:600}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.foot{position:fixed;left:0;right:0;bottom:0;z-index:20;background:var(--card);border-top:1px solid var(--line);padding:12px 16px calc(14px + env(safe-area-inset-bottom))}
.foot .in{max-width:528px;margin:0 auto;display:flex;align-items:center;gap:12px}
.foot .s{font-size:12.5px;color:var(--mut);font-weight:600;white-space:nowrap}.foot .s b{display:block;font-size:20px;color:var(--ink);font-weight:800}
.foot .grow{flex:1}
.tabs2{display:flex;background:var(--bg);border-radius:13px;padding:4px}
.tabs2 a{flex:1;text-align:center;font-size:13.5px;font-weight:700;color:var(--mut);padding:8px;border-radius:10px}
.tabs2 a.on{background:var(--card);color:var(--ink);box-shadow:0 1px 4px rgba(20,33,61,.1)}
.grp{font-size:13px;font-weight:700;color:var(--mut);margin:20px 2px 8px}
.rc{background:var(--card);border-radius:18px;border:1px solid var(--line);padding:14px;margin-bottom:10px;display:flex;gap:13px;align-items:center}
.dt{width:50px;height:54px;border-radius:14px;background:var(--ps);color:var(--p);display:flex;flex-direction:column;align-items:center;justify-content:center;flex:none}
.dt b{font-size:19px;font-weight:800;line-height:1}.dt span{font-size:10.5px;font-weight:700;margin-top:3px}
.rc.past .dt{background:var(--bg);color:var(--mut)}
.rc .i{flex:1;min-width:0}.rc .i b{font-size:15px;font-weight:700;display:block}.rc .i>span{font-size:12.5px;color:var(--mut);font-weight:500}
.pills{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
.pills a,.pills em{font-style:normal;font-size:12px;font-weight:700;padding:5px 10px;border-radius:9px;background:var(--oks);color:var(--ok);display:inline-flex;align-items:center;gap:5px}
.pills em{background:var(--bg);color:var(--mut)}
.fab{position:fixed;right:max(16px,calc(50% - 264px));bottom:calc(84px + env(safe-area-inset-bottom));z-index:15;background:var(--p);color:#fff;font-weight:800;font-size:14.5px;padding:15px 19px;border-radius:17px;display:flex;align-items:center;gap:8px;box-shadow:0 10px 24px rgba(242,84,45,.35)}
.search{display:flex;align-items:center;gap:10px;background:var(--bg);border:1.5px solid var(--line);border-radius:14px;padding:0 14px;color:var(--mut)}
.search input{flex:1;border:0;background:none;outline:0;font:inherit;font-size:15px;padding:12px 0;color:var(--ink)}
details.md{background:var(--card);border:1px solid var(--line);border-radius:18px;margin-bottom:10px}
details.md summary{list-style:none;display:flex;align-items:center;gap:13px;padding:13px 14px;cursor:pointer}
details.md summary::-webkit-details-marker{display:none}
details.md .dt{width:46px;height:50px;background:var(--bg);color:var(--ink)}
details.md .dt span{color:var(--mut)}
details.md.today .dt{background:var(--p);color:#fff}details.md.today .dt span{color:#ffd9cc}
details.md .s{flex:1;min-width:0}details.md .s b{font-size:14.5px;font-weight:700;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
details.md .s>span{font-size:12.5px;color:var(--mut);font-weight:500}
details.md .chev{transition:transform .2s;color:var(--mut)}details.md[open] .chev{transform:rotate(90deg)}
details.md .body{padding:0 14px 6px;border-top:1px solid var(--line)}
.dr{display:flex;gap:12px;padding:11px 0;border-top:1px solid var(--line);align-items:flex-start}
.dr:first-child{border:0}
.dr .ic{width:36px;height:36px;border-radius:11px;display:grid;place-items:center;flex:none}
.dr .t{flex:1;min-width:0}.dr .t b{font-size:14.5px;font-weight:700;display:block}.dr .t span{font-size:12px;color:var(--mut);line-height:1.35;display:block;margin-top:2px}
.dr .kc{font-size:12px;font-weight:700;color:var(--mut);white-space:nowrap;padding-top:2px}
.kv{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:2px 16px}
.kv div{display:flex;justify-content:space-between;gap:12px;padding:13px 0;border-top:1px solid var(--line);font-size:14.5px}
.kv div:first-child{border:0}.kv span{color:var(--mut);font-weight:500}.kv b{font-weight:700;text-align:right}
.kv .tot b{font-size:20px;font-weight:800}
.info{font-size:12.5px;color:var(--mut);font-weight:500;line-height:1.45;margin-top:12px;padding:0 2px}
.auth .hd{padding-bottom:80px;text-align:center}
.auth .logo{width:60px;height:60px;border-radius:18px;background:rgba(255,255,255,.18);display:grid;place-items:center;margin:14px auto 12px}
.auth .hd h1{font-size:24px;font-weight:800;letter-spacing:-.02em}.auth .hd p{opacity:.85;font-size:13.5px;margin-top:3px}
.form{margin:-56px 16px 0;background:var(--card);border-radius:22px;padding:18px;box-shadow:var(--shadow)}
.form label{font-size:13px;font-weight:700;color:var(--mut);display:block;margin-bottom:7px}
.form input{width:100%;font:inherit;font-size:17px;font-weight:600;padding:13px 14px;border-radius:14px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);outline:0;margin-bottom:14px}
.form input:focus{border-color:var(--p)}
.form .hint{font-size:12.5px;color:var(--mut);margin:-6px 0 14px;font-weight:500}
.form img{width:100%;max-width:260px;border-radius:12px;background:#fff;border:1px solid var(--line);margin-bottom:6px;display:block}
.form .msg{margin:0 0 14px}
"""

IC = {  # kategori: (arka plan, çizgi rengi, svg)
    "corba": ("#fff3d6", "#d99a00", '<path d="M3 11h18a9 9 0 0 1-18 0Z"/><path d="M8 7c0-1 1-1.5 1-2.5M12 7c0-1 1-1.5 1-2.5"/>'),
    "ana": ("#ffe6de", "#f2542d", '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/>'),
    "yan": ("#e6f0ff", "#3b6fd8", '<path d="M4 14c2-1 3 1 5 0s3-2 5-1 3 1 6 0"/><path d="M4 18c2-1 3 1 5 0s3-2 5-1 3 1 6 0"/><path d="M4 10c2-1 3 1 5 0s3-2 5-1 3 1 6 0"/>'),
    "tatli": ("#e5f7ee", "#14a05a", '<path d="M12 8c-3-2-8-1-8 5 0 4 3 8 5 8 1 0 2-1 3-1s2 1 3 1c2 0 5-4 5-8 0-6-5-7-8-5Z"/><path d="M12 8c0-2 1-4 3-5"/>'),
    "icecek": ("#e9e6ff", "#5b4bd6", '<path d="M6 3h12l-1.5 17a1 1 0 0 1-1 1h-7a1 1 0 0 1-1-1Z"/><path d="M5.5 8h13"/>'),
    "salata": ("#eaf6dc", "#5c9a1b", '<path d="M3 12h18a9 9 0 0 1-18 0Z"/><path d="M8 12c0-3 2-5 4-6M12 12c0-2 2-4 5-4"/>'),
    "ogle": ("#fff3d6", "#d99a00", '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'),
    "aksam": ("#e9e6ff", "#5b4bd6", '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/>'),
}
KAT_AD = {"corba": "Çorba", "ana": "Ana yemek", "yan": "Yan yemek", "tatli": "Tatlı", "icecek": "İçecek",
          "salata": "Salata / meze"}

_TATLI = ("MEYVE", "TATLI", "SÜTLAÇ", "PUDİNG", "KOMPOSTO", "HOŞAF", "BAKLAVA", "KADAYIF", "REVANİ", "HELVA",
          "PASTA", "KEK", "KAZANDİBİ", "KEŞKÜL", "AŞURE", "DONDURMA", "LOKMA", "TULUMBA", "ŞEKERPARE",
          "MUHALLEBİ", "SUPANGLE")
_ICECEK = ("AYRAN", "GAZOZ", "MEYVE SUYU", "LİMONATA", "ŞALGAM", "KOLA", "SODA")
_SALATA = ("SALATA", "CACIK", "YOĞURT", "TURŞU", "HAYDARİ", "EZME", "PİYAZ")


def kategori(ad, idx):
    a = ad.upper()
    if "ÇORBA" in a:
        return "corba"
    if any(k in a for k in _ICECEK):
        return "icecek"
    if any(k in a for k in _TATLI):
        return "tatli"
    if any(k in a for k in _SALATA):
        return "salata"
    return "ana" if idx <= 1 else "yan"


SVG = {
    "home": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1Z"/>',
    "menu": '<path d="M7 3v8M5 3v4a2 2 0 0 0 4 0V3M7 11v10M17 21V3c-2 0-4 2-4 6v4h4"/>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "back": '<path d="M15 6l-6 6 6 6"/>',
    "chev": '<path d="M9 6l6 6-6 6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "out": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
    "ext": '<path d="M14 3h7v7M10 14 21 3M19 14v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h5"/>',
    "card": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20M6 15h4"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2.5"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "refresh": '<path d="M21 12a9 9 0 1 1-2.6-6.4L21 8"/><path d="M21 3v5h-5"/>',
    "bowl": '<path d="M3 11h18a9 9 0 0 1-18 0Z"/><path d="M12 7V4M8 8 6.5 5.5M16 8l1.5-2.5"/>',
}


def ic(name, size=22, sw=2.2, color="currentColor"):
    return Markup(f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
                  f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{SVG[name]}</svg>')


def kic(kat, size=22):
    _bg, col, path = IC[kat]
    return Markup(f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{col}" '
                  f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{path}</svg>')


def tr_title(t):
    def word(w):
        low = w.replace("İ", "i").replace("I", "ı").lower()
        return (low[:1].replace("i", "İ").replace("ı", "I").upper() + low[1:]) if low else low
    return " ".join(word(w) for w in t.split(" "))
