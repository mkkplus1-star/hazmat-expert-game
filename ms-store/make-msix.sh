#!/usr/bin/env bash
# 위험물 전문가 키우기 — MS 스토어용 MSIX 생성 (PWABuilder 생성 API 직접 호출)
#
# 사용: bash work/hazmat-expert-game/ms-store/make-msix.sh
# 성공: exit 0, work/hazmat-expert-game/ms-store/package/ 에 zip 저장
# 실패: exit 1, 서비스 오류 원문 출력
set -u
cd "$(dirname "$0")" || exit 1
OUT="package"
mkdir -p "$OUT" /tmp/hzmsix

python3 - <<'PY'
import json, urllib.request
man = json.load(urllib.request.urlopen(
    "https://mkkplus1-star.github.io/hazmat-expert-game/manifest.webmanifest", timeout=60))
body = {
    "packageId": "2B186A2E.4841292AA5F46",
    "name": "위험물 전문가 키우기",
    "url": "https://mkkplus1-star.github.io/hazmat-expert-game/",
    "manifestUrl": "https://mkkplus1-star.github.io/hazmat-expert-game/manifest.webmanifest",
    "manifest": man,                       # 매니페스트 조회 서비스 장애 우회
    "version": "1.0.0.0",
    "allowSigning": True,
    "publisher": {
        "displayName": "이정재",
        "commonName": "CN=E4EC6A71-77C8-4C39-8E00-42D59B4F5724"
    },
    "generateModernPackage": True,
    "resourceLanguage": "ko",
    "targetDeviceFamilies": ["Desktop"],
    "images": {
        "baseImage": "https://mkkplus1-star.github.io/hazmat-expert-game/icons/icon-512.png",
        "padding": 0.0
    }
}
open('/tmp/hzmsix/req.json', 'w').write(json.dumps(body, ensure_ascii=False))
print('요청 본문 준비 완료')
PY

echo "생성 API 호출 중 (보통 30~120초)..."
code=$(curl -s -m 300 -o /tmp/hzmsix/out.bin -w '%{http_code}' \
  -X POST 'https://pwabuilder-windows-docker.azurewebsites.net/Msix/GenerateZip' \
  -H 'Content-Type: application/json' --data-binary @/tmp/hzmsix/req.json)

if [ "$code" != "200" ]; then
  echo "실패: HTTP $code"
  echo "--- 서비스 응답(앞부분) ---"
  head -c 800 /tmp/hzmsix/out.bin; echo
  exit 1
fi

stamp=$(date +%Y%m%d-%H%M)
cp /tmp/hzmsix/out.bin "$OUT/hazmat-msix-$stamp.zip"
echo "성공: $OUT/hazmat-msix-$stamp.zip ($(stat -c%s "$OUT/hazmat-msix-$stamp.zip") bytes)"
python3 - "$OUT/hazmat-msix-$stamp.zip" <<'PY'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
for n in z.namelist():
    print('  %-60s %10d' % (n, z.getinfo(n).file_size))
PY
exit 0
