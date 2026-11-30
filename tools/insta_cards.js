// 인스타 이미지 만들기: 프로필 사진 + 카드뉴스(새로 들어온 할인 TOP5 / 인기 TOP5)
// 사용: node tools/insta_cards.js <출력폴더> [new|top]
// deals.json을 읽어서 1080x1350 카드 7장 + profile.png(1080x1080)을 만듦. Playwright 필요.
const fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const ROOT = path.join(__dirname, "..");
const out = process.argv[2] || "insta_out";
const mode = process.argv[3] || "new";
fs.mkdirSync(out, { recursive: true });
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "deals.json"), "utf8"));
const today = D.meta.today;
const pc = x => Math.round(100 - 100 * x.p / x.o);
const live = D.items.filter(x => (x.e || "9999") > today && !x.chk).sort((a, b) => a.rk - b.rk);  // 오늘 끝나는 건 제외
// 인스타용: 할인 15% 이상, 술은 1개까지(영문 이름 와인 등은 알아보기 어려워서)
const BOOZE = /와인|리슬링|샤도네|쉬라즈|까베|CAB|맥주|위스키|럼|짐빔|하이네켄|칭따오|코젤|사케|사리갈레|스파클링|모스카토|샴페인|^[A-Z0-9 .'&-]+$/i;
const pick = []; let booze = 0;
for (const x of (mode === "new" ? live.filter(x => x.nw && pc(x) >= 15) : live)) {
  if (BOOZE.test(x.n)) { if (booze++) continue; }
  pick.push(x); if (pick.length === 5) break;
}
const won = n => n.toLocaleString("ko-KR") + "원";
const md = s => { const [, m, d] = s.split("-"); return `${+m}.${+d}`; };
const pretty = n => n.replace(/([A-Z가-힣])\s*X\s*(\d)/gi, "$1 × $2").replace(/\s+/g, " ").trim();
// 주차 범위: 오늘(월) ~ 일요일
const t0 = new Date(today + "T00:00:00"); const t1 = new Date(t0); t1.setDate(t0.getDate() + 6);
const range = `${t0.getMonth() + 1}.${t0.getDate()} ~ ${t1.getMonth() + 1}.${t1.getDate()}`;

const CSS = `
@import url("https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&display=swap");
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1350px;font-family:"Noto Sans KR",sans-serif;color:#1b1512;background:#f6f3ee;overflow:hidden}
.brand{position:absolute;left:64px;bottom:56px;font-weight:900;font-size:34px;color:#d4211a}
.brand span{font-weight:700;font-size:24px;color:#6b625b;margin-left:12px}
.pg{position:absolute;right:64px;bottom:60px;font-weight:700;font-size:26px;color:#9a918a}
.new{display:inline-block;background:#d4211a;color:#fff;font-weight:900;font-size:30px;padding:8px 16px;border-radius:8px;letter-spacing:1px}
`;
const page = (body, bg) => `<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body style="${bg || ""}">${body}</body></html>`;

const cover = () => page(`
<div style="position:absolute;inset:0;background:#d4211a"></div>
<div style="position:absolute;left:72px;right:72px;top:150px;color:#fff">
  <div style="display:inline-block;background:#ffd400;color:#1b1512;font-weight:900;font-size:34px;padding:10px 22px;border-radius:10px">${D.meta.week} · ${range}</div>
  <h1 style="font-weight:900;font-size:118px;line-height:1.12;margin-top:56px;letter-spacing:-3px">${mode === "new" ? "이번 주<br>새로 들어온<br>코스트코 할인" : "이번 주<br>코스트코<br>인기 할인"}</h1>
  <div style="font-weight:900;font-size:92px;color:#ffd400;margin-top:18px">TOP 5</div>
  <p style="font-size:38px;font-weight:700;margin-top:56px;opacity:.92">${mode === "new" ? "지난주엔 없던 행사만 골랐어요" : "많이 찾고 잘 팔리는 순서예요"}</p>
</div>
<div style="position:absolute;right:72px;bottom:70px;color:#fff;font-weight:900;font-size:36px">옆으로 넘기기 →</div>
<div style="position:absolute;left:72px;bottom:70px;color:#fff;font-weight:900;font-size:36px">골라골라</div>`);

const card = (x, i) => page(`
<div style="position:absolute;left:64px;right:64px;top:80px;display:flex;align-items:center;gap:24px">
  <div style="width:120px;height:120px;border-radius:24px;background:#ffd400;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:76px">${i + 1}</div>
  ${x.nw ? '<span class="new">NEW</span>' : ""}
  <span style="font-weight:700;font-size:30px;color:#6b625b">${x.c}</span>
</div>
<div style="position:absolute;left:64px;right:64px;top:290px">
  <h2 style="font-weight:900;font-size:${pretty(x.n).length > 12 ? 84 : 100}px;line-height:1.15;letter-spacing:-2px;word-break:keep-all">${pretty(x.n)}</h2>
  <div style="font-size:30px;color:#6b625b;margin-top:18px;font-weight:700">상품코드 ${x.id}</div>
</div>
<div style="position:absolute;left:64px;right:64px;top:700px;background:#fff;border-radius:28px;padding:48px 52px;border:3px solid #1b1512">
  <div style="font-size:40px;color:#9a918a;text-decoration:line-through;font-weight:700">${won(x.o)}</div>
  <div style="display:flex;align-items:flex-end;justify-content:space-between;margin-top:6px">
    <div style="font-weight:900;font-size:128px;color:#d4211a;letter-spacing:-3px;line-height:1">${won(x.p)}</div>
    <div style="background:#ffd400;font-weight:900;font-size:60px;padding:8px 20px;border-radius:14px;transform:rotate(-3deg)">-${pc(x)}%</div>
  </div>
  <div style="font-size:34px;font-weight:700;margin-top:30px">${md(x.e)}까지 · ${won(x.o - x.p)} 할인</div>
</div>
<div class="brand">골라골라<span>gollagolla.kr</span></div><div class="pg">${i + 2} / 7</div>`);

const cta = () => page(`
<div style="position:absolute;inset:0;background:#1b1512"></div>
<div style="position:absolute;left:72px;right:72px;top:200px;color:#fff">
  <h2 style="font-weight:900;font-size:92px;line-height:1.2;letter-spacing:-2px">이번 주 할인<br><span style="color:#ffd400">${D.meta.count}개</span> 전체 목록은</h2>
  <div style="margin-top:64px;display:inline-block;background:#d4211a;font-weight:900;font-size:60px;padding:20px 34px;border-radius:16px">gollagolla.kr</div>
  <p style="font-size:40px;font-weight:700;margin-top:40px;opacity:.9">프로필 링크에서 바로 볼 수 있어요</p>
  <p style="font-size:34px;margin-top:120px;opacity:.75;line-height:1.6">저장해두고 장볼 때 꺼내 보세요 📌<br>가격·행사는 지점마다 다를 수 있어요</p>
</div>
<div class="pg" style="color:#6b625b">7 / 7</div>`);

const profile = () => `<!doctype html><html><head><meta charset="utf-8"><style>${CSS}
body{width:1080px;height:1080px;background:#d4211a;display:flex;align-items:center;justify-content:center;flex-direction:column}</style></head><body>
<div style="font-weight:900;font-size:236px;color:#fff;letter-spacing:-10px;line-height:1">골라골라</div>
<div style="margin-top:48px;background:#ffd400;color:#1b1512;font-weight:900;font-size:76px;padding:12px 40px;border-radius:18px">이번주 할인</div>
</body></html>`;

(async () => {
  const b = await chromium.launch();
  const shot = async (html, file, w, h) => {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    await p.setContent(html, { waitUntil: "networkidle" });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(out, file) });
    await p.close();
  };
  await shot(profile(), "profile.png", 1080, 1080);
  await shot(cover(), "01_cover.png", 1080, 1350);
  for (let i = 0; i < pick.length; i++) await shot(card(pick[i], i), `0${i + 2}_${pick[i].id}.png`, 1080, 1350);
  await shot(cta(), "07_link.png", 1080, 1350);
  await b.close();
  console.log(JSON.stringify(pick.map(x => [x.n, x.p, pc(x), x.e]), null, 0));
})();
