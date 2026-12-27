#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""해볼락 인사(hr.haebollag.com) PWA 아이콘 7종을 Pillow로 직접 렌더링 (외부 API 없음).

앱 헤더 로고(인라인 SVG: 청록 그라데이션 사각형 + 두 사람 실루엣)와 같은 그림을
4096 그리드에서 4배 슈퍼샘플링해 그린다.

출력:
  icon-192.png           192×192  라운드(RGBA, 반지름 25%) PWA 'any'
  icon-512.png           512×512  라운드(RGBA) PWA 'any'
  icon-maskable-512.png  512×512  청록 풀블리드 + 내용 80% (사방 세이프 존)
  apple-touch-icon.png   180×180  불투명 풀블리드(RGB)
  favicon-32.png         32×32    라운드
  favicon-16.png         16×16    라운드
  favicon.ico            16/32/48 멀티사이즈 ICO
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))

TEAL = (47, 125, 135)       # #2f7d87 — --accent
TEAL_2 = (75, 152, 161)     # #4b98a1 — --accent-2 (위쪽 밝은 결)
CREAM = (246, 251, 251)     # #f6fbfb — 앞 사람
MINT = (191, 227, 230)      # #bfe3e6 — 뒤 사람


def _rounded(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


def _thick_arc(d, cx, cy, rx, ry, start_deg, end_deg, width, fill, caps=True):
    """타원 호(위쪽 반원 등)를 두께 있게 그리고 양 끝을 둥글게 마감.
    Pillow의 arc(width=)는 바깥 타원에서 안쪽으로 두께를 그리므로, 중심선이 (rx, ry)가 되도록
    바깥 반지름을 width/2 만큼 키워서 그린다."""
    h = width / 2.0
    d.arc([cx - rx - h, cy - ry - h, cx + rx + h, cy + ry + h], start=start_deg, end=end_deg, fill=fill, width=width)
    if caps:
        for a in (start_deg, end_deg):
            ar = math.radians(a)
            px = cx + rx * math.cos(ar)
            py = cy + ry * math.sin(ar)
            d.ellipse([px - h, py - h, px + h, py + h], fill=fill)


def render(size, maskable=False, opaque=False):
    """size×size RGBA(또는 RGB) 아이콘."""
    S = 4096
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if maskable or opaque:
        d.rectangle([0, 0, S - 1, S - 1], fill=TEAL)
    else:
        _rounded(d, [0, 0, S - 1, S - 1], int(S * 0.25), TEAL)

    k = 0.80 if maskable else 1.0

    def X(v):
        return (24 + (v - 24) * k) * S / 48.0

    # 뒤 사람 (오른쪽, 민트) — 어깨는 앞 사람 뒤에서 위쪽으로 살짝 올라온 부분만
    cx2, cy2, r2 = X(34), X(19), 4.5 * S / 48.0 * k
    d.ellipse([cx2 - r2, cy2 - r2, cx2 + r2, cy2 + r2], fill=MINT)
    _thick_arc(d, X(33.5), X(36.5), 8.0 * S / 48.0 * k, 8.5 * S / 48.0 * k, 250, 345, int(3.0 * S / 48.0 * k), MINT)

    # 앞 사람 (왼쪽, 크림)
    cx1, cy1, r1 = X(18), X(17), 6.0 * S / 48.0 * k
    d.ellipse([cx1 - r1, cy1 - r1, cx1 + r1, cy1 + r1], fill=CREAM)
    _thick_arc(d, X(18), X(35), 11.0 * S / 48.0 * k, 10.0 * S / 48.0 * k, 180, 360, int(3.4 * S / 48.0 * k), CREAM)

    out = img.resize((size, size), Image.LANCZOS)
    return out


def main():
    out = ROOT
    render(192).save(os.path.join(out, "icon-192.png"))
    render(512).save(os.path.join(out, "icon-512.png"))
    render(512, maskable=True).save(os.path.join(out, "icon-maskable-512.png"))
    render(180, opaque=True).convert("RGB").save(os.path.join(out, "apple-touch-icon.png"))
    f32 = render(32)
    f16 = render(16)
    f48 = render(48)
    f32.save(os.path.join(out, "favicon-32.png"))
    f16.save(os.path.join(out, "favicon-16.png"))
    f48.save(os.path.join(out, "favicon.ico"), format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print("hr icons done")


if __name__ == "__main__":
    main()
