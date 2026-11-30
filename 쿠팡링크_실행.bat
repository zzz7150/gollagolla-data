@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 골라골라 쿠팡 링크 채우기

echo ==========================================
echo   골라골라 쿠팡 링크 채우기
echo ==========================================
echo.

rem --- 파이썬 찾기 (py 또는 python) ---
set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo [오류] 파이썬이 없어요. https://www.python.org 에서 설치하고
  echo        설치 첫 화면에서 "Add python.exe to PATH" 체크해 주세요.
  goto end
)

rem --- 깃 확인 ---
where git >nul 2>nul || (
  echo [오류] git이 없어요. https://git-scm.com 에서 설치해 주세요.
  goto end
)

rem --- 쿠팡 키 파일(.env) 없으면 처음 한 번만 입력받기 ---
if not exist ".env" (
  echo 처음 한 번만 쿠팡 파트너스 키를 넣어요. golla 폴더 coupang_keys.txt 에 있어요.
  echo 이 파일은 내 PC에만 저장되고 깃허브에는 안 올라가요.
  echo.
  set /p AK=ACCESS KEY 붙여넣고 엔터:
  set /p SK=SECRET KEY 붙여넣고 엔터:
  call :writeenv
  echo.
)

echo [1/4] 최신 데이터 받는 중...
git pull || (echo [오류] git pull 실패. 화면 캡처해서 보내 주세요. & goto end)

echo.
echo [2/4] 쿠팡 링크 만드는 중... (최대 14번 호출)
%PY% tools\coupang_links.py --max-calls 14 || (echo [오류] 링크 만들기 실패. 화면 캡처해서 보내 주세요. & goto end)

echo.
echo [3/4] 페이지 다시 만드는 중...
%PY% tools\gen_pages.py || (echo [오류] 페이지 만들기 실패. 화면 캡처해서 보내 주세요. & goto end)

echo.
echo [4/4] 사이트에 올리는 중...
git add -A
git commit -m "coupang links (PC)" || echo 바뀐 게 없어서 올릴 게 없어요.
git push || (echo [오류] git push 실패. 화면 캡처해서 보내 주세요. & goto end)

echo.
echo ==========================================
echo   끝! 1~2분 뒤 https://gollagolla.kr 에 반영돼요.
echo ==========================================

:end
echo.
pause
exit /b

:writeenv
setlocal EnableDelayedExpansion
> ".env" (
  echo COUPANG_ACCESS_KEY=!AK!
  echo COUPANG_SECRET_KEY=!SK!
)
endlocal
exit /b
