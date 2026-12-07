"""이케아 코리아 할인 상품 → ikea.json (저장소 루트). 사용: python3 tools/ikea.py
- 기간 한정 할인(time_restricted: 시작·종료일·할인율 있음) + 더 낮은 새로운 가격(new_lower_price: 상시 인하)
- 이케아 사이트 목록 화면이 쓰는 검색 주소(sik.search.blue.cdtapps.com)를 그대로 씀. 상품 사진은 안 가져옴(링크만).
- 요청은 24개씩, 사이사이 1초 쉼. 한 번 돌릴 때 40번 안쪽(추정 750개 내외)."""
import json, math, os, re, time, urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ikea.json")
API = "https://sik.search.blue.cdtapps.com/kr/ko/search?c=listaf&v=20240110"
KINDS = [("time_restricted", "기간 한정"), ("new_lower_price", "가격 인하")]
SIZE, MAX_REQ = 24, 40


def page(kind, offset):
    body = {"searchParameters": {"input": kind, "type": "SPECIAL"},
            "components": [{"component": "PRIMARY_AREA", "types": {"main": "PRODUCT", "breakouts": []},
                            "filterConfig": {"max-num-filters": 0}, "window": {"offset": offset, "size": SIZE}}]}
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)["results"][0]
    return res.get("metadata", {}).get("max", 0), [i["product"] for i in res.get("items", []) if "product" in i]


def num(v):
    try: return int(str(v).replace(",", "").strip())
    except Exception: return 0


# 추천 점수(사용자 요청 12-07): 자주 사고 빨리 쓰는 생활용품·소모품·싼 물건을 위로, 큰 가구는 아래로
CAT_W = {"주방용품": 10, "욕실": 9, "세탁/청소": 9, "수납 용품": 8, "홈데코/장식품": 7, "텍스타일/러그": 6, "겨울 제품": 6,
         "어린이 IKEA": 5, "조명": 4, "아웃도어/야외용품": 4, "커튼/블라인드": 3, "가전제품": 3, "홈스마트": 3, "화분/식물": 3,
         "주방가구": 3, "책상/사무용의자": 2, "식탁/테이블/의자": 2, "수납 가구": 2, "셀프 인테리어": 1, "침대/매트리스": 1, "소파/암체어": 1}
USE_RE = re.compile(r"보관용기|용기|지퍼|봉투|냅킨|양초|캔들|수건|타월|행주|옷걸이|빨래|휴지통|컵|머그|접시|그릇|볼|수세미|솔|바구니|수납함|박스|쿠션커버|베개커버|이불커버|커버|건전지|전구|식품|채소|도마|칼|팬|냄비|소스|정리|파우치|가방|장바구니|매트")
def score(x):
    s = CAT_W.get(x["c"], 3) + (4 if USE_RE.search(x["d"]) else 0)
    s += 4 if x["p"] <= 10000 else 2 if x["p"] <= 30000 else 1 if x["p"] <= 50000 else -3 if x["p"] > 200000 else 0
    return round(s + min(4, math.log10(x["rc"] + 1) * 1.6) + x["pc"] / 25, 2)


def main():
    out, seen, req = [], set(), 0
    for kind, label in KINDS:
        off, total = 0, None
        while req < MAX_REQ and (total is None or off < total):
            total, items = page(kind, off); req += 1; off += SIZE
            for p in items:
                sp = p.get("salesPrice") or {}
                cur, prev = num((sp.get("current") or {}).get("wholeNumber")), num((sp.get("previous") or {}).get("wholeNumber"))
                pid = p.get("itemNo") or p.get("id")
                if not pid or pid in seen or not cur or prev <= cur: continue
                seen.add(pid)
                cat = (p.get("categoryPath") or [{}])[0].get("name", "")
                desc = " · ".join(x for x in [p.get("typeName"), p.get("validDesignText"), p.get("itemMeasureReferenceText")] if x)
                out.append({"id": pid, "n": p.get("name", ""), "d": desc, "c": cat, "k": label, "p": cur, "o": prev,
                            "pc": round((prev - cur) / prev * 100), "s": sp.get("validFrom", ""), "e": sp.get("validTo", ""),
                            "lc": 1 if p.get("lastChance") else 0, "r": p.get("ratingValue") or 0, "rc": p.get("ratingCount") or 0,
                            "url": p.get("pipUrl", "")})
            if not items: break
            time.sleep(1)
    for x in out: x["sc"] = score(x)
    out.sort(key=lambda x: -x["sc"])
    now = datetime.now(timezone(timedelta(hours=9)))
    meta = {"updated": now.strftime("%Y-%m-%d %H:%M"), "count": len(out), "requests": req,
            "kinds": {l: sum(1 for x in out if x["k"] == l) for _, l in KINDS}}
    json.dump({"meta": meta, "items": out}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("ikea.json", meta)


if __name__ == "__main__":
    main()
