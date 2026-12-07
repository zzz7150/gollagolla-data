"""코스트코 온라인몰 리뷰 수·별점 → tools/data/costco_reviews.json (순위의 '실제로 많이 사는' 신호, 12-07 사용자 요청)
사용: python3 tools/costco_reviews.py [--max 700] [--days 28]
- 상품코드로 먼저 찾고(온라인 판매 상품), 없으면(매장 전용) 상품명 검색 결과 중 이름이 가장 비슷한 것을 씀.
- 한 번 받은 값은 --days(기본 28일) 동안 다시 안 받음. 요청 사이 0.4초 쉼.
- 리뷰 수는 판매량이 아니라 '많이 사는 상품일수록 리뷰가 쌓인다'는 대리 지표(추정)."""
import argparse, json, os, re, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "data", "costco_reviews.json")
BASE = "https://www.costco.co.kr/rest/v2/korea/products"
KST = timezone(timedelta(hours=9))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"\[.*?\]|\(.*?\)|/ ?최소구매.*$", " ", s)
    return re.sub(r"[^가-힣a-z]", "", s)


def sim(a, b):
    A = {a[i:i + 2] for i in range(len(a) - 1)}; B = {b[i:i + 2] for i in range(len(b) - 1)}
    return len(A & B) / max(1, len(A)) if A else 0


def query(name):
    n = unicodedata.normalize("NFKC", name)
    n = re.sub(r"\(.*?\)", " ", n)
    n = re.sub(r"\s*\d+(\.\d+)?\s*(개|입|매|캔|팩|PK|PR|CT|C|KG|G|ML|L|M|롤|봉|EA|구|P|정|X\d+).*$", "", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip() or name


def lookup(x):
    p = get(f"{BASE}/{x['id']}?lang=ko&curr=KRW&fields=FULL") if x.get("id") else None
    if p and p.get("name"):
        return {"r": p.get("numberOfReviews") or 0, "rt": p.get("averageRating") or 0, "nm": p["name"], "how": "code"}
    time.sleep(0.4)
    q = urllib.parse.urlencode({"query": query(x["n"]), "fields": "FULL", "pageSize": 8, "lang": "ko", "curr": "KRW"})
    j = get(f"{BASE}/search?{q}") or {}
    me, best = norm(x["n"]), None
    for c in j.get("products", []):
        s = sim(me, norm(c.get("name", "")))
        if s >= .5 and (best is None or (s, c.get("numberOfReviews") or 0) > best[0]): best = ((s, c.get("numberOfReviews") or 0), c)
    if not best: return {"r": 0, "rt": 0, "nm": "", "how": "none"}
    c = best[1]
    return {"r": c.get("numberOfReviews") or 0, "rt": c.get("averageRating") or 0, "nm": c.get("name", ""), "how": f"search {best[0][0]:.2f}"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--max", type=int, default=700); ap.add_argument("--days", type=int, default=28)
    a = ap.parse_args()
    items = json.load(open(os.path.join(ROOT, "deals.json"), encoding="utf-8"))["items"]
    cache = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    now = datetime.now(KST); done = 0
    for x in items:
        c = cache.get(x["id"])
        if c and (now - datetime.fromisoformat(c["at"])).days < a.days: continue
        if done >= a.max: break
        try: v = lookup(x)
        except Exception as e: print("멈춤:", x["id"], type(e).__name__, e); break
        v["at"] = now.isoformat(timespec="minutes"); v["n"] = x["n"]; cache[x["id"]] = v; done += 1
        if done % 50 == 0:
            json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False); print(done, "개…")
        time.sleep(0.4)
    json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    have = [cache[x["id"]] for x in items if x["id"] in cache]
    print(f"이번에 받은 {done}개 · 이번 주 상품 중 리뷰 있음 {sum(1 for v in have if v['r'])}/{len(items)}")


if __name__ == "__main__":
    main()
