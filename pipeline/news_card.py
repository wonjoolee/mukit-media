#!/usr/bin/env python3
"""뮤킷 뉴스 한 장 카드(kit.html) · 스토리(story.html).

  python3 pipeline/news_card.py <출력폴더> [YYYY-MM-DD] [--story]

디자인은 pipeline/assets/example_kit001.html 의 뮤킷 체계를 따른다.
종이 #F2EFE8 · 먹 #151515 · 주황 #D9481F · 회색 #8B877F · 숫자와 라벨은 DejaVu Sans Mono.
"""
import json, sys
from datetime import date

WD = ['월', '화', '수', '목', '금', '토', '일']

def main(outdir, d0, story=False):
    lines = json.load(open('data/latest/news_lines.json'))['lines'][:11]
    if story:
        CW, CH, TOP, BOT = 1080, 1920, 600, 1640
        fs = 38 if len(lines) <= 9 else 34
    else:
        CW, CH, TOP, BOT = 1080, 1350, 400, 1236
        fs = 34 if len(lines) <= 8 else (31 if len(lines) <= 9 else 28)
    rows = []
    for k, l in enumerate(lines, 1):
        t = l.replace('<b>', '<u>').replace('</b>', '</u>')
        rows.append(f'<div class="nr"><span class="no mono">{k:02d}</span><span>{t}</span></div>')
    y = (lambda a, b: a if not story else b)
    doc = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><style>
:root{{--paper:#F2EFE8;--ink:#151515;--acc:#D9481F;--mute:#8B877F}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#ccc;font-family:'Noto Sans CJK KR','Noto Sans CJK JP','Noto Color Emoji',sans-serif;padding:40px;width:1160px}}
.card{{width:{CW}px;height:{CH}px;position:relative;overflow:hidden;background:var(--paper);color:var(--ink)}}
.mono{{font-family:'DejaVu Sans Mono',monospace}}
.mast{{position:absolute;left:64px;top:{y(56, 220)}px;font-weight:900;font-size:44px;letter-spacing:6px}}
.mast small{{font-weight:500;font-size:26px;letter-spacing:2px;margin-left:14px}}
.kit{{position:absolute;right:64px;top:{y(70, 234)}px;font-size:26px;letter-spacing:3px}}
.rule{{position:absolute;left:64px;right:64px;height:3px;background:var(--ink)}}
.kick{{position:absolute;left:64px;font-size:24px;letter-spacing:4px;color:var(--acc);font-weight:700}}
.head{{position:absolute;left:64px;font-weight:900;letter-spacing:-2px;line-height:1.1;font-size:78px}}
.head em{{font-style:normal;font-size:46px;font-weight:800;letter-spacing:-1px;margin-left:12px}}
.list{{position:absolute;left:64px;right:60px;top:{TOP}px;bottom:{CH - BOT}px;display:flex;flex-direction:column;justify-content:space-between}}
.nr{{display:flex;align-items:flex-start;gap:4px;font-weight:700;line-height:1.36;letter-spacing:-1px;font-size:{fs}px;word-break:keep-all}}
.no{{flex:0 0 58px;font-size:.72em;font-weight:700;letter-spacing:1px;color:var(--acc);padding-top:.3em}}
u{{text-decoration:none;font-weight:900;color:var(--acc)}}
.foot{{position:absolute;left:64px;right:64px;bottom:{y(46, 200)}px;display:flex;justify-content:space-between;
      font-size:22px;letter-spacing:3px;color:var(--mute);border-top:2px solid var(--ink);padding-top:16px}}
</style></head><body>
<div class="card" id="s1">
  <div class="mast">MU<span style="color:var(--acc)">KIT</span><small>뮤킷</small></div>
  <div class="kit mono">NEWS</div>
  <div class="rule" style="top:{y(134, 300)}px"></div>
  <div class="kick" style="top:{y(176, 344)}px">프로오디오 · MI · 악기 — 국내외 업계 소식</div>
  <div class="head" style="top:{y(218, 386)}px">{d0.month}월 {d0.day}일<em>{WD[d0.weekday()]}요일</em></div>
  <div class="rule" style="top:{y(352, 516)}px;height:2px"></div>
  <div class="list">{''.join(rows)}</div>
  <div class="foot mono"><span>MUKIT · NEWS</span><span>매일 아침 8시 · @MUKITMAG</span></div>
</div>
</body></html>'''
    name = 'story.html' if story else 'kit.html'
    open(f'{outdir}/{name}', 'w', encoding='utf-8').write(doc)
    print('ok', len(lines), 'lines, font', fs, '(story)' if story else '')

def photo_card(outdir, d0, img, line, credit, no, total, cover=False):
    """보도사진 카드 — 사진은 자르지 않고(contain) 위에 글자를 얹지 않는다. 사진 아래에 소식 한 줄과 크레딧."""
    import os, html as H
    t = line.replace('<b>', '<u>').replace('</b>', '</u>')
    top = (f'<div class="kick" style="top:1000px">뮤킷 뉴스 · {d0.month}월 {d0.day}일 {WD[d0.weekday()]}요일 · 오늘 소식 {total}개</div>'
           if cover else f'<div class="kick" style="top:1000px">NEWS {no:02d} / {total:02d}</div>')
    doc = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
:root{{--paper:#F2EFE8;--ink:#151515;--acc:#D9481F;--mute:#8B877F}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#ccc;font-family:'Noto Sans CJK KR','Noto Sans CJK JP','Noto Color Emoji',sans-serif;padding:40px;width:1160px}}
.card{{width:1080px;height:1350px;position:relative;overflow:hidden;background:var(--ink);color:var(--paper)}}
.mono{{font-family:'DejaVu Sans Mono',monospace}}
.mast{{position:absolute;left:64px;top:56px;font-weight:900;font-size:44px;letter-spacing:6px}}
.mast small{{font-weight:500;font-size:26px;letter-spacing:2px;margin-left:14px}}
.kit{{position:absolute;right:64px;top:70px;font-size:26px;letter-spacing:3px}}
.rule{{position:absolute;left:64px;right:64px;top:134px;height:3px;background:var(--paper)}}
.ph{{position:absolute;left:0;right:0;top:160px;height:760px;background:#0b0b0b;display:flex;align-items:center;justify-content:center}}
.ph img{{max-width:100%;max-height:100%;object-fit:contain}}
.cr{{position:absolute;left:64px;right:64px;top:940px;font-size:20px;letter-spacing:2px;color:#9A958C}}
.kick{{position:absolute;left:64px;font-size:24px;letter-spacing:4px;color:var(--acc);font-weight:700}}
.line{{position:absolute;left:64px;right:64px;top:1050px;font-size:{50 if cover else 46}px;font-weight:900;line-height:1.3;letter-spacing:-1px;word-break:keep-all}}
u{{text-decoration:none;color:var(--acc)}}
.foot{{position:absolute;left:64px;right:64px;bottom:46px;display:flex;justify-content:space-between;font-size:22px;letter-spacing:3px;color:#9A958C}}
</style></head><body><div class="card" id="s1">
<div class="mast">MU<span style="color:var(--acc)">KIT</span><small>뮤킷</small></div><div class="kit mono">NEWS</div><div class="rule"></div>
<div class="ph"><img src="file://{os.path.abspath(img)}"></div>
<div class="cr mono">{H.escape(credit or '')}</div>{top}<div class="line">{t}</div>
<div class="foot mono"><span>MUKIT · NEWS</span><span>{'넘겨서 소식 ' + str(total) + '개 보기 →' if cover else '@MUKITMAG'}</span></div>
</div></body></html>'''
    name = f'{outdir}/photo{no:02d}.html'
    open(name, 'w', encoding='utf-8').write(doc)
    return name


if __name__ == '__main__':
    d0 = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2][:2] == '20' else date.today()
    main(sys.argv[1], d0, story='--story' in sys.argv)
