# 골라골라 검색용 정적 페이지 생성기
# 사용: python3 tools/gen_pages.py  (저장소 루트에서, deals.json 기준)
# 만드는 것: /this-week/, /ending/, /c/<분류>/, 홈 TOP20 미리 그리기, sitemap.xml
import json, re, html, os
from datetime import date, datetime, timedelta, timezone

SITE = "https://gollagolla.kr"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "deals.json"), encoding="utf-8"))
META = D.get("meta", {})
TODAY = datetime.now(timezone(timedelta(hours=9))).date()

def to_d(s):
    if not s: return None
    a = [int(v) for v in s.split("-")]
    if len(a) == 3: return date(*a)
    d = date(TODAY.year, a[0], a[1])
    if (d - TODAY).days > 180: d = date(TODAY.year - 1, a[0], a[1])
    elif (TODAY - d).days > 180: d = date(TODAY.year + 1, a[0], a[1])
    return d

items = []
for x in D["items"]:
    e = to_d(x.get("e"))
    if e and e < TODAY: continue
    x = dict(x); x["_e"] = e; x["_s"] = to_d(x.get("s"))
    x["pc"] = round((x["o"] - x["p"]) / x["o"] * 100) if x.get("o", 0) > x["p"] else 0
    items.append(x)
items.sort(key=lambda x: x.get("rk") or 10**9)
ok = [x for x in items if not x.get("chk")]

# 안내 페이지 링크(사이트 맨 아래)
MAIL, IG = "zzz7150@gmail.com", "gollagollakr"
INFO_NAV = [("about/", "소개"), ("privacy/", "개인정보처리방침"), ("contact/", "문의")]
FOOT_LINKS = " · ".join(f'<a href="/{p}">{t}</a>' for p, t in INFO_NAV)
esc = lambda s: html.escape(str(s or ""), quote=True)
won = lambda n: f"{n:,}원"
md = lambda d: f"{d.month}.{d.day}" if d else ""
mon = TODAY - timedelta(days=TODAY.weekday()); sun = mon + timedelta(days=6)
PERIOD = f"{mon.month}월 {mon.day}일~{sun.month}월 {sun.day}일"
WEEK = META.get("week") or f"{TODAY.month}월 {(TODAY.day-1)//7+1}주차"

KW = [(r"논알콜|무알콜", "논알콜"), (r"맥주|와인|샤도네|위스키|짐빔|하이네켄|코젤|소주", "홈술"), (r"하겐다즈|교자|만두|아이스크림|냉동", "냉동실 쟁여템"),
      (r"삼겹|돈육|목살|소고기|한우|닭|갈비", "고기 특가"), (r"단감|사과|귤|딸기|샤인|포도|바나나", "제철 과일"), (r"하리보|젤리|과자|초콜릿|킨더|프링글스|맛밤|견과|쿠키", "간식 쟁이기"),
      (r"커피|캡슐|원두", "홈카페"), (r"햇반|즉석|주먹밥|라면|스팸|통조림", "자취템"), (r"세제|다우니|페브리즈|휴지|티슈|크리넥스|치약|센소다인|리스테린|건전지|듀라셀", "생필품 쟁이기"),
      (r"핫팩|담요|패딩|다운|스타킹|양말|부츠|기모", "추위 대비"), (r"트리|장식|리스|크리스마스", "크리스마스")]
UNIT = {"개": "개", "입": "개", "캔": "캔", "봉": "봉", "롤": "롤", "매": "매", "PR": "켤레", "PK": "개", "P": "개", "팩": "개", "CT": "개", "정": "정"}
def tags(x):
    T = []; n = x["n"].upper()
    m = re.search(r"(\d+)\s*(개|입|캔|봉|롤|매|PR|PK|팩|CT|정|P)(?![A-Z])", n)
    if m and int(m.group(1)) >= 2 and x["p"] / int(m.group(1)) >= 50:
        T.append(f"1{UNIT[m.group(2)]} {round(x['p']/int(m.group(1))):,}원꼴")
    kw = next((t for r, t in KW if re.search(r, x["n"])), None)
    if kw: T.append(kw)
    if x["_e"] and (x["_e"] - TODAY).days <= 3: T.append("곧 마감")
    elif x["pc"] >= 30: T.append(f"{x['pc']}% 할인")
    if len(T) < 3 and x["p"] <= 10000: T.append("만원 이하")
    return T[:3]

def buy(x):
    if not x.get("cp"): return ""
    same = "AFFSDP" in x["cp"]
    return f'<a class="cp" href="{esc(x["cp"])}" target="_blank" rel="noopener sponsored">{"쿠팡 같은 상품 보기" if same else "쿠팡에서 검색"}</a>'

NEWB = lambda x: '<span class="new">NEW</span>' if x.get("nw") else ""
def hist(x):  # 가격 기록(build.py hp/hs): 지난 다른 행사 최저 할인가와 비교
    if not x.get("hp"): return ""
    g, w = x["hp"] - x["p"], md(to_d(x.get("hs")))
    if g > 0: return f'<span class="tg">지난 할인({w})보다 {won(g)} ↓</span>'
    return f'<span class="tg hs">지난 할인({w}) 땐 {won(x["hp"])}</span>' if g < 0 else f'<span class="tg hs">지난 할인({w})과 같은 가격</span>'
def row(i, x):
    tg = hist(x) + "".join(f'<span class="tg">#{esc(t)}</span>' for t in tags(x))
    end = f'{md(x["_e"])}까지' if x["_e"] else "온라인 상시"
    was = f'<s>{won(x["o"])}</s> ' if x["o"] > x["p"] else ""
    code = f' · 상품코드 {esc(x["id"])}' if x.get("id") else ""
    return (f'<li class="it" data-id="{esc(x.get("id",""))}"><span class="no">{i}</span><div class="bd"><h3>{NEWB(x)}{esc(x["n"])}</h3>'
            f'<p class="mt">{esc(x["c"])}{code} · {end}</p>{f"<p class=tgs>{tg}</p>" if tg else ""}</div>'
            f'<div class="pr"><span class="sl">코스트코 매장가</span>{was}<b>{won(x["p"])}</b>'
            f'{f"<em>-{x[chr(112)+chr(99)]}%</em>" if x["pc"] else ""}{buy(x)}</div></li>')

CSS = """.new{display:inline-block;vertical-align:2px;margin-right:6px;background:var(--red);color:#fff;font-size:12px;font-weight:800;line-height:1;padding:3px 6px;border-radius:4px}:root{color-scheme:light dark;--bg:light-dark(#f4f1ea,#15110f);--paper:light-dark(#fff,#211b18);--ink:light-dark(#16110f,#f7f2ec);--mute:light-dark(#4f4741,#cdc3b9);--red:light-dark(#d4211a,#ff6a5e);--line:light-dark(#e3dbd0,#3d342f)}
*{box-sizing:border-box;min-width:0}body{margin:0;letter-spacing:-.01em;background:var(--bg);color:var(--ink);font:400 17px/1.6 "Pretendard Variable",Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;word-break:keep-all}
a{color:inherit}.top{background:var(--red);color:#fff;padding:12px max(5vw,16px)}.top a{color:#fff;font-weight:800;font-size:22px;text-decoration:none}
.disc{background:#ffd400;color:#16110f;font-size:15px;font-weight:700;text-align:center;padding:6px 12px}
main{max-width:980px;margin:0 auto;padding:28px max(4vw,16px) 40px}h1{font-size:clamp(28px,5vw,40px);line-height:1.2;margin:0 0 8px;font-weight:800}
.lead{color:var(--mute);margin:0 0 18px}.nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}.nav a{border:2px solid var(--line);border-radius:20px;padding:6px 14px;text-decoration:none;font-weight:700;font-size:16px;background:var(--paper)}
ol{list-style:none;margin:0;padding:0}.it{display:grid;grid-template-columns:36px minmax(0,1fr) auto;gap:12px;padding:14px;background:var(--paper);border:1px solid var(--line);border-radius:12px;margin-bottom:10px;align-items:start}
.no{font-weight:800;font-size:20px;text-align:center;background:var(--bg);border-radius:8px;line-height:36px}.it h3{margin:0;font-size:17px;line-height:1.4}.mt{margin:2px 0 0;color:var(--mute);font-size:16px}
.tgs{margin:6px 0 0;display:flex;flex-wrap:wrap;gap:4px}.tg{font-size:15px;font-weight:700;color:var(--red);background:light-dark(#fdecea,#3a1d1a);padding:2px 8px;border-radius:4px}.tg.hs{color:var(--mute);background:var(--bg)}
.pr{text-align:right;white-space:nowrap}.sl{display:block;font-size:13px;color:var(--mute);font-weight:700}.pr s{color:var(--mute);font-size:16px}.pr b{display:block;font-weight:800;font-size:21px;color:var(--red)}
.pr em{font-style:normal;font-weight:800;background:#ffd400;color:#16110f;padding:1px 6px;border-radius:4px;font-size:15px}.cp{display:inline-flex;margin-top:8px;min-height:40px;align-items:center;padding:0 12px;border-radius:8px;background:var(--ink);color:var(--paper);text-decoration:none;font-weight:700;font-size:16px}a.cp[href*="coupang.com"]{background:#d62b1f;color:#fff;border:2px solid transparent}@media(prefers-color-scheme:dark){:root:not([data-theme="light"]) a.cp[href*="coupang.com"]{border-color:rgba(255,255,255,.55)}}:root[data-theme="dark"] a.cp[href*="coupang.com"]{border-color:rgba(255,255,255,.55)}
.cta{display:block;text-align:center;margin:24px 0;padding:16px;border-radius:12px;background:var(--red);color:#fff;font-weight:800;text-decoration:none;font-size:18px}
footer{color:var(--mute);font-size:16px;text-align:center;padding:20px}
@media(max-width:600px){.it{grid-template-columns:32px minmax(0,1fr)}.pr{grid-column:2;text-align:left;white-space:normal;display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px}.pr .sl{width:100%}.pr b{display:inline}.pr .cp{margin-top:4px}}"""

# 매장 탭: 메인·코스트코 페이지·이케아 페이지 맨 위
EM_PATH = os.path.join(ROOT, "emart.json")
EMD = json.load(open(EM_PATH, encoding="utf-8")) if os.path.exists(EM_PATH) else {"meta": {}, "items": []}
em = [x for x in EMD.get("items", []) if not x.get("e") or to_d(x["e"]) >= TODAY]
EM_OLD = not em and bool(EMD.get("items"))   # 새 전단이 아직 없으면 지난 전단을 '지난 전단'으로 표시해서 계속 보여줌(12-11 사용자 요청)
if EM_OLD: em = list(EMD["items"])
# 이마트 순위(코스트코와 같은 기준): 지난 전단에도 있던 상품은 뒤로, 새 상품·소모품 앞으로, 주류 뒤로. 전단은 data/emart/<시작일>.json에 쌓아 비교
from scoring import CONS, LIQUOR, NEW_PT, CARRY_PT, CONS_PT, LIQUOR_PT
_es = EMD.get("meta", {}).get("s", "")
_hd = os.path.join(ROOT, "data", "emart"); os.makedirs(_hd, exist_ok=True)
if _es and EMD.get("items"):
    _hp = os.path.join(_hd, f"{_es}.json")
    if not os.path.exists(_hp): json.dump(EMD, open(_hp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
_prevf = sorted(f for f in os.listdir(_hd) if f.endswith(".json") and f[:-5] < _es)
_key = lambda n: re.sub(r"\s+|\(.*?\)", "", n)
_prevn = {_key(y["n"]) for y in json.load(open(os.path.join(_hd, _prevf[-1]), encoding="utf-8")).get("items", [])} if _prevf else set()
for x in em:
    pc = (x["o"] - x["p"]) / x["o"] * 100 if x.get("o") else 0
    s_new = (CARRY_PT if _key(x["n"]) in _prevn else NEW_PT) if _prevn else 0
    s_cons = LIQUOR_PT if LIQUOR.search(x["n"]) else (CONS_PT if CONS.search(x["n"]) else 0)
    s_price = 4 if x["p"] <= 10000 else 2 if x["p"] <= 30000 else -3 if x["p"] > 100000 else 0
    x["sc"] = round(s_new + s_cons + s_price + min(pc, 50) / 5 + (2 if x.get("o") else 0), 1)
CPP = os.path.join(ROOT, "coupang.json")   # 쿠팡 탭(12-12): tools/coupang_deals.py가 매일 만듦
CPD = json.load(open(CPP, encoding="utf-8")) if os.path.exists(CPP) else {"meta": {}, "items": []}
CP = [x for x in CPD.get("items", []) if x.get("n") and x.get("url")]
CSS += '.st[href="/coupang/"]{border-color:#d62b1f;color:#d62b1f}.st.on[href="/coupang/"]{background:#d62b1f;color:#fff;border-color:#d62b1f}'
CSS += ".top{display:flex;align-items:center;gap:6px 14px;flex-wrap:wrap}.top a{display:inline-flex;align-items:center;gap:8px}.top a small{font-weight:700;font-size:15px;background:#fff;color:var(--red);padding:2px 8px;border-radius:4px}.top .slg{font-size:15px;font-weight:600;opacity:.95}@media(max-width:700px){.top .slg{display:none}}"  # 머리줄 배지·멘트(12-12)
STORES = [("", "코스트코")] + ([("emart/", "이마트")] if em else []) + [("ikea/", "이케아")] + ([("coupang/", "쿠팡")] if CP else [])  # 이마트는 emart.json(Aside 수집)에 행사 중 상품 있을 때만
def stores(active):
    return '<nav class="stores" aria-label="매장">' + "".join(
        f'<a class="st{" on" if p == active else ""}" href="/{p}"{" aria-current=page" if p == active else ""}>{t}</a>' for p, t in STORES) + \
        '<a class="st yt" href="https://www.youtube.com/@golla_golla" target="_blank" rel="noopener" onclick="try{goatcounter.count({path:\'click/youtube\',event:true})}catch(_){}">▶ 영상</a></nav>'  # 유튜브 채널(12-07 사용자 요청: 탭 옆 버튼)
CSS += "@media(max-width:600px){.cp,.st,.nav a,.more,.cta{font-size:19px!important;font-weight:800;min-height:52px}.cp{padding:0 18px}.nav a{padding:10px 16px}.mt,.tg,.sl,.lead,.pr s,.ctl select,.ctl input{font-size:17px!important}}"  # 폰에서 글씨·버튼 크게(12-07)
CSS += ".stores{display:flex;gap:6px;padding:10px max(4vw,16px);background:var(--paper);border-bottom:1px solid var(--line);overflow-x:auto}.st{flex:none;display:inline-flex;align-items:center;gap:4px;min-height:40px;padding:0 16px;border-radius:20px;font-weight:800;font-size:16px;text-decoration:none;border:2px solid var(--line);color:var(--ink);background:var(--paper)}.st.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}.st.off{color:var(--mute);border-style:dashed}.st small{font-size:12px;font-weight:700}.st.yt{border-color:#ff0033;color:#ff0033}@media(max-width:600px){.stores{gap:6px;overflow:visible}.stores .st{flex:1 1 0;justify-content:center;padding:0 4px!important;font-size:17px!important;white-space:nowrap}}"

PAGES = []  # (path, title)
def page(path, title, desc, h1, lead, rows, extra_nav=True):
    url = f"{SITE}/{path}" if path else f"{SITE}/"
    nav = "".join(f'<a href="/{p}">{esc(t)}</a>' for p, t in NAV if p != path) if extra_nav else ""
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": x["n"]} for i, x in enumerate(rows[:20])]}
    body = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="골라골라"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script data-goatcounter="https://gollagolla.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><script>/* 구매 버튼 클릭 집계(이동은 막지 않음) */document.addEventListener("click",e=>{{const a=e.target.closest("a.cp,a.gbtn");if(!a)return;const card=a.closest("article,.row,.it,.hot,.pick");const code=(card&&(card.dataset.id||(card.querySelector(".code")||{{}}).textContent)||"").replace(/[^\\d]/g,"");const who=a.classList.contains("naver")?"naver":"coupang";try{{window.goatcounter&&window.goatcounter.count&&window.goatcounter.count({{path:"click/"+who,event:true}}),window.goatcounter.count({{path:"click/"+who+(code?"/"+code:""),title:(card&&(card.querySelector("b,.nm,h3")||{{}}).textContent||"").trim().slice(0,60),event:true}})}}catch(_){{}}}},true);</script><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script><style>{CSS}</style></head><body>
<div class="disc">이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</div>
<header class="top"><a href="/">골라골라 <small>이번주 할인 전단</small></a><span class="slg">마트 가기 전, 시동 걸기 전에 1분만 보고 가세요</span></header>{stores("")}<main><h1>{esc(h1)}</h1><p class="lead">{esc(lead)}</p><nav class="nav">{nav}</nav>
<p class="mt">가격은 코스트코 매장 행사가예요. 지점마다 행사·재고가 다를 수 있어요. ‘쿠팡’ 버튼은 제휴 링크이고 쿠팡 가격·용량은 다를 수 있어요.</p>
<ol>{''.join(row(i+1, x) for i, x in enumerate(rows))}</ol>
<a class="cta" href="/">이번 주 할인 {len(items)}개 전체 보기 →</a></main>
<footer>{FOOT_LINKS}<br>골라골라는 코스트코 공식 사이트가 아니에요 · {TODAY.year}년 {TODAY.month}월 {TODAY.day}일 기준</footer></body></html>"""
    out = os.path.join(ROOT, path, "index.html") if path else None
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(body)
    PAGES.append(path)

CATS = [("food", "식품", ["식품"]), ("living", "생활용품", ["화장품/미용/제지", "공구/생활/자동차"]), ("kitchen", "주방·홈", ["홈/키친"]),
        ("health", "건강·영양제", ["건강/영양제"]), ("fashion", "의류·잡화", ["의류/가방/잡화"]), ("digital", "가전·디지털", ["디지털/TV/컴퓨터", "대형/생활가전"])]
ending = [x for x in ok if x["_e"] and (x["_e"] - TODAY).days <= 5]
NAV = [("this-week/", "이번 주 할인 TOP"), ("ending/", "마감 임박")] + [(f"c/{s}/", n) for s, n, _ in CATS]

page("this-week/", f"이번 주 코스트코 할인 TOP 50 ({PERIOD}) | 골라골라", f"{WEEK} 코스트코 매장 할인 {len(items)}개 중 인기 상위 50개. 할인가·행사기간·상품코드 정리.",
     f"이번 주 코스트코 할인 TOP 50", f"{WEEK} · {PERIOD} · 할인 {len(items)}개 중 자주 사는 식품·생활용품 위주 인기순", ok[:50])
page("ending/", f"코스트코 마감 임박 할인 {len(ending)}개 ({TODAY.month}월 {TODAY.day}일 기준) | 골라골라", f"5일 안에 끝나는 코스트코 매장 할인 {len(ending)}개. 마감일·할인가·상품코드 정리.",
     "곧 끝나는 코스트코 할인", f"5일 안에 행사가 끝나는 상품 {len(ending)}개 · 인기순", ending[:60])
for slug, name, cs in CATS:
    L = [x for x in ok if x["c"] in cs]
    if not L: continue
    page(f"c/{slug}/", f"이번 주 코스트코 {name} 할인 TOP {min(30,len(L))} ({PERIOD}) | 골라골라", f"코스트코 {name} 할인 {len(L)}개 중 인기 상위. 할인가·행사기간·상품코드 정리.",
         f"이번 주 코스트코 {name} 할인", f"{WEEK} · {name} 할인 {len(L)}개 중 인기순", L[:30])

IK_CSS_ALL = ".old{background:#ffd400;color:#16110f;font-weight:800;border-radius:10px;padding:10px 14px;margin:0 0 14px}.ctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 14px}.ctl select,.ctl input{font:inherit;font-size:16px;min-height:44px;padding:0 10px;border-radius:10px;border:2px solid var(--line);background:var(--paper);color:var(--ink)}.ctl input{flex:1 1 200px}.more{display:block;width:100%;font:inherit;font-weight:800;min-height:48px;border-radius:12px;border:2px solid var(--ink);background:var(--paper);color:var(--ink);cursor:pointer;margin-top:6px}"
# 전단·행사 이미지 줄 + 페이지 안에서 크게 보기(12-12 사용자 요청: 이마트·이케아로 내보내지 않고 머물게). 이미지는 tools/flyers.py가 미리 받아둠
FLY_CSS = ".fly{background:var(--paper);border:2px solid var(--ink);border-radius:14px;padding:14px;margin:0 0 16px}.fly .fh{display:flex;justify-content:space-between;align-items:baseline;gap:8px}.fly .fh b{font-size:18px}.fly .fh span{font-size:13px;color:var(--mute);white-space:nowrap}.strip{display:flex;align-items:flex-start;gap:8px;overflow-x:auto;margin:10px -14px 0;padding:0 14px 6px}.fth{flex:0 0 92px;background:none;border:0;padding:0;text-align:left;color:var(--ink);font:inherit;cursor:zoom-in}.fth img{width:92px;height:130px;object-fit:cover;object-position:top;border-radius:8px;border:1px solid var(--line);display:block;background:#fff}.fth.sq{flex-basis:120px}.fth.sq img{width:120px;height:120px}.fth small{display:block;font-size:12px;color:var(--mute);margin-top:3px;line-height:1.3}.fth small b{color:var(--ink)}.fly .hint{font-size:12px;color:var(--mute);margin:6px 0 0;text-align:center}.it .bd{display:flow-root}.fm{float:right;width:64px;margin:0 0 4px 10px;padding:0;border:0;background:none;cursor:zoom-in;text-align:center;font:inherit;color:var(--mute)}.fm img{width:58px;height:80px;object-fit:cover;object-position:top;border-radius:6px;border:1px solid var(--line);display:block;background:#fff}.fm.sq img{height:58px}.fm small{display:block;font-size:11px;line-height:1.3;margin-top:2px}.flb{position:fixed;inset:0;background:rgba(0,0,0,.88);display:none;flex-direction:column;align-items:center;justify-content:center;padding:16px;z-index:50}.flb.on{display:flex}.flb img{max-width:100%;max-height:76vh;border-radius:8px;background:#fff}.flb .bar{display:flex;justify-content:space-between;align-items:center;gap:10px;width:100%;max-width:760px;color:#fff;margin-bottom:10px;font-weight:700}.flb button{font:inherit;font-weight:800;cursor:pointer}.flb .x{background:#fff;color:#111;border:0;border-radius:20px;padding:6px 14px}.flb .nv{display:flex;gap:10px;margin-top:12px}.flb .nv button{background:rgba(255,255,255,.15);color:#fff;border:1px solid rgba(255,255,255,.5);border-radius:20px;padding:8px 18px}.flb small{color:#ddd;font-size:12px;margin-top:8px}"
FLY_JS = """<script>(function(){var P=[].slice.call(document.querySelectorAll(".fth")).map(function(b){return{src:b.dataset.full,cap:b.dataset.cap}}),lb=document.getElementById("flb");if(!lb||!P.length)return;var im=lb.querySelector("img"),t=lb.querySelector(".t"),i=0;
function show(k){i=(k+P.length)%P.length;im.src=P[i].src;im.alt=P[i].cap;t.textContent=P[i].cap;lb.classList.add("on");try{window.goatcounter&&goatcounter.count({path:"click/flyer",event:true})}catch(_){}}
document.addEventListener("click",function(e){var b=e.target.closest("[data-pg]");if(b){e.preventDefault();show(+b.dataset.pg-1);return}if(!lb.classList.contains("on"))return;if(e.target.closest(".x")||e.target===lb)lb.classList.remove("on");else if(e.target.closest(".pv"))show(i-1);else if(e.target.closest(".nx"))show(i+1)});
document.addEventListener("keydown",function(e){if(!lb.classList.contains("on"))return;if(e.key==="Escape")lb.classList.remove("on");else if(e.key==="ArrowLeft")show(i-1);else if(e.key==="ArrowRight")show(i+1)})})();</script>"""
def fly_box(title, sub, pics, note, sq=False):
    if not pics: return ""
    k = "fth sq" if sq else "fth"
    th = ""
    for i, (u, b, s) in enumerate(pics):
        cap = b + (" · " + s if s else "")
        br = "<br>" + esc(s) if s else ""
        th += f'<button type="button" class="{k}" data-pg="{i + 1}" data-full="{esc(u.replace("_s.jpg", ".jpg"))}" data-cap="{esc(cap)}"><img src="{esc(u)}" alt="{esc(b)}" loading="lazy"><small><b>{esc(b)}</b>{br}</small></button>'
    return (f'<section class="fly"><div class="fh"><b>{esc(title)}</b><span>{esc(sub)}</span></div><div class="strip">{th}</div><p class="hint">누르면 크게 볼 수 있어요 · {esc(note)}</p></section>'
            f'<div class="flb" id="flb" role="dialog" aria-modal="true" aria-label="크게 보기"><div class="bar"><span class="t"></span><button type="button" class="x">닫기 ✕</button></div><img alt=""><div class="nv"><button type="button" class="pv">‹ 이전</button><button type="button" class="nx">다음 ›</button></div><small>{esc(note)}</small></div>')
def fmini(pg, u, label, sq=False):
    k = "fm sq" if sq else "fm"
    return f'<button type="button" class="{k}" data-pg="{pg}"><img src="{esc(u)}" alt="" loading="lazy"><small>{esc(label)}</small></button>'
def _sfx(d, pre, i):
    return "_s" if os.path.exists(os.path.join(ROOT, d, "flyer" if d == "emart" else "banner", f"{pre}{i + 1}_s.jpg")) else ""
_ibp = os.path.join(ROOT, "ikea_banners.json")
_ibj = json.load(open(_ibp, encoding="utf-8")) if os.path.exists(_ibp) else {}
_ib = _ibj.get("items") or []
_ibf = [os.path.join(ROOT, "ikea", "banner", f"b{i + 1}.jpg") for i in range(len(_ib))]
IK_PICS = [(f"/ikea/banner/b{i + 1}{_sfx('ikea', 'b', i)}.jpg?v={TODAY.isoformat()}", b.get("cap", ""), b.get("sub", "")) for i, b in enumerate(_ib)] if _ib and all(os.path.exists(f) for f in _ibf) else []
IK_KP = {b["k"]: [i + 1, IK_PICS[i][0], b.get("m") or b.get("cap", "")] for i, b in enumerate(_ib) if b.get("k")} if IK_PICS else {}
IK_CHK = f'{md(to_d(_ibj["checked"]))} 확인' if _ibj.get("checked") else ""

# 이케아 할인: ikea.json(tools/ikea.py) → /ikea/ (앞 40개는 미리 그리고, 나머지·필터는 화면에서)
IK_PATH = os.path.join(ROOT, "ikea.json")
if os.path.exists(IK_PATH):
    IK = json.load(open(IK_PATH, encoding="utf-8")); ik = IK["items"]; ikm = IK.get("meta", {})
    ik = [x for x in ik if not x.get("e") or to_d(x["e"]) >= TODAY]
    ik.sort(key=lambda x: -(x.get("sc") or 0))
    def irow(i, x):
        end = f'{md(to_d(x["e"]))}까지' if x.get("e") else "상시 인하"
        tg = "".join(f'<span class="tg{c}">{esc(t)}</span>' for t, c in [(x["k"], ""), ("마지막 기회", "") if x.get("lc") else (None, None)] if t)
        mi = fmini(IK_KP[x["k"]][0], IK_KP[x["k"]][1], IK_KP[x["k"]][2], True) if x["k"] in IK_KP else ""
        return (f'<li class="it"><span class="no">{i}</span><div class="bd">{mi}<h3>{esc(x["n"])}</h3><p class="mt">{esc(x["d"])} · {esc(x["c"])} · {end}</p>'
                f'<p class="tgs">{tg}</p></div><div class="pr"><span class="sl">이케아 가격</span><s>{won(x["o"])}</s> <b>{won(x["p"])}</b><em>-{x["pc"]}%</em>'
                f'<a class="cp" href="{esc(x["url"])}" target="_blank" rel="noopener">이케아에서 보기</a></div></li>')
    ends = sorted({x["e"] for x in ik if x.get("e")})
    kc = {k: sum(1 for x in ik if x["k"] == k) for k in ("기간 한정", "가격 인하")}
    cats = sorted({x["c"] for x in ik if x["c"]}, key=lambda c: -sum(1 for x in ik if x["c"] == c))
    title = f"이케아 할인 {len(ik)}개 모아보기 ({TODAY.month}월 {TODAY.day}일 기준) | 골라골라"
    desc = f"이케아 코리아 기간 한정 할인 {kc['기간 한정']}개, 가격 인하 {kc['가격 인하']}개를 할인율순으로 정리. 할인가·기존가·행사 기간."
    mend = max(ends, key=lambda e: sum(1 for x in ik if x.get('e') == e)) if ends else ''
    lead = f"기간 한정 할인 {kc['기간 한정']}개{f' (대부분 {md(to_d(mend))}까지)' if mend else ''} · 가격 인하 {kc['가격 인하']}개 · {ikm.get('updated','')} 확인"
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "이케아 할인", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": x["n"]} for i, x in enumerate(ik[:20])]}
    IK_JS = """<script>(function(){var $=function(i){return document.getElementById(i)},D=[],shown=40,
won=function(n){return Number(n).toLocaleString("ko-KR")+"원"},esc=function(s){return String(s==null?"":s).replace(/[&<>"']/g,function(m){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m]})},
md=function(e){return e?(+e.slice(5,7))+"."+(+e.slice(8,10)):""};
function row(i,x){var end=x.e?md(x.e)+"까지":"상시 인하",kp=(window.__ikkp||{})[x.k];return '<li class="it"><span class="no">'+i+'</span><div class="bd">'+(kp?'<button type="button" class="fm sq" data-pg="'+kp[0]+'"><img src="'+esc(kp[1])+'" alt="" loading="lazy"><small>'+esc(kp[2])+'</small></button>':'')+'<h3>'+esc(x.n)+'</h3><p class="mt">'+esc(x.d)+' · '+esc(x.c)+' · '+end+'</p><p class="tgs"><span class="tg">'+esc(x.k)+'</span>'+(x.lc?'<span class="tg">마지막 기회</span>':'')+'</p></div><div class="pr"><span class="sl">이케아 가격</span><s>'+won(x.o)+'</s> <b>'+won(x.p)+'</b><em>-'+x.pc+'%</em><a class="cp" href="'+esc(x.url)+'" target="_blank" rel="noopener">이케아에서 보기</a></div></li>'}
function draw(){var k=$("ik_k").value,c=$("ik_c").value,q=$("ik_q").value.trim().toLowerCase(),so=$("ik_s").value,today=new Date(Date.now()+9*36e5).toISOString().slice(0,10);
var L=D.filter(function(x){return(!x.e||x.e>=today)&&(!k||x.k===k)&&(!c||x.c===c)&&(!q||(x.n+" "+x.d).toLowerCase().indexOf(q)>=0)});
var f={sc:function(a,b){return(b.sc||0)-(a.sc||0)},pc:function(a,b){return b.pc-a.pc||b.rc-a.rc},amt:function(a,b){return(b.o-b.p)-(a.o-a.p)},low:function(a,b){return a.p-b.p},rev:function(a,b){return b.rc-a.rc},end:function(a,b){return(a.e||"9")<(b.e||"9")?-1:1}}[so];L.sort(f);
$("ik_n").textContent=L.length+"개";$("ik_list").innerHTML=L.slice(0,shown).map(function(x,i){return row(i+1,x)}).join("")||'<li class="mt">조건에 맞는 상품이 없어요</li>';$("ik_more").hidden=shown>=L.length}
["ik_k","ik_c","ik_s","ik_q"].forEach(function(i){$(i).addEventListener("input",function(){shown=40;draw()})});$("ik_more").addEventListener("click",function(){shown+=40;draw()});
fetch("/ikea.json?v="+Math.floor(Date.now()/36e5)).then(function(r){return r.json()}).then(function(j){D=j.items;draw()}).catch(function(){});
document.addEventListener("click",function(e){var a=e.target.closest("a.cp");if(!a)return;try{window.goatcounter&&goatcounter.count({path:"click/ikea",event:true})}catch(_){}},true)})();</script>"""
    ctl = ('<div class="ctl"><select id="ik_k"><option value="">할인 전체</option><option>기간 한정</option><option>가격 인하</option></select>'
           f'<select id="ik_c"><option value="">카테고리 전체</option>{"".join(f"<option>{esc(c)}</option>" for c in cats)}</select>'
           '<select id="ik_s"><option value="sc">추천순 (생활용품·소모품 먼저)</option><option value="pc">할인율 높은 순</option><option value="amt">할인 금액 큰 순</option><option value="rev">리뷰 많은 순</option><option value="low">낮은 가격 순</option><option value="end">마감 임박 순</option></select>'
           '<input id="ik_q" type="search" placeholder="상품 이름 검색 (예: 러그, 수납)"><span class="mt" id="ik_n"></span></div>')
    url = f"{SITE}/ikea/"
    html_ = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="골라골라"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script data-goatcounter="https://gollagolla.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script><style>{CSS}{IK_CSS_ALL}{FLY_CSS}</style></head><body>
<header class="top"><a href="/">골라골라 <small>이번주 할인 전단</small></a><span class="slg">마트 가기 전, 시동 걸기 전에 1분만 보고 가세요</span></header>{stores("ikea/")}<main><h1>이케아 할인 모아보기</h1><p class="lead">{esc(lead)}</p>
<p class="mt">이케아 코리아 온라인 기준 가격이에요. 매장·재고에 따라 다를 수 있고, 기간 한정 할인은 재고 소진 시 일찍 끝날 수 있어요.</p>
{fly_box("지금 이케아 행사", IK_CHK, IK_PICS, "출처: IKEA", True)}{ctl}<ol id="ik_list">{''.join(irow(i+1, x) for i, x in enumerate(ik[:40]))}</ol><button type="button" class="more" id="ik_more">더 보기</button>
<a class="cta" href="/">코스트코 이번 주 할인 보러 가기 →</a></main>
<footer>{FOOT_LINKS}<br>골라골라는 이케아 공식 사이트가 아니에요 · 이케아 가격 {esc(ikm.get('updated',''))} 확인</footer><script>window.__ikkp={json.dumps(IK_KP, ensure_ascii=False)};</script>{IK_JS}{FLY_JS}</body></html>"""
    os.makedirs(os.path.join(ROOT, "ikea"), exist_ok=True)
    open(os.path.join(ROOT, "ikea", "index.html"), "w", encoding="utf-8").write(html_)
    PAGES.append("ikea/")

# 안내 페이지(소개·개인정보처리방침·문의): 애드센스 등 심사용, 사이트 맨 아래 링크
INFO_CSS = "main h2{font-size:20px;margin:28px 0 8px;font-weight:800}main ul{padding-left:20px}main li{margin-bottom:6px}.box{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:16px;margin:12px 0}.box a{font-weight:800}footer a{color:inherit}"
def info(path, title, desc, h1, body_html):
    url = f"{SITE}/{path}"
    out = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="골라골라"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script data-goatcounter="https://gollagolla.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><style>{CSS}{INFO_CSS}</style></head><body>
<header class="top"><a href="/">골라골라 <small>이번주 할인 전단</small></a><span class="slg">마트 가기 전, 시동 걸기 전에 1분만 보고 가세요</span></header><main><h1>{esc(h1)}</h1>
{body_html}
<a class="cta" href="/">이번 주 코스트코 할인 보러 가기 →</a></main>
<footer>{FOOT_LINKS}<br>골라골라는 코스트코 공식 사이트가 아니에요</footer></body></html>"""
    os.makedirs(os.path.join(ROOT, path), exist_ok=True)
    open(os.path.join(ROOT, path, "index.html"), "w", encoding="utf-8").write(out)
    PAGES.append(path)

info("about/", "골라골라 소개 | 코스트코 이번주 할인 모아보기", "골라골라는 매주 코스트코 매장 할인 상품을 한곳에 모아 인기순으로 정리하는 사이트예요.", "골라골라 소개", f"""
<p class="lead">코스트코 이번 주 할인, 한 번에 골라보는 곳</p>
<p>골라골라는 매주 바뀌는 코스트코 매장 할인 상품을 한곳에 모아서 보기 쉽게 정리하는 개인 운영 사이트예요. 장보러 가기 전에 "이번 주엔 뭐가 싸지?"를 빠르게 확인할 수 있도록 만들었어요.</p>
<h2>무엇을 보여주나요</h2>
<ul><li>이번 주 코스트코 매장 할인 상품 전체 (할인가·정상가·행사 기간·상품코드)</li>
<li>자주 사는 식품·생활용품 위주의 인기 순위, 이번 주 새로 들어온 할인, 곧 끝나는 할인</li>
<li>식품·생활용품·주방·건강·의류·가전 분류별 모아보기</li></ul>
<h2>정보는 어디서 오나요</h2>
<p>매주 받는 코스트코 매장 할인 리스트를 기준으로 매주 월요일에 업데이트해요. 인기 순위는 검색 추이, 온라인 반응, 가격대, 할인율, 계절성 같은 공개 신호를 합쳐 만든 추정 순위예요. 실제 판매량은 공개되지 않아요.</p>
<p>지점마다 행사 여부·재고·가격이 다를 수 있으니 구매 전에 매장에서 한 번 더 확인해 주세요. 골라골라는 코스트코와 관련 없는 개인 사이트예요.</p>
<h2>운영 방식</h2>
<p>사이트 일부 링크는 쿠팡 파트너스 제휴 링크예요. 이 링크로 구매하면 운영자가 일정액의 수수료를 받을 수 있고, 구매자가 내는 가격은 같아요. 앞으로 사이트 운영을 위해 광고가 붙을 수 있어요.</p>
<h2>소식 받기</h2>
<p>인스타그램 <a href="https://www.instagram.com/{IG}/" target="_blank" rel="noopener">@{IG}</a>에 매일 할인 상품을 골라 올려요. 궁금한 점은 <a href="/contact/">문의</a>로 남겨주세요.</p>""")

info("privacy/", "개인정보처리방침 | 골라골라", "골라골라(gollagolla.kr) 개인정보처리방침", "개인정보처리방침", f"""
<p class="lead">시행일: 2026년 12월 3일</p>
<p>골라골라(gollagolla.kr, 이하 "사이트")는 이용자의 개인정보를 소중히 다루며 「개인정보 보호법」 등 관련 법령을 지켜요. 사이트는 회원가입·로그인 없이 누구나 이용할 수 있어요.</p>
<h2>1. 수집하는 정보와 목적</h2>
<ul><li><b>방문 통계</b>: 방문 페이지, 유입 경로, 브라우저·기기 종류, 대략적인 국가 정보. 사이트 개선을 위해 GoatCounter로 수집하며, 개인을 알아볼 수 있는 정보는 저장하지 않아요.</li>
<li><b>문의</b>: 이메일·인스타그램 DM으로 문의할 때 보내주신 연락처와 내용. 답변 목적으로만 사용해요.</li></ul>
<h2>2. 보유 기간</h2>
<p>문의 내용은 답변을 마친 뒤 1년 안에 지우고, 방문 통계는 서비스 개선 목적이 끝나면 지워요. 법령에서 따로 보관하도록 정한 경우에는 그 기간 동안 보관해요.</p>
<h2>3. 제3자 제공·처리 위탁</h2>
<p>이용자의 개인정보를 다른 곳에 팔거나 제공하지 않아요. 다만 사이트 운영을 위해 아래 서비스를 이용해요.</p>
<ul><li>GitHub Pages: 사이트 호스팅</li><li>GoatCounter: 방문 통계</li><li>Google Fonts: 글꼴 제공</li></ul>
<h2>4. 쿠키와 광고</h2>
<ul><li>사이트에는 쿠팡 파트너스 제휴 링크가 있어요. 링크를 눌러 쿠팡으로 이동하면 쿠팡의 개인정보처리방침이 적용돼요.</li>
<li>사이트에 Google 애드센스 등 제3자 광고가 게재될 수 있어요. Google을 포함한 광고 사업자는 쿠키를 사용해 이용자의 이전 방문 기록을 바탕으로 광고를 보여줄 수 있어요.</li>
<li>맞춤 광고는 <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google 광고 설정</a>에서 끌 수 있고, 브라우저 설정에서 쿠키 저장을 거부할 수도 있어요. 자세한 내용은 <a href="https://policies.google.com/technologies/ads?hl=ko" target="_blank" rel="noopener">Google 광고 정책</a>에서 볼 수 있어요.</li></ul>
<h2>5. 이용자의 권리</h2>
<p>이용자는 언제든 자신의 개인정보 열람·정정·삭제·처리 정지를 요청할 수 있어요. 아래 연락처로 요청하면 지체 없이 처리할게요.</p>
<h2>6. 개인정보 보호책임자</h2>
<div class="box">골라골라 운영자<br>이메일: <a href="mailto:{MAIL}">{MAIL}</a><br>인스타그램: <a href="https://www.instagram.com/{IG}/" target="_blank" rel="noopener">@{IG}</a></div>
<p>개인정보 침해 신고·상담은 개인정보침해신고센터(privacy.kisa.or.kr, 국번 없이 118)에서도 받을 수 있어요.</p>
<h2>7. 방침 변경</h2>
<p>이 방침이 바뀌면 이 페이지에 시행일과 함께 알려드려요.</p>""")

info("contact/", "문의 | 골라골라", "골라골라에 궁금한 점이나 가격 오류를 알려주세요. 인스타그램 DM이나 이메일로 받아요.", "문의하기", f"""
<p class="lead">궁금한 점, 가격 오류 제보, 제휴 문의 모두 환영해요.</p>
<div class="box"><b>인스타그램 DM (가장 빨라요)</b><br><a href="https://www.instagram.com/{IG}/" target="_blank" rel="noopener">@{IG}</a> 에 DM 보내주세요.</div>
<div class="box"><b>이메일</b><br><a href="mailto:{MAIL}">{MAIL}</a></div>
<h2>이런 걸 알려주시면 좋아요</h2>
<ul><li>가격·행사 기간이 매장과 다를 때: 상품명(또는 상품코드)과 지점 이름</li>
<li>링크가 안 열리거나 화면이 깨질 때: 사용하는 기기와 화면 캡처</li>
<li>보고 싶은 정리 주제나 기능 제안</li></ul>
<p class="mt">개인 운영이라 답변까지 하루 이틀 걸릴 수 있어요. 코스트코 매장·주문 관련 문의는 코스트코 고객센터로 해주세요.</p>""")

# 404: 없는 주소로 들어오면 홈·주제 페이지로 안내(GitHub Pages가 /404.html을 자동으로 씀, 사이트맵엔 안 넣음)
nav404 = "".join(f'<a href="/{p}">{esc(t)}</a>' for p, t in NAV)
open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8").write(f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>페이지를 찾을 수 없어요 | 골라골라</title><meta name="robots" content="noindex">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script data-goatcounter="https://gollagolla.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><style>{CSS}</style></head><body>
<header class="top"><a href="/">골라골라 <small>이번주 할인 전단</small></a><span class="slg">마트 가기 전, 시동 걸기 전에 1분만 보고 가세요</span></header><main><h1>앗, 없는 페이지예요</h1>
<p class="lead">주소가 바뀌었거나 지난 행사 페이지일 수 있어요. 이번 주 할인은 아래에서 골라보세요.</p>
<a class="cta" href="/">이번 주 코스트코 할인 {len(items)}개 보기 →</a><nav class="nav">{nav404}</nav></main>
<footer>{FOOT_LINKS}<br>골라골라는 코스트코 공식 사이트가 아니에요</footer></body></html>""")

# 이마트 전단: emart.json(Aside가 이마트 앱 전단에서 읽어 관리자 페이지로 저장) → /emart/
if em:
    emm = EMD.get("meta", {})
    _efl = emm.get("flyer") or []
    _eff = [os.path.join(ROOT, "emart", "flyer", f"p{i + 1}.jpg") for i in range(len(_efl))]
    EM_PICS = [(f"/emart/flyer/p{i + 1}{_sfx('emart', 'p', i)}.jpg?v={emm.get('s', '')}", f"{i + 1}면", f.get("cap", "")) for i, f in enumerate(_efl)] if _efl and all(os.path.exists(p) for p in _eff) else []
    emm["pics"] = [p[0] for p in EM_PICS]
    emm["pcap"] = [p[2] for p in EM_PICS]   # 카드 옆 작은 글씨: 면 코너 이름(12-12 사용자 요청)
    def erow(i, x):
        pc = round((x["o"] - x["p"]) / x["o"] * 100) if x.get("o") else 0
        end = f'{md(to_d(x["e"]))}까지' if x.get("e") else ""
        mi = fmini(x["pg"], EM_PICS[x["pg"] - 1][0], EM_PICS[x["pg"] - 1][2] or f'전단 {x["pg"]}면') if isinstance(x.get("pg"), int) and 0 < x["pg"] <= len(EM_PICS) else ""
        return (f'<li class="it"><span class="no">{i}</span><div class="bd">{mi}<h3>{esc(x["n"])}</h3><p class="mt">{" · ".join(t for t in [esc(x.get("c","")), end] if t)}</p>'
                f'{f"<p class=tgs><span class=tg>{esc(x[chr(99)+chr(111)+chr(110)+chr(100)])}</span></p>" if x.get("cond") else ""}</div>'
                f'<div class="pr"><span class="sl">이마트 전단가</span>{f"<s>{won(x[chr(111)])}</s> " if x.get("o") else ""}<b>{won(x["p"])}</b>{f"<em>-{pc}%</em>" if pc else ""}{buy(x)}</div></li>')
    em.sort(key=lambda x: -x["sc"])
    per = f'{md(to_d(emm["s"]))}~{md(to_d(emm["e"]))}' if emm.get("s") and emm.get("e") else ""
    ecats = sorted({x.get("c", "") for x in em if x.get("c")}, key=lambda c: -sum(1 for x in em if x.get("c") == c))
    title = f"{'지난 ' if EM_OLD else '이번 주 '}이마트 전단 할인 {len(em)}개 ({per}) | 골라골라"
    desc = f"이마트 이번 주 전단 행사 상품 {len(em)}개를 할인율순으로 정리. 행사가·정상가·행사 조건·기간."
    EM_JS = """<script>(function(){var $=function(i){return document.getElementById(i)},D=[],PICS=[],PCAP=[],shown=60,
won=function(n){return Number(n).toLocaleString("ko-KR")+"원"},esc=function(s){return String(s==null?"":s).replace(/[&<>"']/g,function(m){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m]})},
md=function(e){return e?(+e.slice(5,7))+"."+(+e.slice(8,10)):""},pc=function(x){return x.o?Math.round((x.o-x.p)/x.o*100):0};
function row(i,x){var m=[esc(x.c),x.e?md(x.e)+"까지":""].filter(Boolean).join(" · ");return '<li class="it"><span class="no">'+i+'</span><div class="bd">'+(x.pg&&PICS[x.pg-1]?'<button type="button" class="fm" data-pg="'+x.pg+'"><img src="'+esc(PICS[x.pg-1])+'" alt="" loading="lazy"><small>'+esc(PCAP[x.pg-1]||'전단 '+x.pg+'면')+'</small></button>':'')+'<h3>'+esc(x.n)+'</h3><p class="mt">'+m+'</p>'+(x.cond?'<p class="tgs"><span class="tg">'+esc(x.cond)+'</span></p>':'')+'</div><div class="pr"><span class="sl">이마트 전단가</span>'+(x.o?'<s>'+won(x.o)+'</s> ':'')+'<b>'+won(x.p)+'</b>'+(pc(x)?'<em>-'+pc(x)+'%</em>':'')+(x.cp?'<a class="cp" href="'+esc(x.cp)+'" target="_blank" rel="noopener sponsored">'+(/AFFSDP/.test(x.cp)?"쿠팡 같은 상품 보기":"쿠팡에서 검색")+'</a>':'')+'</div></li>'}
function draw(){var c=$("em_c").value,q=$("em_q").value.trim().toLowerCase(),so=$("em_s").value,today=new Date(Date.now()+9*36e5).toISOString().slice(0,10);
var old=D.length&&D.every(function(x){return x.e&&x.e<today});var L=D.filter(function(x){return(old||!x.e||x.e>=today)&&(!c||x.c===c)&&(!q||x.n.toLowerCase().indexOf(q)>=0)});
var f={sc:function(a,b){return(b.sc||0)-(a.sc||0)},pc:function(a,b){return pc(b)-pc(a)},amt:function(a,b){return((b.o||b.p)-b.p)-((a.o||a.p)-a.p)},low:function(a,b){return a.p-b.p}}[so];L.sort(f);
$("em_n").textContent=L.length+"개";$("em_list").innerHTML=L.slice(0,shown).map(function(x,i){return row(i+1,x)}).join("")||'<li class="mt">조건에 맞는 상품이 없어요</li>';$("em_more").hidden=shown>=L.length}
["em_c","em_s","em_q"].forEach(function(i){$(i).addEventListener("input",function(){shown=60;draw()})});$("em_more").addEventListener("click",function(){shown+=60;draw()});
fetch("/emart/data.json?v="+Math.floor(Date.now()/6e5)).then(function(r){return r.json()}).then(function(j){D=j.items;var m=j.meta||{};PICS=m.pics||[];PCAP=m.pcap||[];if(m.s&&m.e)$("em_per").textContent=md(m.s)+"~"+md(m.e)+" 전단 · "+(m.updated||"")+" 확인";draw()}).catch(function(){})})();</script>"""
    ctl = (f'<div class="ctl"><select id="em_c"><option value="">카테고리 전체</option>{"".join(f"<option>{esc(c)}</option>" for c in ecats)}</select>'
           '<select id="em_s"><option value="sc">추천순 (생활 소모품·새 행사 먼저)</option><option value="pc">할인율 높은 순</option><option value="amt">할인 금액 큰 순</option><option value="low">낮은 가격 순</option></select>'
           '<input id="em_q" type="search" placeholder="상품 이름 검색"><span class="mt" id="em_n"></span></div>')
    url = f"{SITE}/emart/"
    html_ = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="골라골라"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script data-goatcounter="https://gollagolla.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><style>{CSS}{IK_CSS_ALL}{FLY_CSS}</style></head><body>
{'<div class="disc">이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</div>' if any(x.get("cp") for x in em) else ""}<header class="top"><a href="/">골라골라 <small>이번주 할인 전단</small></a><span class="slg">마트 가기 전, 시동 걸기 전에 1분만 보고 가세요</span></header>{stores("emart/")}<main><h1>{"지난 이마트 전단" if EM_OLD else "이번 주 이마트 전단 할인"}</h1>{'<p class="old">⚠ 지난 전단이에요. 행사가 끝나서 지금 가격은 다를 수 있어요. 새 전단은 곧 올라와요.</p>' if EM_OLD else ""}<p class="lead" id="em_per">{esc(per)} 전단 · {esc(emm.get('updated',''))} 확인</p>
<p class="mt">이마트 앱 전단 기준이에요. 지점마다 행사·재고가 다를 수 있고, 카드·포인트 같은 조건이 붙은 가격은 조건을 같이 적었어요.{' ‘쿠팡’ 버튼은 제휴 링크이고 쿠팡 가격·용량은 다를 수 있어요.' if any(x.get('cp') for x in em) else ''}</p>
{fly_box("이번 주 이마트 전단", per, EM_PICS, "출처: 이마트 전단")}{ctl}<ol id="em_list">{''.join(erow(i+1, x) for i, x in enumerate(em[:60]))}</ol><button type="button" class="more" id="em_more">더 보기</button>
<a class="cta" href="/">코스트코 이번 주 할인 보러 가기 →</a></main>
<footer>{FOOT_LINKS}<br>골라골라는 이마트 공식 사이트가 아니에요</footer>{EM_JS}{FLY_JS}</body></html>"""
    os.makedirs(os.path.join(ROOT, "emart"), exist_ok=True)
    json.dump({"meta": emm, "items": em}, open(os.path.join(ROOT, "emart", "data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(ROOT, "emart", "index.html"), "w", encoding="utf-8").write(html_)
    PAGES.append("emart/")

# 쿠팡: coupang.json(tools/coupang_deals.py, 매일 KST 07:47) → /coupang/ (12-12 사용자 요청: 쿠팡 탭)
if CP:
    cpm = CPD.get("meta", {})
    def crow(x):
        tg = ('<span class="tg">로켓배송</span>' if x.get("rk") else "") + ('<span class="tg">무료배송</span>' if x.get("fr") else "")
        old = f'<s>{won(x["o"])}</s> ' if x.get("o") else ""
        pct = f'<em>-{x["pc"]}%</em>' if x.get("pc") else ""
        return (f'<li class="ci"><img src="{esc(x["img"])}" alt="" loading="lazy" referrerpolicy="no-referrer"><div class="cb"><h3>{esc(x["n"])}</h3>'
                f'<p class="mt">{esc(x.get("c", ""))}</p>{f"<p class=tgs>{tg}</p>" if tg else ""}<p class="cpp">{old}<b>{won(x["p"])}</b>{pct}</p>'
                f'<a class="cp" href="{esc(x["url"])}" target="_blank" rel="noopener sponsored nofollow">쿠팡에서 보기 ↗</a></div></li>')
    cg = [x for x in CP if x.get("t") == "g"]; cb = [x for x in CP if x.get("t") == "b"]
    CP_CSS = ".ci{display:flex;gap:12px;background:var(--paper);border:2px solid var(--ink);border-radius:12px;padding:12px;margin:0 0 10px;list-style:none}.ci img{flex:0 0 96px;width:96px;height:96px;object-fit:cover;border-radius:8px;background:#fff;border:1px solid var(--line)}.cb{flex:1;min-width:0}.cb h3{font-size:16px;margin:0;line-height:1.35}.cb .mt{margin:2px 0 0}.cpp{margin:4px 0 0}.cpp s{color:var(--mute);font-size:14px}.cpp b{color:var(--red);font-weight:800;font-size:21px}.cpp em{font-style:normal;font-weight:800;background:#ffd400;color:#16110f;padding:1px 6px;border-radius:4px;font-size:14px;margin-left:4px}.cb .cp{margin-top:8px}ol.cl{padding:0;margin:0}h2.cs{font-size:19px;margin:22px 0 6px}"
    CP_JS = '<script>document.addEventListener("click",function(e){var a=e.target.closest("a.cp");if(!a)return;try{window.goatcounter&&goatcounter.count({path:"click/coupang-tab",event:true})}catch(_){}},true)</script>'
    cupd = cpm.get("updated", "")
    sec_g = '<h2 class="cs">오늘의 특가</h2><ol class="cl">' + "".join(crow(x) for x in cg) + "</ol>" if cg else ""
    sec_b = '<h2 class="cs">많이 팔리는 생활·식품 베스트</h2><ol class="cl">' + "".join(crow(x) for x in cb) + "</ol>" if cb else ""
    title = f"오늘의 쿠팡 특가 모아보기 ({TODAY.month}월 {TODAY.day}일) | 골라골라"
    desc = "쿠팡 오늘의 특가(골드박스) 중 생활용품·식품처럼 자주 사는 상품과 카테고리별 베스트를 매일 아침 골라 정리."
    url = f"{SITE}/coupang/"
    html_ = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="골라골라"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script data-goatcounter="https://gollagolla.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><style>{CSS}{IK_CSS_ALL}{CP_CSS}</style></head><body>
<div class="disc">이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</div><header class="top"><a href="/">골라골라 <small>이번주 할인 전단</small></a><span class="slg">마트 가기 전, 시동 걸기 전에 1분만 보고 가세요</span></header>{stores("coupang/")}<main><h1>오늘의 쿠팡 특가</h1><p class="lead">쿠팡 골드박스 · 매일 오전 7:30 바뀜 · {esc(cupd)} 확인</p>
<p class="mt">쿠팡이 매일 고르는 오늘의 특가 중 생활용품·식품처럼 자주 사는 상품을 먼저 골랐어요. 가격은 확인한 시각 기준이라 쿠팡에서 바뀔 수 있어요.</p>
{sec_g}{sec_b}
<a class="cta" href="/">코스트코 이번 주 할인 보러 가기 →</a></main>
<footer>{FOOT_LINKS}<br>골라골라는 쿠팡 공식 사이트가 아니에요 · 쿠팡 가격 {esc(cupd)} 확인</footer>{CP_JS}</body></html>"""
    os.makedirs(os.path.join(ROOT, "coupang"), exist_ok=True)
    open(os.path.join(ROOT, "coupang", "index.html"), "w", encoding="utf-8").write(html_)
    PAGES.append("coupang/")

# 홈 매장 탭도 같은 목록으로 맞추기
_idx = os.path.join(ROOT, "index.html"); _s = open(_idx, encoding="utf-8").read()
_s = re.sub(r'<nav class="stores" aria-label="매장">.*?</nav>', stores(""), _s, count=1, flags=re.S)
open(_idx, "w", encoding="utf-8").write(_s)

# 홈: TOP20 미리 그리기(검색엔진용, 화면이 열리면 스크립트가 다시 그림)
idx = os.path.join(ROOT, "index.html"); s = open(idx, encoding="utf-8").read()
pre = "".join(f'<div class="row"><div class="no">{i+1}</div><div><b>{esc(x["n"])}</b><small>{esc(x["c"])} · {x["pc"]}% 할인 · {md(x["_e"])}까지</small></div><div class="pr"><b>{won(x["p"])}</b></div></div>' for i, x in enumerate(ok[:20]))
s = re.sub(r'<div class="rank" id="rankList">.*?</div>\s*</div>\s*</section>', f'<div class="rank" id="rankList">{pre}</div>\n  </div>\n</section>', s, count=1, flags=re.S)
s = re.sub(r'<p class="seo-links"[^>]*>.*?</p>\n?', "", s, flags=re.S)
links = " · ".join(f'<a href="/{p}">{esc(t)}</a>' for p, t in NAV)
s = s.replace('<footer class="band" id="about">', f'<p class="seo-links" style="text-align:center;font-size:16px;padding:0 16px 20px">{links}</p>\n<footer class="band" id="about">', 1)
s = re.sub(r'<p class="info-links"[^>]*>.*?</p>\n?', "", s, flags=re.S)
s = s.replace('<p class="fnote">', f'<p class="info-links" style="font-size:16px;margin:0 0 8px">{FOOT_LINKS}</p>\n    <p class="fnote">', 1)
open(idx, "w", encoding="utf-8").write(s)

urls = [f"{SITE}/"] + [f"{SITE}/{p}" for p in PAGES]
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
    f"<url><loc>{u}</loc><lastmod>{TODAY.isoformat()}</lastmod><changefreq>weekly</changefreq></url>" for u in urls) + "</urlset>\n"
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
print(len(urls), "pages:", urls)
