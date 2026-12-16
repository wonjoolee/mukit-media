# -*- coding: utf-8 -*-
"""종이 편집 스타일 — 뮤킷판 (2026-12-16).

지침서 5절: 뮤킷은 어두운 톤을 서명으로 한다.
산킷의 종이색 판을 먹색 바탕으로 뒤집고, 나머지(명조 제목, 1px 실선,
강조색 하나, 넓은 여백, tabular-nums)는 같게 둔다.
"""
INK = '#121311'      # 바탕
PAPER = '#EFEDE6'    # 글자
ACCENT = '#C8922F'

HEAD = """<!doctype html><meta charset="utf-8"><style>
@page{margin:0}
*{margin:0;padding:0;box-sizing:border-box}
body{background:#777}
.card{position:relative;width:1080px;height:1350px;overflow:hidden;
  background:%(ink)s;color:%(paper)s;
  font-family:'Noto Serif CJK KR','NanumMyeongjo','Noto Serif CJK JP',serif}
.sans{font-family:'Noto Sans CJK KR','Noto Sans CJK JP',sans-serif}
.m{position:absolute;left:84px;right:84px}
.rule{height:1px;background:%(paper)s;opacity:.28}
.mast{font-size:19px;letter-spacing:7px;font-weight:700}
.mast i{font-style:normal;opacity:.45;letter-spacing:2px;margin-left:10px;font-size:15px}
.folio{position:absolute;right:84px;font-size:16px;letter-spacing:3px;opacity:.5}
.kicker{font-size:17px;letter-spacing:4px;color:%(accent)s;font-weight:700}
.h{font-size:72px;line-height:1.26;font-weight:600;letter-spacing:-1px}
.h2{font-size:62px;line-height:1.28;font-weight:600;letter-spacing:-1px}
.lede{font-size:25px;line-height:1.74;opacity:.84}
.cap{font-size:15px;letter-spacing:1px;opacity:.5}
.row{display:flex;justify-content:space-between;align-items:baseline;
  padding:19px 0;border-bottom:1px solid rgba(239,237,230,.18);font-size:27px}
.row b{font-weight:500}
.row span{font-size:24px;font-variant-numeric:tabular-nums;opacity:.72;text-align:right;max-width:560px}
.foot{position:absolute;left:84px;right:84px;bottom:64px;display:flex;
  justify-content:space-between;font-size:15px;letter-spacing:2px;opacity:.45}
</style>
""" % {'ink': INK, 'paper': PAPER, 'accent': ACCENT}
