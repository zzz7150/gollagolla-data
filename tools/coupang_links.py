"""쿠팡 파트너스 링크 채우기 — deals.json에서 링크(cp)가 없는 상품만 쿠팡 검색 딥링크로 채움.

사용:  COUPANG_ACCESS_KEY=... COUPANG_SECRET_KEY=... python3 tools/coupang_links.py [--max-calls 10]
키는 절대 저장소에 넣지 말 것(.env는 .gitignore에 있음). 키 원본은 사용자 집 컴퓨터 Documents/golla/coupang_keys.txt.

호출 제한 주의: 공식 확인 전까지 1시간 15회 이하로 운영(30회+면 정지될 수 있다는 자료가 있음, 추정). coupang_calls.json으로 최근 1시간 합계를 세서 자동으로 줄임.
  - 딥링크 1번 호출에 URL 20개씩 묶음 → 기본 최대 10번(=200개)만 부르고 멈춤
  - 같은 검색 주소는 tools/data/link_cache.json에 저장해 다음 주에 재사용(새 상품만 호출)
"""
import argparse, hashlib, hmac, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DEALS = os.path.join(ROOT, "deals.json"); EMART = os.path.join(ROOT, "emart.json"); CACHE = os.path.join(HERE, "data", "link_cache.json")
CALLLOG = os.path.join(HERE, "data", "coupang_calls.json")   # 호출 시각 기록(커밋해서 클라우드·집 PC가 같이 봄)
HOURLY_CAP = 15                                               # 최근 60분 합계 상한(클라우드+집 PC 합산)
HOST = "https://api-gateway.coupang.com"; PATH = "/v2/providers/affiliate_open_api/apis/openapi/deeplink"


def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1); os.environ.setdefault(k.strip(), v.strip())


def keyword(name):
    n = unicodedata.normalize("NFKC", name)
    n = re.sub(r"\(.*?\)", " ", n); n = re.sub(r"[#*]", " ", n)
    n = re.sub(r"\s+\d+(\.\d+)?\s*(개|입|매|캔|팩|PK|PR|CT|C|KG|G|ML|L|M|롤|봉|EA|구|P|정|X\d+).*$", "", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip() or name


def call(urls, ak, sk):
    dt = datetime.now(timezone.utc).strftime("%y%m%dT%H%M%SZ")
    sig = hmac.new(sk.encode(), (dt + "POST" + PATH).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(HOST + PATH, method="POST", data=json.dumps({"coupangUrls": urls}).encode(), headers={
        "Authorization": f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return {o["originalUrl"]: o["shortenUrl"] for o in json.load(r).get("data", [])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--max-calls", type=int, default=10); ap.add_argument("--wait", type=float, default=5)
    a = ap.parse_args(); load_env()
    ak, sk = os.environ.get("COUPANG_ACCESS_KEY"), os.environ.get("COUPANG_SECRET_KEY")
    D = json.load(open(DEALS, encoding="utf-8")); cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    # 이마트 전단(emart.json)도 같이: 코스트코 먼저, 이마트는 그 다음(12-11 사용자 요청)
    EM = json.load(open(EMART, encoding="utf-8")) if os.path.exists(EMART) else {"items": []}
    todo = {}
    for x in D["items"] + EM.get("items", []):
        if x.get("cp"): continue
        u = "https://www.coupang.com/np/search?q=" + urllib.parse.quote(keyword(x["n"]))
        if u in cache: x["cp"] = cache[u]
        else: todo.setdefault(u, []).append(x)
    print(f"캐시로 채움 후 남은 검색 주소 {len(todo)}개")
    urls = list(todo); calls = 0
    log = json.load(open(CALLLOG, encoding="utf-8")) if os.path.exists(CALLLOG) else []
    now = time.time(); log = [t for t in log if now - t < 86400]
    recent = [t for t in log if now - t < 3600]
    budget = max(0, min(a.max_calls, HOURLY_CAP - len(recent)))
    print(f"최근 1시간 호출 {len(recent)}번 → 이번에 쓸 수 있는 호출 {budget}번 (시간당 상한 {HOURLY_CAP})")
    if urls and budget == 0 and recent:
        wait_min = int((3600 - (now - min(recent))) / 60) + 1
        print(f"지금은 호출 안 함. 약 {wait_min}분 뒤 다시 돌리면 돼요.")
    if urls and not (ak and sk): sys.exit("COUPANG_ACCESS_KEY / COUPANG_SECRET_KEY 가 없어요 (.env 또는 환경변수)")
    for i in range(0, len(urls), 20):
        if calls >= budget: print(f"호출 {calls}번에서 멈춤(제한 보호). 남은 {len(urls)-i}개는 1시간 뒤 다시 돌리면 돼요."); break
        log.append(time.time()); calls += 1
        try: got = call(urls[i:i + 20], ak, sk)
        except Exception as e:   # 429·403 등: 바로 멈추고 지금까지 받은 링크는 저장
            print(f"쿠팡 API 오류로 멈춤: {getattr(e, 'code', '')} {type(e).__name__}. 지금까지 받은 링크는 저장해요."); break
        for u, s in got.items():
            cache[u] = s
            for x in todo.get(u, []): x["cp"] = s
        time.sleep(a.wait)
    json.dump(D, open(DEALS, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if EM.get("items"): json.dump(EM, open(EMART, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    os.makedirs(os.path.dirname(CACHE), exist_ok=True); json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump([round(t) for t in log], open(CALLLOG, "w", encoding="utf-8"))
    print(f"API 호출 {calls}번 · 링크 있는 상품 {sum(1 for x in D['items'] if x.get('cp'))}/{len(D['items'])}"
          + (f" · 이마트 {sum(1 for x in EM['items'] if x.get('cp'))}/{len(EM['items'])}" if EM.get("items") else ""))


if __name__ == "__main__":
    main()
