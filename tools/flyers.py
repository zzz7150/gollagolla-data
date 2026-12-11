"""전단·행사 이미지 받아두기 → 사이트 안에서 작게 보여주고 누르면 크게 보기(12-12 사용자 요청: 밖으로 안 보내고 머물게)
- 이마트: emart.json의 meta.flyer [{src, cap}] → emart/flyer/p1.jpg, p2.jpg … (면 순서)
- 이케아: ikea_banners.json의 items [{src, cap, sub, k, m}] → ikea/banner/b1.jpg, b2.jpg …
- 주소 목록이 지난번과 같고 파일이 다 있으면 다시 안 받음. 하나라도 못 받으면 그 묶음은 통째로 지움(번호가 어긋나지 않게)
사용: python3 tools/flyers.py   (gen_pages.py 전에)"""
import glob, json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def fetch(url, referer):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer, "Accept": "image/*"})
    data = urllib.request.urlopen(req, timeout=40).read()
    if len(data) < 3000 or data[:2] not in (b"\xff\xd8", b"\x89P", b"RI", b"GI"):
        raise ValueError(f"이미지 아님({len(data)}바이트)")
    return data


def shrink(files):
    """원본(1MB 넘는 전단)을 폭 1200으로 줄이고, 목록용 작은 파일(_s, 폭 240)도 만듦. Pillow 없으면 원본 그대로"""
    try:
        import PIL.Image as Image
    except Exception as e:
        print("Pillow 없음 → 원본 그대로:", e); return
    for f in files:
        im = Image.open(f).convert("RGB")
        if im.width > 1200: im = im.resize((1200, round(im.height * 1200 / im.width)))
        im.save(f, "JPEG", quality=80, optimize=True, progressive=True)
        sm = im.copy(); sm.thumbnail((240, 4000)); sm.save(f[:-4] + "_s.jpg", "JPEG", quality=78, optimize=True)


def sync(srcs, outdir, prefix, referer):
    os.makedirs(outdir, exist_ok=True)
    stamp = os.path.join(outdir, "src.json")
    files = [os.path.join(outdir, f"{prefix}{i + 1}.jpg") for i in range(len(srcs))]
    old = json.load(open(stamp, encoding="utf-8")) if os.path.exists(stamp) else []
    if srcs and old == srcs and all(os.path.exists(f) and os.path.exists(f[:-4] + "_s.jpg") for f in files):
        print(outdir, "그대로", len(srcs)); return
    for f in glob.glob(os.path.join(outdir, f"{prefix}*.jpg")): os.remove(f)
    if os.path.exists(stamp): os.remove(stamp)
    try:
        for u, f in zip(srcs, files): open(f, "wb").write(fetch(u, referer))
        shrink(files)
    except Exception as e:
        print(outdir, "실패 → 이번엔 이미지 없이:", e)
        for f in files + [f[:-4] + "_s.jpg" for f in files]:
            if os.path.exists(f): os.remove(f)
        return
    if srcs: json.dump(srcs, open(stamp, "w", encoding="utf-8"), ensure_ascii=False)
    print(outdir, "받음", len(srcs))


def load(p):
    p = os.path.join(ROOT, p)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


em = (load("emart.json").get("meta") or {}).get("flyer") or []
sync([f["src"] for f in em if f.get("src", "").startswith("https://")], os.path.join(ROOT, "emart", "flyer"), "p", "https://eapp.emart.com/")
ib = load("ikea_banners.json").get("items") or []
sync([b["src"] for b in ib if b.get("src", "").startswith("https://")], os.path.join(ROOT, "ikea", "banner"), "b", "https://www.ikea.com/kr/ko/offers/")
