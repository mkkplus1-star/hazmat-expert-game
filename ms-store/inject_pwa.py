#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""index.html 에 PWA 배선(manifest 링크·서비스 워커 등록)을 삽입한다.

    python3 ms-store/inject_pwa.py [index.html]

- 게임 본문(HTML/JS)은 건드리지 않고, 마커 주석 사이에 두 블록만 넣는다.
- 이미 들어 있으면 아무것도 하지 않는다(여러 번 실행해도 안전).
"""
import pathlib
import sys

HEAD_BEGIN = '<!-- PWA-STORE-HEAD:BEGIN (ms-store/inject_pwa.py 자동 삽입. 손으로 고치지 말 것) -->'
HEAD_END = '<!-- PWA-STORE-HEAD:END -->'
BODY_BEGIN = '<!-- PWA-STORE:BEGIN (MS 스토어 PWA — 서비스 워커 등록, 자동 삽입) -->'
BODY_END = '<!-- PWA-STORE:END -->'

HEAD_BLOCK = f"""{HEAD_BEGIN}
    <link rel="manifest" href="./manifest.webmanifest">
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-title" content="위험물 전문가">
    <link rel="apple-touch-icon" href="./icons/apple-touch-icon-180.png">
    <link rel="icon" type="image/png" sizes="32x32" href="./icons/favicon-32.png">
    <link rel="icon" type="image/png" sizes="192x192" href="./icons/icon-192.png">
    {HEAD_END}"""

BODY_BLOCK = f"""    {BODY_BEGIN}
    <script>
        if ('serviceWorker' in navigator && location.protocol === 'https:') {{
            window.addEventListener('load', function () {{
                navigator.serviceWorker.register('./sw.js').catch(function () {{}});
            }});
        }}
    </script>
    {BODY_END}"""


def inject(html: str) -> str:
    if HEAD_BEGIN not in html:
        assert '</head>' in html, 'head 닫는 태그를 찾지 못했습니다'
        html = html.replace('</head>', HEAD_BLOCK + '\n</head>', 1)
    if BODY_BEGIN not in html:
        assert '</body>' in html, 'body 닫는 태그를 찾지 못했습니다'
        html = html.replace('</body>', BODY_BLOCK + '\n</body>', 1)
    return html


def main() -> int:
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html')
    before = path.read_text(encoding='utf-8')
    after = inject(before)
    if after == before:
        print(f'{path}: 이미 PWA 배선이 있습니다 (변경 없음)')
    else:
        path.write_text(after, encoding='utf-8')
        print(f'{path}: PWA 배선 삽입 완료 (+{len(after) - len(before)} bytes)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
