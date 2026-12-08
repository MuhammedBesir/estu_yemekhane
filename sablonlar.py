"""Jinja şablonları."""
TPL = {}

TPL["base"] = """<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#f2542d"><meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="ESTÜ Yemekhane"><link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/ikon-180.png"><link rel="icon" href="/ikon-192.png">
<title>{% block title %}ESTÜ Yemekhane{% endblock %}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
<link rel="stylesheet" href="{{ url_for('css_dosyasi') }}?v={{ css_surum }}"></head>
<body class="{% block bodyclass %}{% endblock %}">
{% block content %}{% endblock %}
{% if tab %}<div class="tab"><nav>
 <a href="{{ url_for('home') }}" class="{{ 'on' if tab=='home' }}">{{ ic('home') }}Ana sayfa</a>
 <a href="{{ url_for('menu') }}" class="{{ 'on' if tab=='menu' }}">{{ ic('menu') }}Menü</a>
 <a href="{{ url_for('rezervasyonlar') }}" class="{{ 'on' if tab=='rez' }}">{{ ic('cal') }}Rezervasyon</a>
 <a href="{{ url_for('hesap') }}" class="{{ 'on' if tab=='hesap' }}">{{ ic('user') }}Hesap</a>
</nav></div>{% endif %}
<script>(function(){var g={};function on(e){var a=e.target.closest&&e.target.closest('.tab a');if(!a||g[a.href]||a.href===location.href)return;
 g[a.href]=1;var l=document.createElement('link');l.rel='prefetch';l.href=a.href;document.head.appendChild(l)}
 document.addEventListener('touchstart',on,{passive:true});document.addEventListener('mouseover',on);})();</script>
</body></html>"""

TPL["inner"] = """{% extends "base" %}{% block bodyclass %}notab{% endblock %}
{% block content %}
<div class="top2"><a class="bk" href="{{ geri or url_for('home') }}">{{ ic('back', 18, 2.4) }}</a><h2>{{ baslik }}</h2></div>
{% if err %}<div class="msg err">{{ err }}</div>{% endif %}{% if ok %}<div class="msg ok">{{ ok }}</div>{% endif %}
{% block inner %}{% endblock %}
{% endblock %}"""

TPL["mesaj"] = """{% extends "inner" %}{% block inner %}
<div class="sec" style="margin-top:20px"><a class="btn wide" href="{{ url_for('home') }}">Ana sayfaya dön</a>
<a class="btn wide ghost" style="margin-top:10px" href="{{ url_for('rezervasyonlar') }}">Rezervasyonlarım</a></div>
{% endblock %}"""

TPL["home"] = """{% extends "base" %}{% block content %}
<div class="hd"><div class="r1"><div><div class="hi">Merhaba,</div><div class="nm">{{ bugun_etiket }}</div></div>
 <div style="display:flex;gap:8px"><a class="ib" href="?yenile=1" aria-label="Yenile" onclick="this.style.opacity=.5">{{ ic('refresh', 20, 2.2, '#fff') }}</a>
 <a class="ib" href="{{ url_for('menu') }}" aria-label="Menüde ara">{{ ic('search', 20, 2.2, '#fff') }}</a></div></div></div>
<div class="wal">
 <div class="r"><div><div class="l">Kampüs Kart bakiyesi</div><div class="v">{{ kart.bakiye }}</div></div>
  </div>
 <div class="sub">{% if siradaki %}<span class="dot"></span>Sıradaki: <b>{{ siradaki.gun }} {{ siradaki.ogun|lower }}</b> · {{ siradaki.yer }}
 {% else %}<span class="dot" style="background:var(--mut)"></span>Yaklaşan rezervasyonun yok{% endif %}</div>
</div>
{% if odeme_ok %}<div class="msg ok">Ödeme tamamlandı, rezervasyonun eklendi ✓</div>{% endif %}
{% if son_uyari %}<div class="note">
 {% if son_uyari.bugun %}<b>⏰ Bugün son gün: {% for g in son_uyari.bugun %}{{ g.d.day }} {{ AYLAR[g.d.month-1] }} {{ g.gun_adi }}{{ ', ' if not loop.last }}{% endfor %}</b>{% endif %}
 {% if son_uyari.yarin %}<b{% if son_uyari.bugun %} style="display:block;margin-top:4px;font-size:13.5px"{% endif %}>Yarın son gün: {% for g in son_uyari.yarin %}{{ g.d.day }} {{ AYLAR[g.d.month-1] }} {{ g.gun_adi }}{{ ', ' if not loop.last }}{% endfor %}</b>{% endif %}
 <p>Bu günler için rezervasyonun yok. Rezervasyon en geç 3 gün önceden yapılabiliyor.</p>
 <div class="row"><a class="btn" href="{{ url_for('rez_yeni', sec=son_uyari.ilk) }}">Rezervasyon yap</a></div></div>{% endif %}
{% if bekleyen %}<div class="note"><b>Sepette bekleyen {{ bekleyen.adet }} öğün · {{ bekleyen.toplam }} ₺</b>
 <p>Önceki işlem yarıda kalmış. Tamamla ya da temizle.</p><div class="row">
 {% if bekleyen.ucretsiz %}<form method="post" action="{{ url_for('rez_onayla') }}"><button class="btn" style="width:100%">Onayla</button></form>
 {% else %}<form method="post" action="{{ url_for('rez_ode') }}"><input type="hidden" name="tutar" value="{{ bekleyen.toplam }}"><button class="btn" style="width:100%">Kartla öde</button></form>{% endif %}
 <form method="post" action="{{ url_for('rez_vazgec') }}"><button class="btn ghost" style="width:100%">Temizle</button></form></div></div>{% endif %}

<div class="sec"><div class="st"><h3>Günler</h3><a href="{{ url_for('menu') }}">Tüm menü</a></div></div>
{% if secili %}
<div class="days" id="days">{% for g in gunler %}
 <a href="?gun={{ g.iso }}" data-gun="{{ g.iso }}" class="day{{ ' on' if g.iso==secili.iso }}{{ ' today' if g.bugun }}">
 <div class="w">{{ 'Bugün' if g.bugun else g.kisa }}</div><div class="n">{{ g.d.day }}</div><div class="ds">{% for r in g.rez %}<i></i>{% endfor %}</div></a>
{% endfor %}</div>
{% for g in gunler %}
<div class="sec gunp" data-gun="{{ g.iso }}"{% if g.iso!=secili.iso %} hidden{% endif %}>
 <div class="st"><h3>{{ 'Bugünün' if g.bugun else g.gun_adi }} menüsü</h3>{% if g.kcal %}<span class="lnk" onclick="this.parentNode.nextElementSibling.classList.toggle('acik')" style="cursor:pointer">{{ g.kcal }} kcal</span>{% endif %}</div>
 <div class="grid">{% for y in g.yemekler %}
  <div class="dish"><div class="ic" style="background:{{ IC[y.kat][0] }}">{{ kic(y.kat, 24) }}</div>
   <div class="k">{{ KAT_AD[y.kat] }}</div><div class="n">{{ y.ad|trtitle }}</div>{% if y.kcal %}<div class="c">{{ y.kcal }} kcal</div>{% endif %}
   {% if y.icerik %}<div class="g">{{ y.icerik }}</div>{% endif %}</div>{% endfor %}</div>
 <div class="st"><h3>Öğünlerin</h3></div>
 <div class="meal">{% for o in g.ogunler %}
  <div class="mr"><div class="ico" style="background:{{ IC[o.kat][0] }}">{{ kic(o.kat, 20) }}</div>
   <div class="t"><b>{{ o.ad }} yemeği</b><span>{% if o.r %}{{ o.r.yerad }}{% if o.r.ucret_tl %} · {{ o.r.ucret_tl }}{% endif %}{% else %}Rezervasyon yok{% endif %}</span></div>
   {% if o.r %}<span class="tag ok">✓ Rezerve</span>{% elif g.gecmis %}<span class="tag" style="color:var(--mut)">—</span>
   {% elif g.kapali %}<span class="tag" style="color:var(--mut)">Kapandı</span>
   {% else %}<a class="tag go" href="{{ url_for('rez_yeni', y=g.d.year, m=g.d.month, sec=g.iso, og=o.ad) }}">+ Ekle</a>{% endif %}</div>
 {% endfor %}</div>
</div>{% endfor %}
{% else %}<div class="sec"><div class="card empty">Yayınlanmış menü yok.</div></div>{% endif %}
<script>(function(){var k=document.getElementById('days');if(!k)return;
 var on=k.querySelector('.day.on');
 if(on){var sol=on.offsetLeft-k.offsetLeft;var hedef=sol-(k.clientWidth-on.offsetWidth)/2;k.scrollLeft=Math.max(0,hedef);}
 k.addEventListener('click',function(e){var a=e.target.closest('.day');if(!a)return;e.preventDefault();
  var gun=a.getAttribute('data-gun');
  k.querySelectorAll('.day.on').forEach(function(x){x.classList.remove('on')});a.classList.add('on');
  document.querySelectorAll('.gunp').forEach(function(p){p.hidden=p.getAttribute('data-gun')!==gun});
  var r=a.getBoundingClientRect(),kr=k.getBoundingClientRect();
  if(r.left<kr.left+8||r.right>kr.right-8){k.scrollBy({left:(r.left+r.width/2)-(kr.left+kr.width/2),behavior:'smooth'});}
  try{history.replaceState(null,'','?gun='+gun)}catch(_){}});
})();</script>
{% endblock %}"""

TPL["menu"] = """{% extends "base" %}{% block content %}
<div class="top2 col"><h2>Menü</h2>
 <div class="search">{{ ic('search', 18, 2.2) }}<input id="ara" placeholder="Yemek ara: köfte, mantı…" autocomplete="off" oninput="ara(this.value)"></div>
 {% if aylar|length > 1 %}<div class="chips">{% for v,l in aylar %}<a href="?ay={{ v }}" class="{{ 'on' if v==secili_ay }}">{{ l }}</a>{% endfor %}</div>{% endif %}
</div>
<div class="sec" style="margin-top:14px">
{% for g in gunler %}
 <details class="md{{ ' today' if g.bugun }}" {{ 'open' if g.ac }} data-ara="{{ g.ara }}">
  <summary><div class="dt"><b>{{ g.d.day }}</b><span>{{ g.kisa|upper }}</span></div>
   <div class="s"><b>{{ g.ozet }}</b><span>{% if g.bugun %}Bugün · {% endif %}{{ g.kcal }} kcal{% if g.rez %} · <span style="color:var(--ok);font-weight:700">✓ {{ g.rez|join(', ') }}</span>{% endif %}</span></div>
   <span class="chev">{{ ic('chev', 18, 2.4) }}</span></summary>
  <div class="body">{% for y in g.yemekler %}
   <div class="dr"><div class="ic" style="background:{{ IC[y.kat][0] }}">{{ kic(y.kat, 18) }}</div>
    <div class="t"><b>{{ y.ad|trtitle }}</b>{% if y.icerik %}<span>{{ y.icerik }}</span>{% endif %}</div>
    <div class="kc">{% if y.kcal %}{{ y.kcal }} kcal{% endif %}</div></div>{% endfor %}</div>
 </details>
{% else %}<div class="card empty">Bu ay için menü henüz yayınlanmadı.</div>{% endfor %}
<div class="card empty" id="yok" style="display:none">Aramana uyan yemek yok.</div>
</div>
<script>
function ara(q){q=q.toLocaleLowerCase('tr').trim();var n=0;
 document.querySelectorAll('details.md').forEach(function(d){var h=!q||d.dataset.ara.includes(q);
  d.style.display=h?'':'none';if(h)n++;if(q&&h)d.open=true;});
 document.getElementById('yok').style.display=n?'none':'';}
</script>
{% endblock %}"""

TPL["rez"] = """{% extends "base" %}{% block content %}
<div class="top2 col"><h2>Rezervasyonlarım</h2>
 <div class="tabs2"><a href="?" class="{{ 'on' if not gecmis_mod }}">Yaklaşan · {{ yaklasan_sayi }}</a><a href="?t=gecmis" class="{{ 'on' if gecmis_mod }}">Geçmiş</a></div></div>
<div class="sec" style="padding-bottom:70px">
{% for grup, liste in gruplar.items() %}
 <div class="grp">{{ grup }}</div>
 {% for g in liste %}
 <div class="rc{{ ' past' if gecmis_mod }}"><div class="dt"><b>{{ g.d.day }}</b><span>{{ g.kisa|upper }}</span></div>
  <div class="i"><b>{{ g.yer }}</b><span>{{ g.ogunler }} · {{ g.toplam }}</span>
   <div class="pills">{% for r in g.kayitlar %}{% if gecmis_mod or not r.id %}<em>{{ r.ogun }}</em>{% else %}
    <a href="{{ url_for('iptal', rid=r.id, tarih=r.tarih, ogun=r.ogun, yer=r.yerad, ucret=r.ucret) }}" title="İptal et">{{ r.ogun }} {{ ic('x', 12, 2.8) }}</a>{% endif %}{% endfor %}</div>
  </div></div>
 {% endfor %}
{% else %}<div class="card empty" style="margin-top:16px">{{ 'Geçmiş rezervasyon yok.' if gecmis_mod else 'Yaklaşan rezervasyonun yok.' }}</div>{% endfor %}
{% if not gecmis_mod and gruplar %}<p class="info">İptal etmek için öğünün yanındaki ✕ işaretine dokun. Her işlem önce onay ister.</p>{% endif %}
</div>
<a class="fab" href="{{ url_for('rez_yeni') }}">{{ ic('plus', 18, 2.8, '#fff') }}Yeni rezervasyon</a>
{% endblock %}"""

TPL["hesap"] = """{% extends "base" %}{% block content %}
<div class="top2"><h2>Hesap</h2></div>
<div class="sec" style="margin-top:16px">
 <div class="kv"><div><span>Ad</span><b>{{ kart.ad }}</b></div><div><span>Kart no</span><b>{{ kart.kartno }}</b></div>
  <div class="tot"><span>Bakiye</span><b>{{ kart.bakiye }}</b></div></div>
 <div class="lbl">Resmi site</div>
 <div class="meal">
  <a class="mr" href="{{ resmi }}/Yemek/Rezervasyon" target="_blank" rel="noopener"><div class="ico" style="background:#e6f0ff">{{ ic('cal', 20, 2.2, '#3b6fd8') }}</div><div class="t"><b>Rezervasyon sayfası</b><span>yemekhane.eskisehir.edu.tr</span></div>{{ ic('ext', 18, 2.2) }}</a>
 </div>
 <div class="lbl">Bildirimler</div>
 <div class="meal" id="bil">
  <div class="mr" style="cursor:default"><div class="ico" style="background:var(--ps)">{{ ic('cal', 20, 2.2, '#f2542d') }}</div>
   <div class="t"><b>Son gün hatırlatması</b><span id="bil-durum">{% if not vapid %}Sunucuda kapalı{% else %}Kontrol ediliyor…{% endif %}</span></div></div>
  {% if vapid %}<button class="mr" id="bil-ac" hidden onclick="bilAc()"><div class="t"><b style="color:var(--p)">Bildirimleri aç</b><span>Rezervasyonun olmayan günün son gününden önceki akşam ve son gün sabahı</span></div></button>
  <button class="mr" id="bil-test" hidden onclick="bilTest()"><div class="t"><b>Deneme bildirimi gönder</b></div></button>
  <button class="mr" id="bil-kapat" hidden onclick="bilKapat()"><div class="t"><b style="color:var(--red)">Bildirimleri kapat</b></div></button>{% endif %}
 </div>
 {% if vapid %}<script>
 var VAPID="{{ vapid }}",SUNUCU={{ 'true' if bildirim_acik else 'false' }};
 function $(i){return document.getElementById(i)}
 function durum(t,ac){$('bil-durum').textContent=t;$('bil-ac').hidden=!!ac;$('bil-test').hidden=!ac;$('bil-kapat').hidden=!ac}
 function b64(s){s=s.replace(/-/g,'+').replace(/_/g,'/');var p=atob(s+'==='.slice((s.length+3)%4));return Uint8Array.from(p,function(c){return c.charCodeAt(0)})}
 var ios=/iphone|ipad|ipod/i.test(navigator.userAgent),pwa=matchMedia('(display-mode: standalone)').matches||navigator.standalone;
 async function kayit(){return navigator.serviceWorker.register('/sw.js',{scope:'/'})}
 async function ilk(){
  if(!('serviceWorker' in navigator)||!('PushManager' in window)){durum(ios&&!pwa?'iPhone\'da önce Paylaş → "Ana Ekrana Ekle" ile uygulamayı ekle, oradan aç.':'Bu tarayıcı bildirimleri desteklemiyor.',false);$('bil-ac').hidden=true;return}
  if(Notification.permission==='denied'){durum('Bildirim izni engellenmiş. Tarayıcı ayarlarından bu siteye izin ver.',false);$('bil-ac').hidden=true;return}
  var r=await kayit(),s=await r.pushManager.getSubscription();
  if(s&&SUNUCU){durum('Açık · son günden önceki akşam 19:00 ve son gün 09:00',true)}else{durum('Kapalı',false)}
 }
 async function bilAc(){
  try{durum('İzin isteniyor…',false);
   var izin=await Notification.requestPermission();if(izin!=='granted'){durum('İzin verilmedi.',false);return}
   var r=await kayit();await navigator.serviceWorker.ready;
   var s=await r.pushManager.getSubscription()||await r.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(VAPID)});
   var y=await fetch('/api/bildirim/abone',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(s.toJSON())});
   var j=await y.json();if(!j.ok){durum(j.hata||'Kaydedilemedi.',false);return}
   SUNUCU=true;durum('Açık · son günden önceki akşam 19:00 ve son gün 09:00',true);
  }catch(e){durum('Hata: '+e.message,false)}
 }
 async function bilTest(){durum('Gönderiliyor…',true);var j=await(await fetch('/api/bildirim/test',{method:'POST'})).json();
  durum(j.ok?'Deneme gönderildi. Birkaç saniye içinde gelmeli.':(j.hata||'Gönderilemedi.'),true)}
 async function bilKapat(){var r=await navigator.serviceWorker.getRegistration(),s=r&&await r.pushManager.getSubscription();
  await fetch('/api/bildirim/iptal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({endpoint:s?s.endpoint:''})});
  if(s)await s.unsubscribe();SUNUCU=false;durum('Kapalı',false)}
 ilk();
 </script>{% endif %}
 <div class="lbl">Oturum</div>
 <div class="meal">
  <form method="post" action="{{ url_for('cikis') }}"><button class="mr"><div class="ico" style="background:var(--reds)">{{ ic('out', 20, 2.2, '#dc3b2f') }}</div>
   <div class="t"><b>Yemekhane hesabından çık</b><span>Tekrar girişte öğrenci no ve kod istenir</span></div></button></form>
  {% if kilitli %}<form method="post" action="{{ url_for('kilitle') }}"><button class="mr"><div class="ico" style="background:var(--bg)">{{ ic('lock', 20, 2.2) }}</div>
   <div class="t"><b>Uygulamayı kilitle</b><span>Bu cihazda uygulama şifresi tekrar sorulur</span></div></button></form>{% endif %}
 </div>
</div>
{% endblock %}"""

TPL["yeni"] = """{% extends "base" %}{% block bodyclass %}notab{% endblock %}{% block content %}
<div class="top2"><a class="bk" href="{{ url_for('home') }}">{{ ic('back', 18, 2.4) }}</a><h2>Rezervasyon yap</h2></div>
{% if err %}<div class="msg err">{{ err }}</div>{% endif %}
<form method="get" class="sec">
 <input type="hidden" name="y" value="{{ y }}"><input type="hidden" name="m" value="{{ m }}">{% if sec %}<input type="hidden" name="sec" value="{{ sec }}">{% endif %}
 {% if aylar|length > 1 %}<div class="lbl">Ay</div><div class="chips">{% for yy, mm in aylar %}
  <a href="?y={{ yy }}&m={{ mm }}&yem={{ yem }}&ogun={{ og }}" class="{{ 'on' if (yy, mm)==(y, m) }}">{{ AYLAR[mm-1] }} {{ yy }}</a>{% endfor %}</div>{% endif %}
 <div class="lbl">Yemekhane</div>
 {% for vid, ad in yemekhaneler %}<label class="opt"><input type="radio" name="yem" value="{{ vid }}" {{ 'checked' if vid==yem }} onchange="this.form.submit()">
  <div class="rd"></div><b>{{ ad }}</b></label>{% endfor %}
 {% if yem %}<div class="lbl">Öğün</div><div class="seg">{% for vid, ad, saat in ogunler %}
  <label><input type="radio" name="ogun" value="{{ vid }}" {{ 'checked' if vid==og }} onchange="this.form.submit()"><b>{{ ad }}</b><span>{{ saat }}</span></label>{% endfor %}</div>{% endif %}
</form>
{% if yem and og %}
<form method="post" action="{{ url_for('rez_sepet') }}" class="sec" id="gunf">
 <input type="hidden" name="y" value="{{ y }}"><input type="hidden" name="m" value="{{ m }}"><input type="hidden" name="yem" value="{{ yem }}"><input type="hidden" name="ogun" value="{{ og }}">
 <div class="lbl">Gün · {{ AYLAR[m-1] }}</div>
 {% if gunler %}<div class="cal">{% for g in gunler %}
  {% if g.var %}<div class="cd has"><div class="w">{{ g.kisa }}</div><div class="n">{{ g.d.day }}</div></div>
  {% else %}<label class="cd"><input type="checkbox" name="d" value="{{ g.d.day }}" {{ 'checked' if g.iso==sec }} onchange="say()"><div class="w">{{ g.kisa }}</div><div class="n">{{ g.d.day }}</div></label>{% endif %}
 {% endfor %}</div>
 <div class="legend"><span><i style="background:var(--oks)"></i>Zaten var</span><span><i style="background:var(--p)"></i>Seçili</span></div>
 {% else %}<div class="card empty">Bu ay için açık gün yok.</div>{% endif %}
 <p class="info">Tutar, seçtiğin günler sepete eklenince sitenin fiyatıyla gösterilir. Onaylamadan para çekilmez.</p>
 <div class="foot"><div class="in"><div class="s">Seçilen<b><span id="adet">0</span> gün</b></div><button class="btn wide grow" id="devam" disabled>Devam</button></div></div>
</form>
<script>function say(){var n=document.querySelectorAll('#gunf input[name=d]:checked').length;document.getElementById('adet').textContent=n;
 document.getElementById('devam').disabled=!n;}say();</script>
{% else %}<p class="info sec" style="margin-top:16px">{{ 'Öğün seç.' if yem else 'Önce yemekhane seç.' }}</p>{% endif %}
{% endblock %}"""

TPL["onay"] = """{% extends "inner" %}{% block inner %}
<div class="sec" style="margin-top:16px">
 <div class="kv"><div><span>Yemekhane</span><b>{{ yemekhane }}</b></div><div><span>Öğün</span><b>{{ ogun }}</b></div>
  <div><span>Günler</span><b>{{ gunler|join(', ') }}</b></div><div class="tot"><span>Toplam</span><b>{{ tutar }} ₺</b></div></div>
 {% if ucretsiz %}<p class="info">Bu öğünler ücretsiz. Onaylayınca rezervasyonun kesinleşir.</p>
 {% else %}<p class="info">Ödeme Ziraat Bankası'nın güvenli sayfasında yeni sekmede açılır. Kart bilgilerini ve SMS şifresini orada girersin; bu uygulama onları görmez.</p>{% endif %}
</div>
<div class="foot"><div class="in">
 <form method="post" action="{{ url_for('rez_vazgec') }}"><button class="btn ghost">Vazgeç</button></form>
 {% if ucretsiz %}<form method="post" action="{{ url_for('rez_onayla') }}" class="grow"><button class="btn wide">Onayla</button></form>
 {% else %}<form method="post" action="{{ url_for('rez_ode') }}" class="grow"><input type="hidden" name="tutar" value="{{ tutar }}"><button class="btn wide">Kartla öde · {{ tutar }} ₺</button></form>{% endif %}
</div></div>
{% endblock %}"""

TPL["iptal"] = """{% extends "inner" %}{% block inner %}
<div class="sec" style="margin-top:16px">
 <div class="kv"><div><span>Tarih</span><b>{{ tarih }}</b></div><div><span>Yemekhane</span><b>{{ yer }}</b></div>
  <div><span>Öğün</span><b>{{ ogun }}</b></div><div><span>Ücret</span><b>{{ ucret }}</b></div></div>
 <p class="info">Site iptal edilen öğünü para iadesi yerine "Açık Rezervasyon" hakkına çeviriyor olabilir.</p>
</div>
<form method="post" class="foot"><input type="hidden" name="tarih" value="{{ iso }}"><input type="hidden" name="ogun" value="{{ ogun }}">
 <div class="in"><a class="btn ghost" href="{{ url_for('rezervasyonlar') }}">Vazgeç</a><button class="btn wide red grow">İptal et</button></div></form>
{% endblock %}"""

TPL["banka"] = """{% extends "inner" %}{% block inner %}
<div class="sec" style="margin-top:14px">
 <div class="kv"><div class="tot"><span>Ödenecek</span><b>{{ tutar }} ₺</b></div></div>
 <div id="durum" class="info" style="display:flex;align-items:center;gap:8px"><span class="dot" style="background:var(--p)"></span>
  <span id="dmetin">Ziraat Bankası güvenli ödeme sayfası açılıyor…</span></div>
 <iframe name="odemeframe" id="frame" title="Banka ödeme sayfası"
  style="width:100%;height:620px;border:1px solid var(--line);border-radius:18px;background:#fff;margin-top:12px"></iframe>
 <p class="info">Kart bilgilerini ve SMS şifresini bankanın kendi sayfasında girersin; bu uygulama onları görmez.
 Ödeme bitince otomatik olarak ana sayfaya dönersin.</p>
 <div class="note" id="takildi" style="display:none;margin:14px 0 0"><b>Ödeme bitti ama burada mı kaldın?</b>
  <p>Banka dönüş sayfası burada gösterilemiyor; durumu kontrol et.</p>
  <div class="row"><a class="btn" href="{{ url_for('home', yenile=1) }}">Kontrol et</a>
  <form method="post" action="{{ url_for('rez_vazgec') }}"><button class="btn ghost" style="width:100%">Vazgeç</button></form></div></div>
</div>
<form id="f" method="post" action="{{ action }}" target="odemeframe" style="display:none">
 {% for k, v in fields %}<input type="hidden" name="{{ k }}" value="{{ v }}">{% endfor %}</form>
<script>
(function(){
 var f=document.getElementById('f'),fr=document.getElementById('frame'),yuk=0,bitti=false;
 fr.addEventListener('load',function(){yuk++;if(yuk>=1)document.getElementById('dmetin').textContent='Ödeme bekleniyor…';
  if(yuk>=3)setTimeout(function(){if(!bitti)document.getElementById('takildi').style.display='';},8000);});
 f.submit();
 function kontrol(){if(bitti)return;fetch('{{ url_for('odeme_durum') }}',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
   if(j.durum==='tamam'){bitti=true;document.getElementById('dmetin').textContent='Ödeme tamamlandı ✓';
    location.replace('{{ url_for('home', odeme='ok') }}');}
   else if(j.durum==='giris'){location.href='{{ url_for('giris') }}';}
   else if(j.durum==='zaman'){document.getElementById('takildi').style.display='';}
  }).catch(function(){});}
 setInterval(kontrol,4000);
 document.addEventListener('visibilitychange',function(){if(!document.hidden)kontrol();});
})();
</script>
{% endblock %}"""

TPL["auth"] = """{% extends "base" %}{% block bodyclass %}auth{% endblock %}{% block content %}
<div class="hd"><div class="logo">{{ ic('bowl', 30, 2, '#fff') }}</div><h1>Yemekhane</h1><p>{{ alt }}</p></div>
<form class="form" method="post">
 {% if err %}<div class="msg err">{{ err }}</div>{% endif %}
 {% block form %}{% endblock %}
</form>
{% endblock %}"""

TPL["login"] = """{% extends "auth" %}{% block form %}
 {% if sms %}<label>SMS doğrulama kodu</label><input name="sms" inputmode="numeric" autofocus autocomplete="one-time-code">
  <div class="hint">Telefonuna gelen kodu gir.</div>
 {% else %}<label>Öğrenci numarası</label><input name="no" value="{{ no }}" inputmode="numeric">
  <label>Resimdeki kod</label><img src="{{ url_for('captcha') }}?t={{ t }}" alt="güvenlik kodu">
  <div class="hint"><a href="{{ url_for('giris') }}" style="color:var(--p);font-weight:700">Yeni kod al</a></div>
  <input name="captcha" inputmode="numeric" autocomplete="off" autofocus>{% endif %}
 <button class="btn wide">Giriş yap</button>
{% endblock %}"""

TPL["kilit"] = """{% extends "auth" %}{% block form %}
 <label>Uygulama şifresi</label><input type="password" name="sifre" autofocus autocomplete="current-password">
 <button class="btn wide">Aç</button>
{% endblock %}"""
