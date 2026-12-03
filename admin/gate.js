// 관리자 비밀번호 잠금 (정적 사이트용 가벼운 잠금: 화면만 가림. 비밀 정보는 두지 말 것)
// HASH가 비어 있으면 '비밀번호 정하기' 화면 → 나온 코드를 HASH에 넣어 배포.
(function () {
  var HASH = "edac7695778122a81805d2d78159be905475abadc7cd476609441c80eff3447f";
  var SALT = "gollagolla-admin-v1", KEY = "gg_admin_ok";
  var css = document.createElement("style");
  css.textContent = "body>*:not(#gg-gate){display:none!important}#gg-gate{position:fixed;inset:0;display:grid;place-items:center;background:#f4f1ea;font:16px system-ui,sans-serif;color:#16110f;padding:16px}#gg-gate form{background:#fff;border:1px solid #e3dbd0;border-radius:12px;padding:20px;width:min(100%,340px)}#gg-gate input,#gg-gate button{width:100%;min-height:44px;font-size:16px;border-radius:8px;margin-top:10px;box-sizing:border-box}#gg-gate input{border:2px solid #e3dbd0;padding:0 10px}#gg-gate button{border:0;background:#d4211a;color:#fff;font-weight:700}#gg-gate p{font-size:14px;color:#4f4741;word-break:break-all}";
  document.head.appendChild(css);
  function ok() { try { return localStorage.getItem(KEY) === HASH && HASH; } catch (e) { return false; } }
  if (HASH && ok()) { css.remove(); return; }
  async function hash(pw) {
    var k = await crypto.subtle.importKey("raw", new TextEncoder().encode(pw), "PBKDF2", false, ["deriveBits"]);
    var b = await crypto.subtle.deriveBits({ name: "PBKDF2", salt: new TextEncoder().encode(SALT), iterations: 200000, hash: "SHA-256" }, k, 256);
    return Array.from(new Uint8Array(b)).map(function (x) { return x.toString(16).padStart(2, "0"); }).join("");
  }
  function show() {
    var g = document.createElement("div"); g.id = "gg-gate";
    g.innerHTML = HASH
      ? '<form><b>골라골라 관리자</b><input type="password" placeholder="비밀번호" autocomplete="current-password" autofocus><button>들어가기</button><p></p></form>'
      : '<form><b>관리자 비밀번호 정하기</b><input type="password" placeholder="새 비밀번호 (8자 이상)" autocomplete="new-password"><button>코드 만들기</button><p>코드가 나오면 그 코드만 Claude에게 보내줘. 비밀번호 자체는 보내지 마.</p></form>';
    document.body.appendChild(g);
    var f = g.querySelector("form"), i = g.querySelector("input"), p = g.querySelector("p");
    f.onsubmit = async function (e) {
      e.preventDefault(); var v = i.value; if (!v) return;
      var h = await hash(v);
      if (!HASH) { if (v.length < 8) { p.textContent = "8자 이상으로 해줘"; return; } p.textContent = "코드: " + h; return; }
      if (h === HASH) { try { localStorage.setItem(KEY, HASH); } catch (e) {} g.remove(); css.remove(); }
      else { p.textContent = "비밀번호가 달라요"; i.value = ""; }
    };
  }
  if (document.body) show(); else document.addEventListener("DOMContentLoaded", show);
})();
