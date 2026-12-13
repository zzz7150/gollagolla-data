# 골라골라 (gollagolla.kr) — Claude Code 작업 안내

코스트코 주간 할인 전단 사이트. 사용자는 한국어·반말 섞인 편한 말투, 쉽고 짧게 설명 선호. 추정 수치는 "추정" 표시.

## 구조
- 호스팅: GitHub Pages (이 저장소 main 루트) + 도메인 gollagolla.kr (Cafe24 DNS: A 185.199.108.153, www CNAME zzz7150.github.io). `git push` = 배포.
- `index.html` 메인. `deals.json`을 같은 출처에서 불러와 렌더. TOP20은 빌드 때 미리 그려둠(SEO).
- `this-week/`, `ending/`, `c/{food,living,kitchen,health,fashion,digital}/`, `about/`·`privacy/`·`contact/`(애드센스용 안내, 문의는 인스타 DM 위주+이메일), `404.html`, `sitemap.xml` — `tools/gen_pages.py`가 생성(직접 고치지 말 것).
- 매장 탭(메인·코스트코 페이지·이케아 페이지 맨 위): 코스트코 / 이마트(emart.json에 행사 중 상품 있을 때만) / 이케아 / ▶ 영상(유튜브 @golla_golla 채널 링크, 새 창, 클릭 이벤트 `click/youtube` — 12-07 메인 영상 칸 대신 이걸로). 메인 탭은 index.html에 직접, 나머지는 gen_pages.py `stores()`.
- 이케아 `/ikea/`: `tools/ikea.py`가 이케아 검색 주소(sik.search.blue.cdtapps.com)에서 기간 한정 할인+가격 인하 상품을 받아 `ikea.json`(추천순 sc: 주방·욕실·세탁 등 생활용품·소모품·싼 물건 위, 큰 가구 아래 — 12-07 사용자 요청. 이케아 식품은 할인 목록에 없음) → gen_pages.py가 `/ikea/` 생성(앞 40개 미리 그림, 필터·검색·더보기는 화면에서). GitHub Actions `ikea.yml`이 매일 05:43 KST 자동 갱신. 상품 사진은 안 씀(링크만), 이케아 링크는 제휴 아님.
- 이마트 `/emart/`: Aside 세션이 이마트 앱 전단 웹화면(eapp.emart.com/webapp/product/flyer)을 읽어 admin '이마트 전단 저장'으로 `emart.json` 저장 → Actions `ikea.yml`(emart.json push 시에도 실행)이 gen_pages로 `/emart/`·탭 생성. 새 전단이 아직 없으면 지난 전단을 '지난 이마트 전단'(노란 안내)으로 계속 보여주고 탭은 유지(12-11 사용자: 창이 없어지면 안 됨). 이마트 상품 쿠팡 링크(cp)는 coupang_links.py가 emart.json도 같이 채움(코스트코 먼저, 같은 시간당 상한) → Aside가 새 전단 저장한 뒤 클라우드에서 coupang_links.py 한 번 돌려 push. 이마트 순위(추천순 sc, gen_pages): 코스트코와 같은 기준(`tools/scoring.py` 공용 — 소모품 +8·주류 -8·지난 전단에도 있던 상품 -18/새 상품 +8) + 싼 가격·할인율. 지난 전단 비교용으로 `data/emart/<시작일>.json`에 쌓고, 화면은 점수 붙은 `emart/data.json`을 읽음. Aside 작업 지시문: `tools/aside_emart.md`. SSG 이마트몰은 자동 접속 차단(403, 우회 금지). 클라우드 환경 허용 주소: api-gateway.coupang.com, www.ikea.com, sik.search.blue.cdtapps.com (+ 안 쓰는 eapp.emart.com, eappfront.emart.com, emart.ssg.com).
- `admin/` 관리자(noindex, robots Disallow): 방문자 현황 + 가격비교 입력.
- `compare.js` / `compare.json` 가격비교(12-06 재개): 인기 1~20위만, 카드의 "쿠팡·네이버·토스 가격 비교" 버튼 → 비교 창(코스트코·쿠팡·네이버 쇼핑커넥트·토스쇼핑). 입력은 admin "어사이드로 상위 20개 한꺼번에"(작업 지시 복사→어사이드 결과 JSON 붙여넣기→저장, 저장엔 GitHub 토큰 필요=사용자 직접 입력, 없으면 결과를 Claude에게 주면 커밋). 쿠팡 url 비우면 deals.json cp(파트너스) 사용. 온라인 가격 72시간 지나면 자동으로 비교 보류.
- 검색 등록: 구글 서치콘솔·네이버 서치어드바이저 소유확인(index.html head 메타태그, 지우지 말 것)+사이트맵 제출 완료(11-29).
- 방문자 통계: GoatCounter (`gollagolla.goatcounter.com`, 메일 인증·방문자 수 공개 설정 완료). 쿠팡/네이버 버튼 클릭은 이벤트 `click/coupang`, `click/coupang/<상품코드>`.

## 매주 작업 (월요일 시트 받으면)
```
python3 tools/build.py data/sheets/sheet_YYYY-MM-DD.csv YYYY-MM-DD   # deals.json 생성(이전 쿠팡 링크 상품코드로 이어붙임)
python3 tools/costco_reviews.py                                      # 코스트코 온라인 리뷰 수(새 상품·28일 지난 것만, 약 10분)
python3 tools/build.py data/sheets/sheet_YYYY-MM-DD.csv YYYY-MM-DD   # 리뷰 수 반영해서 한 번 더(같은 주 재빌드라 링크·NEW 표시 유지)
python3 tools/coupang_links.py --max-calls 10                        # 링크 없는 새 상품만 딥링크 (키는 .env)
python3 tools/gen_pages.py                                           # 주제 페이지·TOP20·sitemap
git add -A && git commit -m "week YYYY-MM-DD" && git push
```
- 쿠팡 키: 클라우드는 환경 `gollagolla-data`의 환경변수(COUPANG_ACCESS_KEY/SECRET_KEY, 새 세션부터 읽힘, api-gateway.coupang.com 허용). 막히면 집 PC에서 `쿠팡링크_실행.bat` 더블클릭(pull→링크→페이지→push, 첫 실행 때 .env 입력).
- 가격 기록: build.py가 `data/sheets/`의 지난 시트에서 같은 상품코드의 다른 행사 최저가를 `hp`(가격)·`hs`(시작일)로 붙임 → 카드에 "지난 할인보다 N원↓" 등 표시. 시트는 지우지 말고 계속 쌓기.
- 리뷰 수: `tools/costco_reviews.py`가 상품코드로(온라인 상품) 또는 이름 검색으로(매장 전용) 코스트코 온라인 리뷰 수·별점을 `tools/data/costco_reviews.json`에 저장 → build.py 판매 신호(s_sell)·스테디셀러(리뷰 100+ 감점 없음)에 씀. 클라우드 허용 주소 www.costco.co.kr.
- 순위: 기본 점수 + 식품·생활용품 가산점(build.py `s_life`) + 이번 주 새 행사 +5(12-07 8→5로 약하게) / 지난주부터 이어진 행사 -18(`s_new`, 단 공식 베스트·리뷰 100+ 스테디셀러는 감점 없음) + 소모품 키워드 +8·주류(DEPT 16) -8(`s_cons`) — 12-07 사용자 요청. 신호 데이터는 `tools/data/`.
- 새 상품: build.py가 지난주 deals.json에 없던 상품코드에 `nw:1` 표시 → 홈 '이번주 새로 들어온 할인' TOP10 + NEW 배지. 같은 주 재빌드해도 유지.
- 날짜: deals.json은 ISO(YYYY-MM-DD)와 예전 MM-DD 둘 다 읽힘.
- 배포 후 https://gollagolla.kr 열어 확인(모바일 폭 포함).
- 폰 글씨: 폰(≤600px)은 버튼 19px·높이 52px, 작은 글씨 17px(12-07). 카톡 브라우저 "가가"(글씨 크기) 설정이 작으면 글씨만 줄어 보임(12-07 사용자 폰에서 확인, 설정 바꾸니 해결). 확인용 페이지 `/check/`(noindex, robots Disallow): 글씨 배율·화면 폭 표시.

## 꼭 지킬 것
- 쿠팡 파트너스 키는 절대 커밋·웹페이지에 넣지 말 것. 원본은 사용자 집 PC `golla` 폴더. 로컬에서 `.env`에 `COUPANG_ACCESS_KEY=`, `COUPANG_SECRET_KEY=` (gitignore됨).
- 쿠팡 API 호출 최소화: 1시간 15회 이하(30회+면 정지 위험 자료 있음, 추정). coupang_links.py가 `tools/data/coupang_calls.json`(호출 시각, 커밋함)으로 최근 1시간 합계를 세서 자동으로 줄이고, API 오류 나면 바로 멈춤. 캐시 `tools/data/link_cache.json`·지난주 상품코드 링크 재사용.
- 비밀번호·토큰·결제 정보는 사용자가 직접 입력.
- 사용자가 발행할 글(블로그·인스타 등)엔 AI/Claude 작성 흔적 금지. 링크는 원문 URL 말고 짧은 글자에 하이퍼링크.
- 쿠팡 링크 근처엔 파트너스 대가성 문구 유지.

## 연결된 것들
- 유튜브 촬영 리스트: 항목마다 상품코드 필수. deals.json `q`(시트 재고)·`ss`(상태 A/N/P/I) 보고 재고 30개 미만·상태 P/I는 빼기(11-30 촬영 때 재고 1~28개 상품 못 찾음).
- 인스타 @gollagollakr(11-30 개설): GitHub Actions(`.github/workflows/insta.yml`)가 하루 5번(00:37·05:47·09:07·13:37·19:17 KST) 돌며 오늘 것 없으면 만들고 내일 것도 미리 만듦(GitHub 예약이 10시간+ 밀려서. 월요일 것은 미리 안 만들고 deals.json push 때 오늘 것 다시 만듦). 관리자 페이지는 오늘 날짜를 먼저 보여주고, 이미지 주소에 생성 시각(v)을 붙여 옛 이미지 캐시 안 남게. 사용자는 점심 12시쯤 직접 게시 `python3 tools/insta_cards.py` 실행(Actions 탭에서 수동 실행도 가능) → `admin/insta/<날짜>/` 피드 7장+캡션, 릴스 reel.mp4(17초, 음악 없음→사용자가 인스타에서 추가)+reel.txt, 스토리 s1~s3(목록·할인가 퀴즈·링크)+story.txt → main push. 사용자는 `gollagolla.kr/admin/insta.html`에서 직접 게시(피드는 "사진 저장" 7번 탭→앱에서 여러 장 선택, 인스타 공유창은 여러 장이면 피드가 안 뜸). 피드·릴스 자동 게시는 사용자 PC Aside 예약작업 12:00(지시문 `tools/aside_insta.md`, 스토리는 웹 불가라 폰으로). 요일별 주제 고정, 주류(시트 DEPT 16) 제외, 캡션 AI 흔적 금지, **해시태그 5개까지**(인스타 제한, `tags5()`). 강조 키워드(모든 게시물 공통): "누구보다 빠른 코스트코 할인 전단, 매주 월요일 업데이트", 캡션 첫 줄 "[코스트코 이번주 할인]"(검색에 잘 걸리게) + 프로필 링크·@gollagollakr 팔로우·유튜브 @golla_golla(12-11). 상품 그림은 3D 아이콘(`tools/insta_icons.py` 상품명 키워드→`tools/emoji/` Fluent Emoji 3D, MIT) — 실사진은 사용자가 매일 못 찍고 남의 상품 사진은 저작권 문제라 안 씀. "코스트코" 글씨는 크게, 로고 이미지는 상표 문제로 안 씀(12-10). 프로필 이미지는 `node tools/insta_cards.js <폴더>`(Playwright).
- 홈페이지 가격비교 갱신: Aside 연결된 세션(사용자 PC 쪽)이 담당. 주간 리스트 올라오면 자동 실행(12-07 사용자 설정). 인기 1~20위 중 행사 중인 상품만, 쿠팡·네이버(쇼핑커넥트)·토스(베스트 랭킹만) 확인 → Aside에서 gollagolla.kr/admin 일괄 저장(토큰 저장 완료). 저장 확인은 gollagolla.kr/compare.json으로(raw.githubusercontent는 캐시로 늦음).
- 네이버 블로그 3번 'gollagolla-'(ljhljh7150, 이름 변경 완료) 자동 발행 예약작업: 매일 10:00/17:00, 글 끝에 쿠팡 링크 1~3개 + 대가성 문구 + "이번 주 할인 품목 더 보기"(홈페이지 링크). Aside 프로필 '골라골라' 사용.
- 예약작업 문구 수정(gollagolla.kr 링크·상품코드 반영)은 집 PC(JY-20190909IAIS)에서 승인 대기 중.


## 남은 일
- [대기] 인스타 자동 게시(공식 API): 프로페셔널 전환 완료. Meta 개발자 등록이 "새 기기" 보안 제한으로 막힘(11-30) → 풀리면 앱 만들기→토큰을 GitHub 저장소 Secrets에 사용자가 직접 등록→JPG 출력·insta.yml에 게시 단계 추가·60일 토큰 갱신.
- [나중] 애드센스, 유튜브 영상픽(영상 생기면 노출), 상품별 개별 페이지(방문자 늘면. 전부 말고 인기 상위 50개만, 행사 끝나도 페이지 유지·할인 이력 페이지로)
