"""쿠팡 탭: 오늘의 특가(골드박스) + 카테고리 베스트 → 할인 크고 자주 사는 상품만 골라 coupang.json (12-12 사용자 요청)
- 하루 1번(골드박스 07:30 갱신 뒤). 호출: 골드박스 1 + 베스트 카테고리 최대 7 = 8번 이하
- 호출 기록은 coupang_links.py와 같은 tools/data/coupang_calls.json을 같이 써서 시간당 상한(15, 추정) 안 넘게
- 고르는 기준: 생활 소모품·식품 + 베스트 순위 + 특가 순서, 고가·주류·패션 감점 → 특가 16개(카테고리당 5) + 베스트 12개(카테고리당 3)
- 응답 필드가 문서와 다를 수 있어 여러 이름을 같이 봄. 첫 2개 원본은 tools/data/coupang_raw_sample.json에 남김(확인용)
사용: COUPANG_ACCESS_KEY=... COUPANG_SECRET_KEY=... python3 tools/coupang_deals.py"""
import hashlib, hmac, json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from scoring import CONS, LIQUOR

OUT = os.path.join(ROOT, "coupang.json"); RAW = os.path.join(HERE, "data", "coupang_raw_sample.json")
CALLLOG = os.path.join(HERE, "data", "coupang_calls.json"); HOURLY_CAP = 15
HOST = "https://api-gateway.coupang.com"; BASE = "/v2/providers/affiliate_open_api/apis/openapi/products"
CATS = [(1014, "생활용품"), (1012, "식품"), (1013, "주방용품"), (1011, "출산·유아동"), (1024, "건강식품"), (1029, "반려동물"), (1016, "가전디지털")]
KEEP, PER_CAT = 20, 6
KST = timezone(timedelta(hours=9))


def get(path, query, ak, sk):
    dt = datetime.now(timezone.utc).strftime("%y%m%dT%H%M%SZ")
    sig = hmac.new(sk.encode(), (dt + "GET" + path + query).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(HOST + path + ("?" + query if query else ""), headers={
        "Authorization": f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    d = j.get("data")
    if isinstance(d, dict): d = d.get("productData") or d.get("products") or []
    return d or []


def num(v):
    try: return int(float(str(v).replace(",", "")))
    except Exception: return 0


def pick(x, *keys):
    for k in keys:
        if x.get(k) not in (None, ""): return x[k]
    return None


def norm(x, gold, cat=None, rank=None):
    p = num(pick(x, "productPrice", "salePrice", "price"))
    o = num(pick(x, "originalPrice", "basePrice", "listPrice", "productOriginalPrice"))
    pc = num(pick(x, "discountRate", "discountPercent"))
    if not pc and o > p > 0: pc = round((o - p) / o * 100)
    if not o and pc and p: o = round(p / (1 - pc / 100) / 10) * 10
    return {"id": str(pick(x, "productId", "itemId") or ""), "n": str(pick(x, "productName", "name") or "").strip(), "p": p,
            "o": o if o > p else None, "pc": pc if 0 < pc < 95 else 0, "img": pick(x, "productImage", "image") or "",
            "url": pick(x, "productUrl", "url") or "", "rk": bool(x.get("isRocket")), "fr": bool(x.get("isFreeShipping")),
            "c": cat or str(x.get("categoryName") or ""), "g": gold, "r": rank, "gr": num(x.get("rank")) if gold else None}


def score(x):
    s = min(x["pc"], 60) / 4                                   # 할인율(최대 15점)
    s += 6 if CONS.search(x["n"]) else 0                       # 자주 사는 생활 소모품·식품
    if x["r"]: s += 6 if x["r"] <= 10 else 3 if x["r"] <= 30 else 1   # 카테고리 베스트 순위(많이 팔림)
    if x["g"]: s += 4 + (2 if (x.get("gr") or 99) <= 10 else 0)   # 오늘의 특가(앞 순서면 더)
    s -= 3 if re.search(r"패션|의류|뷰티|화장품", x["c"]) else 0
    s += 1 if x["rk"] else 0
    s -= 6 if x["p"] > 300000 else 0
    s -= 12 if LIQUOR.search(x["n"]) else 0
    return round(s, 1)


def main():
    ak, sk = os.environ.get("COUPANG_ACCESS_KEY"), os.environ.get("COUPANG_SECRET_KEY")
    if not (ak and sk): sys.exit("COUPANG_ACCESS_KEY / COUPANG_SECRET_KEY 없음")
    log = json.load(open(CALLLOG, encoding="utf-8")) if os.path.exists(CALLLOG) else []
    now = time.time(); log = [t for t in log if now - t < 86400]
    budget = max(0, HOURLY_CAP - sum(1 for t in log if now - t < 3600))
    print("이번에 쓸 수 있는 호출", budget)
    raw, items, calls = {}, {}, 0
    plan = [("goldbox", "", None)] + [(f"bestcategories/{cid}", "limit=50", name) for cid, name in CATS]
    for path, q, cat in plan:
        if calls >= min(budget, len(plan)): print("호출 상한 보호로 멈춤"); break
        log.append(time.time()); calls += 1
        try: data = get(f"{BASE}/{path}", q, ak, sk)
        except Exception as e:
            print("오류", path, getattr(e, "code", ""), type(e).__name__); continue
        raw[path] = data[:2]
        for i, x in enumerate(data):
            y = norm(x, path == "goldbox", cat, None if path == "goldbox" else i + 1)
            if not (y["n"] and y["p"] and y["url"]): continue
            k = y["id"] or y["url"]
            if k in items:   # 특가와 베스트에 둘 다 있으면 합침
                z = items[k]; z["g"] = z["g"] or y["g"]; z["r"] = min(filter(None, [z["r"], y["r"]]), default=None)
                z["pc"] = max(z["pc"], y["pc"]); z["o"] = z["o"] or y["o"]; z["c"] = z["c"] or y["c"]
            else: items[k] = y
        time.sleep(1.5)
    os.makedirs(os.path.dirname(RAW), exist_ok=True)
    json.dump([round(t) for t in log], open(CALLLOG, "w", encoding="utf-8"))
    json.dump(raw, open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = list(items.values())
    for x in L: x["sc"] = score(x)
    # 쿠팡 API는 정가·할인율을 안 줌(12-12 첫 실행 확인) → 두 묶음: 오늘의 특가(골드박스) / 많이 팔리는 베스트(20위 안)
    has_pc = any(x["pc"] for x in L)
    L.sort(key=lambda x: -x["sc"])
    def take(src, n, per_cat):
        out, per = [], {}
        for x in src:
            if per.get(x["c"], 0) >= per_cat: continue
            per[x["c"]] = per.get(x["c"], 0) + 1; out.append(x)
            if len(out) >= n: break
        return out
    g = take([x for x in L if x["g"]], 16, 5); gid = {x["id"] for x in g}
    b = take([x for x in L if not x["g"] and x["r"] and x["r"] <= 20 and x["id"] not in gid], 12, 3)
    for x in g: x["t"] = "g"
    for x in b: x["t"] = "b"
    out = g + b
    if not out: sys.exit("받은 상품이 없어 저장 안 함(지난 데이터 유지)")
    meta = {"updated": datetime.now(KST).strftime("%Y-%m-%d %H:%M"), "calls": calls, "pool": len(items),
            "gold": sum(1 for x in items.values() if x["g"]), "has_discount": has_pc}
    json.dump({"meta": meta, "items": out}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(meta, [(x["n"][:20], x["p"], x["pc"], x["sc"]) for x in out[:5]])


if __name__ == "__main__":
    main()
