# 골라골라 인스타 카드뉴스 생성기 (매일 1세트)
# 사용: python3 tools/insta_cards.py [YYYY-MM-DD]   (저장소 루트, deals.json 기준. 날짜 없으면 오늘 KST)
# 결과: admin/insta/<날짜>/ 피드 01~07.png(1080x1350)+caption.txt / 릴스 reel.mp4(1080x1920, 음악 없음)+reel.txt
#       / 스토리 s1~s3.png(1080x1920)+story.txt / meta.json, admin/insta/index.json (admin/insta.html에서 보기)
# 릴스 영상은 ffmpeg 필요(없으면 건너뜀)
# 요일별 주제 고정, 최근 6일 안에 올린 상품은 빼고 고름. 14일 지난 폴더는 자동 삭제.
import csv, glob, json, os, re, sys, shutil, subprocess, tempfile
from datetime import date, datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insta_icons import icon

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

def base(bg, h=H):
    im = Image.new("RGB", (W, h), bg); return im, ImageDraw.Draw(im)

def put_icon(im, d, x, cx, cy, size, ring=None):
    if ring: d.ellipse((cx - size * 0.62, cy - size * 0.62, cx + size * 0.62, cy + size * 0.62), fill=ring)
    ic = icon(x, size); im.paste(ic, (int(cx - size / 2), int(cy - size / 2)), ic)

def costco(d, x, y, big, small, col=RED):
    d.text((x, y), "코스트코", font=F("Black", big), fill=col)
    w = d.textlength("코스트코", font=F("Black", big))
    d.text((x + w + big * 0.18, y + big * 0.98), "이번주 할인", font=F("Black", small), fill=INK, anchor="ls")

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
    d.text((72, 90), "코스트코", font=F("Black", 190), fill=RED)
    d.text((80, 320), "이번주 할인", font=F("Black", 92), fill=INK)
    y = 470
    for ln in wrap(d, title, F("Black", 78), W - 160, 2):
        d.text((80, y), ln, font=F("Black", 78), fill=INK); y += 98
    d.text((80, y + 14), f"{sub} · {md(TODAY)} 기준", font=F("Bold", 40), fill="#5a4a00")
    gap = (W - 160 - 5 * 160) / 4
    for i, x in enumerate(pick):
        cx = 80 + 80 + i * (160 + gap)
        d.rounded_rectangle((cx - 80, 820, cx + 80, 980), 36, fill="#ffffff")
        put_icon(im, d, x, cx, 900, 128)
    d.rectangle((80, H - 260, W - 80, H - 256), fill=INK)
    d.text((80, H - 220), "옆으로 넘겨보세요  →", font=F("Bold", 44), fill=INK)
    foot(d, INK, 1); return im

def card(x, i):
    im, d = base(CREAM)
    costco(d, 80, 80, 64, 40)
    chip = CAT.get(x["c"], x["c"])
    tw = d.textlength(chip, font=F("Bold", 32))
    d.rounded_rectangle((W - 80 - tw - 56, 92, W - 80, 152), 30, fill=INK)
    d.text((W - 80 - (tw + 56) / 2, 122), chip, font=F("Bold", 32), fill="#ffffff", anchor="mm")
    d.text((80, 190), f"{i:02d}", font=F("Black", 96), fill=YEL, stroke_width=3, stroke_fill=INK)
    put_icon(im, d, x, W - 80 - 150, 370, 270, ring="#ffffff")
    y = 330
    for ln in wrap(d, x["n"], F("Black", 70), 560, 2):
        d.text((80, y), ln, font=F("Black", 70), fill=INK); y += 90
    tx = 80
    for t in tags(x)[:2]:
        tw = d.textlength(t, font=F("Bold", 34)); bg = RED if t in ("NEW", "곧 마감") else YEL
        d.rounded_rectangle((tx, y + 20, tx + tw + 44, y + 84), 32, fill=bg)
        d.text((tx + (tw + 44) / 2, y + 52), t, font=F("Bold", 34), fill="#ffffff" if bg == RED else INK, anchor="mm"); tx += tw + 60
    y = max(y + 150, 660)
    d.rounded_rectangle((80, y, 80 + 250, y + 110), 22, fill=RED)
    d.text((205, y + 55), f"-{x['pc']}%", font=F("Black", 64), fill="#ffffff", anchor="mm")
    ot = won(x["o"]); d.text((370, y + 30), ot, font=F("Regular", 48), fill=GRAY)
    ow = d.textlength(ot, font=F("Regular", 48)); d.line((370, y + 58, 370 + ow, y + 58), fill=GRAY, width=4)
    y += 140
    d.text((76, y), f"{x['p']:,}", font=F("Black", 140), fill=INK)
    pw = d.textlength(f"{x['p']:,}", font=F("Black", 140))
    d.text((90 + pw, y + 66), "원", font=F("Black", 66), fill=INK)
    y += 180
    d.text((80, y), f"{won(x['o'] - x['p'])} 할인" + (f"  ·  {unit(x)}" if unit(x) else ""), font=F("Bold", 40), fill=RED)
    d.rectangle((80, H - 230, W - 80, H - 228), fill=LINE)
    d.text((80, H - 200), f"할인 기간  ~{md(x['_e'])}까지", font=F("Bold", 38), fill=INK)
    d.text((W - 80, H - 200), f"상품번호 {x['id']}", font=F("Regular", 32), fill=GRAY, anchor="ra")
    foot(d, GRAY, i + 1); return im

def outro():
    im, d = base(INK)
    d.text((80, 140), "누구보다 빠른", font=F("Bold", 58), fill="#ffffff")
    d.text((76, 215), "코스트코", font=F("Black", 150), fill=YEL)
    d.text((80, 390), "할인 전단", font=F("Black", 96), fill=YEL)
    d.text((80, 530), f"매주 월요일 업데이트 · 이번주 할인 {len(items)}개", font=F("Bold", 44), fill="#ffffff")
    d.rounded_rectangle((80, 630, W - 80, 750), 60, fill=YEL)
    d.text((W / 2, 690), "프로필 링크 → gollagolla.kr", font=F("Black", 50), fill=INK, anchor="mm")
    for k, t in enumerate(["@gollagollakr 팔로우하면 매일 5개씩", "매장 영상은 유튜브 @golla_golla", "저장해두고 장보러 갈 때 꺼내보기"]):
        d.text((80, 840 + k * 70), "·  " + t, font=F("Regular", 40), fill="#cdc3b9")
    foot(d, "#cdc3b9", 7); return im

day = os.path.join(OUT, TODAY.isoformat())
if os.path.isdir(day): shutil.rmtree(day)
os.makedirs(day)
for n, im in enumerate([cover()] + [card(x, i + 1) for i, x in enumerate(pick)] + [outro()], 1):
    im.save(os.path.join(day, f"{n:02d}.png"), optimize=True)

# 해시태그는 인스타 제한 때문에 5개까지만
def tags5(): return f"#코스트코 #코스트코할인 #코스트코전단 {HT[TODAY.weekday()]} #골라골라"
HT = {0: "#이번주할인", 1: "#코스트코장보기", 2: "#만원의행복", 3: "#생활용품할인", 4: "#홈파티", 5: "#반값할인", 6: "#할인마감임박"}
lines = [f"[코스트코 이번주 할인] {title} 🛒", f"{sub}. 이번 주 코스트코 할인 중 5개만 골랐어요.", ""]
lines += [f"{i}. {x['n']} {won(x['p'])} (-{x['pc']}%, ~{md(x['_e'])})" for i, x in enumerate(pick, 1)]
lines += ["", "📌 누구보다 빠른 코스트코 할인 전단, 매주 월요일 업데이트해요.", f"이번 주 할인 {len(items)}개 전체는 프로필 링크(gollagolla.kr)에서 바로 확인하세요.",
          "매일 5개씩 골라 올리니 @gollagollakr 팔로우해두시고, 매장 영상은 유튜브 @golla_golla 에서 보세요.",
          "※ 매장별 재고·가격은 다를 수 있어요.", "",
          tags5()]
cap = "\n".join(lines)
open(os.path.join(day, "caption.txt"), "w", encoding="utf-8").write(cap)
json.dump({"date": TODAY.isoformat(), "title": title, "ids": [x["id"] for x in pick], "v": datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")}, open(os.path.join(day, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)


# ---------- 릴스(9:16 영상) · 스토리(9:16 이미지) ----------
VH = 1920  # 위 250px·아래 420px은 인스타 버튼에 가려지니 글자는 그 사이에

def price_block(d, x, y, big=170):
    d.rounded_rectangle((80, y, 330, y + 110), 22, fill=RED)
    d.text((205, y + 55), f"-{x['pc']}%", font=F("Black", 64), fill="#ffffff", anchor="mm")
    ot = won(x["o"]); d.text((370, y + 30), ot, font=F("Regular", 50), fill=GRAY)
    ow = d.textlength(ot, font=F("Regular", 50)); d.line((370, y + 60, 370 + ow, y + 60), fill=GRAY, width=4)
    y += 140
    d.text((76, y), f"{x['p']:,}", font=F("Black", big), fill=INK)
    pw = d.textlength(f"{x['p']:,}", font=F("Black", big))
    d.text((90 + pw, y + big * 0.48), "원", font=F("Black", 76), fill=INK)
    return y + big + 40

def r_hook():
    im, d = base(YEL, VH)
    d.text((70, 360), "코스트코", font=F("Black", 210), fill=RED)
    d.text((80, 610), "이번주 할인", font=F("Black", 104), fill=INK)
    y = 790
    for ln in wrap(d, title, F("Black", 88), W - 160, 2):
        d.text((80, y), ln, font=F("Black", 88), fill=INK); y += 110
    d.text((80, y + 20), f"딱 5개만 골랐어요 · {md(TODAY)} 기준", font=F("Bold", 46), fill="#5a4a00")
    gap = (W - 160 - 5 * 170) / 4
    for i, x in enumerate(pick):
        cx = 80 + 85 + i * (170 + gap)
        d.rounded_rectangle((cx - 85, 1230, cx + 85, 1400), 40, fill="#ffffff")
        put_icon(im, d, x, cx, 1315, 136)
    return im

def r_item(x, i):
    im, d = base(CREAM, VH)
    costco(d, 80, 280, 70, 44)
    d.text((80, 400), f"{i} / 5", font=F("Black", 80), fill=YEL, stroke_width=3, stroke_fill=INK)
    put_icon(im, d, x, W - 80 - 170, 500, 300, ring="#ffffff")
    y = 720
    for ln in wrap(d, x["n"], F("Black", 92), W - 160, 2):
        d.text((80, y), ln, font=F("Black", 92), fill=INK); y += 118
    tx = 80
    for t in tags(x)[:3]:
        tw = d.textlength(t, font=F("Bold", 38)); bg = RED if t in ("NEW", "곧 마감") else YEL
        d.rounded_rectangle((tx, y + 20, tx + tw + 48, y + 90), 35, fill=bg)
        d.text((tx + (tw + 48) / 2, y + 55), t, font=F("Bold", 38), fill="#ffffff" if bg == RED else INK, anchor="mm"); tx += tw + 64
    y = price_block(d, x, max(y + 130, 1060), big=160)
    d.text((80, y), f"~{md(x['_e'])}까지  ·  상품번호 {x['id']}", font=F("Bold", 42), fill=GRAY)
    return im

def r_outro():
    im, d = base(INK, VH)
    d.text((80, 400), "누구보다 빠른", font=F("Bold", 66), fill="#ffffff")
    d.text((72, 480), "코스트코", font=F("Black", 180), fill=YEL)
    d.text((80, 690), "할인 전단", font=F("Black", 110), fill=YEL)
    d.text((80, 850), f"매주 월요일 업데이트 · 할인 {len(items)}개", font=F("Bold", 50), fill="#ffffff")
    d.rounded_rectangle((80, 960, W - 80, 1090), 65, fill=YEL)
    d.text((W / 2, 1025), "프로필 링크 → gollagolla.kr", font=F("Black", 54), fill=INK, anchor="mm")
    d.text((80, 1190), "팔로우하면 매일 5개씩  @gollagollakr", font=F("Bold", 46), fill="#cdc3b9")
    d.text((80, 1270), "매장 영상은 유튜브  @golla_golla", font=F("Bold", 46), fill="#cdc3b9")
    return im

def make_reel(path):
    if not shutil.which("ffmpeg"): print("ffmpeg 없음: 릴스 건너뜀"); return False
    frames = [(r_hook(), 2.2)] + [(r_item(x, i + 1), 2.4) for i, x in enumerate(pick)] + [(r_outro(), 2.6)]
    T = 0.3  # 넘김 효과 길이
    with tempfile.TemporaryDirectory() as tmp:
        args, flt, off, prev = [], [], 0.0, "0:v"
        for k, (im, dur) in enumerate(frames):
            f = os.path.join(tmp, f"{k}.png"); im.save(f)
            args += ["-loop", "1", "-t", f"{dur + T:.2f}", "-i", f]
        for k in range(1, len(frames)):
            off += frames[k - 1][1]
            out = f"v{k}"
            flt.append(f"[{prev}][{k}:v]xfade=transition=slideleft:duration={T}:offset={off:.2f}[{out}]")
            prev = out
        flt.append(f"[{prev}]format=yuv420p,fps=30[o]")
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + args + ["-filter_complex", ";".join(flt), "-map", "[o]",
               "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-tune", "stillimage", "-movflags", "+faststart", path]
        subprocess.run(cmd, check=True)
    return True

def s_list():
    im, d = base(YEL, VH)
    d.text((70, 230), "코스트코", font=F("Black", 150), fill=RED)
    d.text((80, 420), f"{md(TODAY)} {title}", font=F("Black", 64), fill=INK)
    y = 560
    for i, x in enumerate(pick, 1):
        d.rounded_rectangle((60, y, W - 60, y + 180), 30, fill="#ffffff")
        put_icon(im, d, x, 150, y + 90, 120)
        nm = wrap(d, x["n"], F("Bold", 44), 470, 1)[0]
        d.text((240, y + 40), nm, font=F("Bold", 44), fill=INK)
        d.text((240, y + 108), f"~{md(x['_e'])}까지", font=F("Regular", 34), fill=GRAY)
        d.text((W - 100, y + 32), f"{x['p']:,}원", font=F("Black", 54), fill=INK, anchor="ra")
        d.text((W - 100, y + 108), f"-{x['pc']}%", font=F("Black", 40), fill=RED, anchor="ra")
        y += 205
    return im

quiz = pick[0]
def quiz_opts(x):
    r = lambda v: max(990, int(round(v / 1000.0)) * 1000 - 10)
    o = sorted({x["p"], r(x["p"] * 0.82), r(x["p"] * 1.18), x["o"]})
    while len(o) < 4: o = sorted(set(o) | {r(o[-1] * 1.1)})
    return o[:4] if x["p"] in o[:4] else sorted(o[:3] + [x["p"]])
def s_quiz():
    im, d = base(CREAM, VH)
    costco(d, 80, 260, 70, 44)
    d.rounded_rectangle((80, 380, 470, 460), 40, fill=RED)
    d.text((275, 420), "할인가 맞히기", font=F("Black", 44), fill="#ffffff", anchor="mm")
    put_icon(im, d, quiz, W / 2, 700, 340, ring="#ffffff")
    y = 960
    for ln in wrap(d, quiz["n"], F("Black", 88), W - 160, 2):
        d.text((80, y), ln, font=F("Black", 88), fill=INK); y += 110
    d.text((80, y + 10), f"정상가 {won(quiz['o'])}", font=F("Bold", 52), fill=GRAY)
    d.text((80, y + 100), "이번 주 할인가는?", font=F("Black", 78), fill=INK)
    d.text((80, y + 210), "↓ 아래 퀴즈에서 골라보세요", font=F("Bold", 44), fill=RED)
    return im

def s_link():
    im, d = base(INK, VH)
    d.text((80, 360), "누구보다 빠른", font=F("Bold", 66), fill="#ffffff")
    d.text((72, 440), "코스트코", font=F("Black", 180), fill=YEL)
    d.text((80, 650), "할인 전단", font=F("Black", 110), fill=YEL)
    d.text((80, 810), "매주 월요일 업데이트", font=F("Bold", 58), fill="#ffffff")
    d.text((80, 890), f"이번 주 할인 {len(items)}개 한 번에 보기", font=F("Bold", 58), fill="#ffffff")
    d.text((80, 1040), "↓ 링크 눌러서 확인", font=F("Black", 60), fill=YEL)
    return im

reel_ok = make_reel(os.path.join(day, "reel.mp4"))
for n, im in enumerate([s_list(), s_quiz(), s_link()], 1):
    im.save(os.path.join(day, f"s{n}.png"), optimize=True)

HOOK = {0: "이번 주 코스트코 새 할인, 이거부터 보세요", 1: "코스트코 이번 주 장바구니에 담을 식품", 2: "코스트코 만원 이하로 건지는 할인템",
        3: "코스트코 생활용품 지금 쟁여야 하는 이유", 4: "주말 전에 사두면 좋은 코스트코 간식", 5: "코스트코 이번 주 제일 많이 깎아주는 것",
        6: "이번 주 끝나는 코스트코 할인, 놓치지 마세요"}
reel = [HOOK[TODAY.weekday()], ""] + [f"{i}. {x['n']} {won(x['p'])} (-{x['pc']}%)" for i, x in enumerate(pick, 1)]
reel += ["", f"누구보다 빠른 코스트코 할인 전단, 매주 월요일 업데이트! 이번 주 할인 {len(items)}개 전체는 프로필 링크에서 확인하세요.",
         "매일 5개씩 올라와요 👉 @gollagollakr  |  매장 영상 👉 유튜브 @golla_golla", "", tags5()]
open(os.path.join(day, "reel.txt"), "w", encoding="utf-8").write("\n".join(reel))
opts = quiz_opts(quiz)
story = ["[스토리 1] s1.png",
         f"- 스티커 없이 그대로 올리기. 원하면 '@gollagollakr' 언급 스티커만.",
         "", "[스토리 2] s2.png  ← 퀴즈 스티커",
         f"- 퀴즈 질문: {quiz['n']} 할인가는?",
         "- 보기: " + " / ".join(won(v) for v in opts),
         f"- 정답: {won(quiz['p'])}",
         "", "[스토리 3] s3.png  ← 링크 스티커",
         "- 링크: https://gollagolla.kr",
         "- 스티커 문구: 코스트코 전단 전체 보기",
         "- 위치: '↓ 링크 눌러서 확인' 바로 아래",
         "", "※ 오늘 피드 올린 뒤 '게시물 공유 → 스토리'로 표지를 한 장 더 올리면 피드로 넘어오는 사람이 늘어요."]
open(os.path.join(day, "story.txt"), "w", encoding="utf-8").write("\n".join(story))

# 14일 지난 폴더 정리 + 목록
idx = []
for nm in sorted(os.listdir(OUT), reverse=True):
    p = os.path.join(OUT, nm)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", nm) or not os.path.isdir(p): continue
    if (TODAY - date.fromisoformat(nm)).days > 14: shutil.rmtree(p); continue
    m = json.load(open(os.path.join(p, "meta.json"), encoding="utf-8"))
    rd = lambda f: open(os.path.join(p, f), encoding="utf-8").read() if os.path.exists(os.path.join(p, f)) else ""
    fs = sorted(os.listdir(p))
    idx.append({"date": nm, "title": m["title"], "v": m.get("v", nm), "caption": rd("caption.txt"),
                "imgs": [f for f in fs if re.fullmatch(r"\d+\.png", f)],
                "reel": "reel.mp4" if "reel.mp4" in fs else "", "reel_caption": rd("reel.txt"),
                "stories": [f for f in fs if re.fullmatch(r"s\d\.png", f)], "story_guide": rd("story.txt")})
json.dump(idx, open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{TODAY} {title}: " + ", ".join(x["n"] for x in pick))
