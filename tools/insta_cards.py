# 골라골라 인스타 카드뉴스 생성기 (매일 1세트)
# 사용: python3 tools/insta_cards.py [YYYY-MM-DD]   (저장소 루트, deals.json 기준. 날짜 없으면 오늘 KST)
# 결과: admin/insta/<날짜>/01~07.png (1080x1350) + caption.txt + meta.json, admin/insta/index.json (admin/insta.html에서 보기)
# 요일별 주제 고정, 최근 6일 안에 올린 상품은 빼고 고름. 14일 지난 폴더는 자동 삭제.
import csv, glob, json, os, re, sys, shutil
from datetime import date, datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "admin", "insta")
FD = os.path.join(ROOT, "tools", "fonts")
W, H = 1080, 1350
YEL, INK, RED, CREAM, GRAY, LINE = "#ffd400", "#16110f", "#d4211a", "#f7f2ec", "#8a7f75", "#e3dbd0"
F = lambda w, s: ImageFont.truetype(os.path.join(FD, f"Pretendard-{w}.otf"), s)

TODAY = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(timezone(timedelta(hours=9))).date()
D = json.load(open(os.path.join(ROOT, "deals.json"), encoding="utf-8"))

def to_d(s):
    if not s: return None
    a = [int(v) for v in s.split("-")]
    if len(a) == 3: return date(*a)
    d = date(TODAY.year, a[0], a[1])
    if (d - TODAY).days > 180: d = date(TODAY.year - 1, a[0], a[1])
    elif (TODAY - d).days > 180: d = date(TODAY.year + 1, a[0], a[1])
    return d

# 술은 인스타 주류광고 규제(국민건강증진법) 때문에 카드에서 제외
BOOZE = r"(?i)쉬라즈|말벡|BRUT|ABRUZZO|잭다니엘|카베르네|소비뇽|샤르도네|모스카토|프로세코|까바|CAVA|글렌|조니워커|발렌타인|제임슨|데킬라|준마이|참이슬|처음처럼|카스 |버드와이저|기네스|스텔라|아사히|삿포로|칭따오|호가든|1865|몬테스|옐로우테일|빌라엠|고량주|이과두|맥주|와인|위스키|짐빔|하이네켄|코젤|소주|리슬링|샤도네|까베르네|메를로|피노|보드카|럼|진 |사케|막걸리|IPA|에일|하이볼|샴페인|스파클링 와인|브랜디|꼬냑|칵테일"
# 시트 DEPT 16 = 주류. 시트에서 상품코드로 거르고, 이름 키워드는 보조
ALC = set()
for f in sorted(glob.glob(os.path.join(ROOT, "data", "sheets", "*.csv")))[-2:]:
    rows = list(csv.reader(open(f, encoding="utf-8-sig")))
    h = next((i for i, r in enumerate(rows) if "DEPT" in r and "Item" in r), None)
    if h is None: continue
    di, ii = rows[h].index("DEPT"), rows[h].index("Item")
    ALC |= {r[ii].strip() for r in rows[h + 1:] if len(r) > max(di, ii) and r[di].strip() == "16"}
items = []
for x in D["items"]:
    e, s = to_d(x.get("e")), to_d(x.get("s"))
    if x.get("chk") or x["id"] in ALC or re.search(BOOZE, x["n"]) or not e or e < TODAY or (s and s > TODAY) or not x.get("o") or x["o"] <= x["p"]: continue
    x = dict(x, _e=e, pc=round((x["o"] - x["p"]) / x["o"] * 100))
    items.append(x)
items.sort(key=lambda x: x.get("rk") or 10**9)

LIFE = ("공구/생활/자동차", "홈/키친", "화장품/미용/제지", "가구/침구/인테리어")
SNACK = r"하리보|젤리|과자|초콜릿|킨더|프링글스|견과|쿠키|아이스크림|하겐다즈|치즈|피자"
# 요일(월0~일6) → (주제, 부제, 고르는 조건, 정렬)
THEMES = {
    0: ("이번주 새로 들어온 할인", "월요일, 새 전단 나왔어요", lambda x: x.get("nw"), None),
    1: ("장바구니 식품 할인 BEST", "먹는 건 이번 주에 사두기", lambda x: x["c"] == "식품", None),
    2: ("만원 이하 득템", "부담 없이 담기 좋은 것만", lambda x: x["p"] <= 10000, None),
    3: ("생활용품 쟁일 타이밍", "세제·휴지·주방템 할인", lambda x: x["c"] in LIFE and x["p"] <= 50000, None),
    4: ("주말 간식 쟁이기", "금요일 밤 장보기 리스트", lambda x: re.search(SNACK, x["n"]), None),
    5: ("할인율 높은 순 TOP", "많이 깎아주는 것부터", lambda x: x["pc"] >= 20, lambda x: -x["pc"]),
    6: ("곧 끝나는 할인", "이번 주 일요일까지만", lambda x: (x["_e"] - TODAY).days <= 7, None),
}
title, sub, cond, key = THEMES[TODAY.weekday()]

# 최근 6일 안에 올린 상품 제외
recent = set()
for i in range(1, 7):
    p = os.path.join(OUT, (TODAY - timedelta(days=i)).isoformat(), "meta.json")
    if os.path.exists(p): recent |= set(json.load(open(p, encoding="utf-8"))["ids"])
pool = [x for x in items if cond(x)]
if key: pool.sort(key=key)
pick = [x for x in pool if x["id"] not in recent][:5]
if len(pick) < 5: pick += [x for x in pool + items if x not in pick and x["id"] not in recent][:5 - len(pick)]
if len(pick) < 5: pick += [x for x in items if x not in pick][:5 - len(pick)]

won = lambda n: f"{n:,}원"
md = lambda d: f"{d.month}.{d.day}"
CAT = {"식품": "식품", "의류/가방/잡화": "패션", "홈/키친": "주방", "건강/영양제": "건강", "화장품/미용/제지": "뷰티·생활", "공구/생활/자동차": "생활",
       "가구/침구/인테리어": "리빙", "디지털/TV/컴퓨터": "디지털", "유아동/완구/반려동물용품": "유아·반려", "대형/생활가전": "가전", "파티오/정원/창고": "아웃도어", "스포츠/헬스/캠핑": "스포츠"}

def wrap(d, text, font, maxw, maxl):
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > maxw:
            cut = cur.rfind(" ")
            if cut > 0: lines.append(cur[:cut]); cur = cur[cut + 1:] + ch
            else: lines.append(cur); cur = ch
        else: cur += ch
    lines.append(cur)
    if len(lines) > maxl:
        lines = lines[:maxl]; lines[-1] = lines[-1].rstrip()[:-1] + "…"
    return lines

def base(bg):
    im = Image.new("RGB", (W, H), bg); return im, ImageDraw.Draw(im)

def foot(d, fg, n):
    d.text((80, H - 110), "@gollagollakr", font=F("Black", 34), fill=fg)
    d.text((W - 80, H - 106), f"{n} / 7", font=F("Bold", 30), fill=fg, anchor="ra")

def unit(x):
    m = re.search(r"(\d+)\s*(개|입|캔|봉|롤|매|팩|정)(?![A-Za-z])", x["n"])
    if m and int(m.group(1)) >= 2 and x["p"] / int(m.group(1)) >= 50:
        return f"1{m.group(2) if m.group(2) not in '입팩' else '개'}당 약 {round(x['p'] / int(m.group(1))):,}원"
    return ""

KW = [(r"단감|사과|귤|딸기|샤인|포도|바나나|키위|배 ", "제철 과일"), (r"삼겹|돈육|목살|소고기|한우|닭|갈비", "고기 특가"),
      (r"교자|만두|아이스크림|하겐다즈|냉동", "냉동실 쟁여템"), (r"하리보|젤리|과자|초콜릿|킨더|프링글스|맛밤|견과|쿠키", "간식"),
      (r"커피|캡슐|원두", "홈카페"), (r"햇반|즉석|주먹밥|라면|스팸|통조림|죽", "간편식"),
      (r"세제|다우니|페브리즈|휴지|티슈|크리넥스|치약|센소다인|건전지|듀라셀", "생필품"), (r"핫팩|담요|패딩|다운|스타킹|양말|부츠|기모", "추위 대비"),
      (r"트리|장식|크리스마스|(?<![가-힣])리스(?![가-힣])", "크리스마스")]
def tags(x):
    T = []
    if x.get("nw"): T.append("NEW")
    kw = next((t for r, t in KW if re.search(r, x["n"])), None)
    if kw: T.append(kw)
    if (x["_e"] - TODAY).days <= 3: T.append("곧 마감")
    if x["p"] <= 10000: T.append("만원 이하")
    if x.get("sig", {}).get("best"): T.append("인기")
    return T[:3]

def cover():
    im, d = base(YEL)
    d.rounded_rectangle((80, 120, 520, 190), 35, fill=INK)
    d.text((300, 155), "코스트코 이번주 할인", font=F("Bold", 34), fill=YEL, anchor="mm")
    y = 300
    for ln in wrap(d, title, F("Black", 118), W - 160, 3):
        d.text((76, y), ln, font=F("Black", 118), fill=INK); y += 150
    d.text((80, y + 30), sub, font=F("Bold", 46), fill=INK)
    d.text((80, y + 100), f"{md(TODAY)} 기준 · 5개 골라봤어요", font=F("Regular", 38), fill="#5a4a00")
    d.rectangle((80, H - 260, W - 80, H - 256), fill=INK)
    d.text((80, H - 220), "옆으로 넘겨보세요  →", font=F("Bold", 44), fill=INK)
    foot(d, INK, 1); return im

def card(x, i):
    im, d = base(CREAM)
    d.text((80, 110), f"{i:02d}", font=F("Black", 110), fill=YEL, stroke_width=3, stroke_fill=INK)
    chip = CAT.get(x["c"], x["c"])
    tw = d.textlength(chip, font=F("Bold", 32))
    d.rounded_rectangle((W - 80 - tw - 56, 135, W - 80, 195), 30, fill=INK)
    d.text((W - 80 - (tw + 56) / 2, 165), chip, font=F("Bold", 32), fill="#ffffff", anchor="mm")
    y = 300
    for ln in wrap(d, x["n"], F("Black", 76), W - 160, 3):
        d.text((80, y), ln, font=F("Black", 76), fill=INK); y += 98
    tx = 80
    for t in tags(x):
        tw = d.textlength(t, font=F("Bold", 34)); bg = RED if t in ("NEW", "곧 마감") else YEL
        d.rounded_rectangle((tx, y + 20, tx + tw + 44, y + 84), 32, fill=bg)
        d.text((tx + (tw + 44) / 2, y + 52), t, font=F("Bold", 34), fill="#ffffff" if bg == RED else INK, anchor="mm"); tx += tw + 60
    y = max(y + 150, 640)
    d.rounded_rectangle((80, y, 80 + 250, y + 110), 22, fill=RED)
    d.text((205, y + 55), f"-{x['pc']}%", font=F("Black", 64), fill="#ffffff", anchor="mm")
    ot = won(x["o"]); d.text((370, y + 30), ot, font=F("Regular", 48), fill=GRAY)
    ow = d.textlength(ot, font=F("Regular", 48)); d.line((370, y + 58, 370 + ow, y + 58), fill=GRAY, width=4)
    y += 150
    d.text((76, y), f"{x['p']:,}", font=F("Black", 150), fill=INK)
    pw = d.textlength(f"{x['p']:,}", font=F("Black", 150))
    d.text((90 + pw, y + 72), "원", font=F("Black", 70), fill=INK)
    y += 200
    d.text((80, y), f"{won(x['o'] - x['p'])} 할인" + (f"  ·  {unit(x)}" if unit(x) else ""), font=F("Bold", 40), fill=RED)
    d.rectangle((80, H - 230, W - 80, H - 228), fill=LINE)
    d.text((80, H - 200), f"할인 기간  ~{md(x['_e'])}까지", font=F("Bold", 38), fill=INK)
    d.text((W - 80, H - 200), f"상품번호 {x['id']}", font=F("Regular", 32), fill=GRAY, anchor="ra")
    foot(d, GRAY, i + 1); return im

def outro():
    im, d = base(INK)
    d.text((80, 220), "이번주 할인", font=F("Bold", 56), fill="#ffffff")
    d.text((76, 300), f"{len(items)}개", font=F("Black", 190), fill=YEL)
    d.text((80, 530), "전부 한 번에 보려면", font=F("Bold", 56), fill="#ffffff")
    d.rounded_rectangle((80, 640, W - 80, 760), 60, fill=YEL)
    d.text((W / 2, 700), "프로필 링크 → gollagolla.kr", font=F("Black", 50), fill=INK, anchor="mm")
    for k, t in enumerate(["@gollagollakr 팔로우하면 매일 5개씩", "저장해두고 장보러 갈 때 꺼내보기", "매장마다 재고·가격 조금 다를 수 있어요"]):
        d.text((80, 860 + k * 70), "·  " + t, font=F("Regular", 40), fill="#cdc3b9")
    foot(d, "#cdc3b9", 7); return im

day = os.path.join(OUT, TODAY.isoformat())
if os.path.isdir(day): shutil.rmtree(day)
os.makedirs(day)
for n, im in enumerate([cover()] + [card(x, i + 1) for i, x in enumerate(pick)] + [outro()], 1):
    im.save(os.path.join(day, f"{n:02d}.png"), optimize=True)

HT = {0: "#이번주할인", 1: "#코스트코장보기", 2: "#만원의행복", 3: "#생활용품할인", 4: "#홈파티", 5: "#반값할인", 6: "#할인마감임박"}
lines = [f"{title} 🛒", f"{sub}. 이번 주 코스트코 할인 중 5개만 골랐어요.", ""]
lines += [f"{i}. {x['n']} {won(x['p'])} (-{x['pc']}%, ~{md(x['_e'])})" for i, x in enumerate(pick, 1)]
lines += ["", f"이번 주 할인 {len(items)}개 전체는 프로필 링크(gollagolla.kr)에서 볼 수 있어요.", "저장해두고 장보러 갈 때 꺼내보세요 📌", "매일 할인 소식은 @gollagollakr 팔로우해두세요.",
          "※ 매장별 재고·가격은 다를 수 있어요.", "",
          f"#코스트코 #코스트코할인 #코스트코추천템 #코스트코장보기 #코스트코할인정보 #장보기리스트 #살림템 {HT[TODAY.weekday()]} #골라골라"]
cap = "\n".join(lines)
open(os.path.join(day, "caption.txt"), "w", encoding="utf-8").write(cap)
json.dump({"date": TODAY.isoformat(), "title": title, "ids": [x["id"] for x in pick]}, open(os.path.join(day, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)

# 14일 지난 폴더 정리 + 목록
idx = []
for nm in sorted(os.listdir(OUT), reverse=True):
    p = os.path.join(OUT, nm)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", nm) or not os.path.isdir(p): continue
    if (TODAY - date.fromisoformat(nm)).days > 14: shutil.rmtree(p); continue
    m = json.load(open(os.path.join(p, "meta.json"), encoding="utf-8"))
    idx.append({"date": nm, "title": m["title"], "caption": open(os.path.join(p, "caption.txt"), encoding="utf-8").read(),
                "imgs": sorted(f for f in os.listdir(p) if f.endswith(".png"))})
json.dump(idx, open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{TODAY} {title}: " + ", ".join(x["n"] for x in pick))
