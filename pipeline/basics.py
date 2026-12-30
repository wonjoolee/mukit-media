# -*- coding: utf-8 -*-
"""뮤킷 고정 코너 「소리의 기본」 — 한 회에 개념 하나, 확인 가능한 숫자 하나, 오늘 할 수 있는 것 하나.

  python3 pipeline/basics.py <회차번호> <출력폴더>
  예) python3 pipeline/basics.py 03 queue/2026-12-31/slot3

새 회차를 더하려면 아래 EPISODES 에 항목을 하나 추가한다. 틀(카드 5장·캡션 구조)은
그대로 두고 내용만 채운다. 숫자는 반드시 1차 자료로 확인하고 캡션 끝 「출처:」에 적는다.
다룰 거리(다음 후보): 3대1 마이크 규칙 / 하울링과 이득 구조 / 팬텀 48V /
임피던스와 병렬 연결 / 게인 스테이징 / 잔향 시간 RT60 / EQ 전에 마이크 위치

지침서 1절: 뮤킷은 장비 계정이 아니다. 기본기는 장비를 사지 않고도 소리를 바꾸는 쪽이다.
지침서 4절: 숫자는 1차 자료로 대조하고, 어디서 온 숫자인지 캡션에 적는다.
"""
import json, os, subprocess, sys
sys.path.insert(0, '/home/claude/mukit-media/pipeline')
import paper

ROOT = '/home/claude/mukit-media'


def build(ep, out):
    os.makedirs(out, exist_ok=True)
    d = EPISODES[ep]
    rows = ''.join(f'<div class="row"><b>{a}</b><span class="sans">{b}</span></div>' for a, b in d['rows'])
    cards = f'''<div class="card" id="s1">
  <div class="m sans mast" style="top:70px">MUKIT<i>뮤킷</i></div>
  <div class="m rule" style="top:118px"></div>
  <div class="m sans kicker" style="top:420px">소리의 기본 {ep}</div>
  <div class="m h" style="top:472px">{d['title']}</div>
  <div class="m lede" style="top:{d.get('lede_top', 850)}px">{d['lede']}</div>
  <div class="foot sans"><span>소리의 기본 {ep}</span><span>mukitmag</span></div>
</div>

<div class="card" id="s2">
  <div class="m sans mast" style="top:70px">MUKIT<i>뮤킷</i></div>
  <div class="folio sans" style="top:70px">02 / 05</div>
  <div class="m rule" style="top:118px"></div>
  <div class="m sans kicker" style="top:176px">{d['n_kicker']}</div>
  <div class="m h2" style="top:218px">{d['n_head']}</div>
  <div class="m" style="top:480px">{rows}</div>
  <div class="m rule" style="top:{d.get('n_rule', 830)}px;opacity:.14"></div>
  <div class="m lede" style="top:{d.get('n_note_top', 886)}px">{d['n_note']}</div>
  <div class="foot sans"><span>소리의 기본 {ep}</span><span>{d['n_src']}</span></div>
</div>

<div class="card" id="s3">
  <div class="m sans mast" style="top:70px">MUKIT<i>뮤킷</i></div>
  <div class="folio sans" style="top:70px">03 / 05</div>
  <div class="m rule" style="top:118px"></div>
  <div class="m sans kicker" style="top:176px">{d['w_kicker']}</div>
  <div class="m h2" style="top:218px">{d['w_head']}</div>
  <div class="m lede" style="top:{d.get('w_top', 500)}px;font-size:25px">{d['w_body']}</div>
  <div class="foot sans"><span>소리의 기본 {ep}</span><span>{d['w_src']}</span></div>
</div>

<div class="card" id="s4">
  <div class="m sans mast" style="top:70px">MUKIT<i>뮤킷</i></div>
  <div class="folio sans" style="top:70px">04 / 05</div>
  <div class="m rule" style="top:118px"></div>
  <div class="m sans kicker" style="top:176px">{d['c_kicker']}</div>
  <div class="m h2" style="top:218px">{d['c_head']}</div>
  <div class="m lede" style="top:{d.get('c_top', 480)}px;font-size:25px">{d['c_body']}</div>
  <div class="foot sans"><span>소리의 기본 {ep}</span><span>{d['c_src']}</span></div>
</div>

<div class="card" id="s5">
  <div class="m sans mast" style="top:70px">MUKIT<i>뮤킷</i></div>
  <div class="folio sans" style="top:70px">05 / 05</div>
  <div class="m rule" style="top:118px"></div>
  <div class="m sans kicker" style="top:470px">뮤킷 한 줄</div>
  <div class="m h" style="top:522px;font-size:{d.get('one_size', 60)}px">{d['one_card']}</div>
  <div class="m lede" style="top:{d.get('one_note_top', 980)}px;font-size:23px;opacity:.72">{d['one_note']}</div>
  <div class="foot sans"><span>MUKIT</span><span>mukitmag</span></div>
</div>
'''
    open(os.path.join(out, 'kit.html'), 'w', encoding='utf-8').write(paper.HEAD + '<body>' + cards + '</body>')
    json.dump({"type": "basics", "corner": "소리의 기본", "episode": ep, "hook": "statement",
               "caption": d['caption'], "one_line": d['one_line'],
               "reel_caption": d['one_line'] + " — 소리의 기본 " + ep,
               "tags": [],
               "note": "고정 코너 「소리의 기본」. 숫자는 캡션에 적은 자료에서 확인했다."},
              open(os.path.join(out, 'post.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    subprocess.run(['node', 'pipeline/render.js', os.path.join(out, 'kit.html'), out], check=True, cwd=ROOT)
    subprocess.run(['python3', 'pipeline/to_jpg.py', out], check=True, cwd=ROOT)
    print('완성: 소리의 기본', ep, '→', out)


EPISODES = {
 "03": dict(
  title="옆 마이크는<br>세 배 멀리 둡니다",
  lede="3대1 규칙. 마이크 두 대가 한 소리를 같이 잡을 때 생기는 일입니다.",
  n_kicker="옆 마이크가 같은 소리를 잡을 때",
  n_head="세 배 멀면<br>9.5데시벨 작습니다",
  rows=[("거리 1대1", "같은 크기 · 깊게 파이는 주파수"),
        ("거리 2대1", "6데시벨 차 · 골 -6데시벨"),
        ("거리 3대1", "9.5데시벨 차 · 골 -3.5데시벨"),
        ("거리 4대1", "12데시벨 차 · 골 -2.5데시벨")],
  n_note="두 마이크 신호를 섞으면 늦게 도착한 쪽이 일부 주파수를 지웁니다. 빗살처럼 파인다고 해서 콤 필터라고 합니다. 늦은 소리가 작을수록 골이 얕아집니다.",
  n_src="자유음장 · 무지향 기준 계산",
  w_kicker="규칙은 이렇습니다",
  w_head="음원까지 거리의<br>세 배 이상",
  w_top=500,
  w_body="보컬 마이크가 입에서 <b>20센티미터</b>라면, 옆 기타 마이크는 그 보컬에서 <b>60센티미터</b> 이상 떨어져야 합니다.<br><br>거리가 세 배면 역제곱 법칙으로 9.5데시벨 작게 들어옵니다. 섞었을 때 파이는 골이 3.5데시벨 정도로 얕아져 귀에 잘 띄지 않습니다. 소리의 기본 02의 6데시벨 법칙이 여기서도 쓰입니다.",
  w_src="Lou Burroughs(1974)의 경험칙",
  c_kicker="한 가지 더 — 규칙이 맞지 않는 곳",
  c_head="열린 마이크 수가<br>먼저입니다",
  c_top=520,
  c_body="이 규칙은 무지향 마이크, 반사 없는 공간을 가정한 경험칙입니다. 지향성 마이크면 여유가 생기고, 반사가 많은 방이면 모자랄 수 있습니다. 스테레오 페어처럼 일부러 같이 잡는 마이크에는 쓰지 않습니다.<br><br>그리고 더 큰 문제는 개수입니다. 열린 마이크가 두 배가 될 때마다 하울링 전 여유가 <b>약 3데시벨</b> 줄어듭니다.",
  c_src="NOM = 10 log(열린 마이크 수)",
  one_card="말하지 않는<br>마이크는<br>내려 두십시오.",
  one_size=58,
  one_note="오늘 무대에서 마이크 사이 거리를 한 번 재 보십시오. 음원까지 거리의 세 배가 안 되면 옮기거나, 쓰지 않을 때 내립니다.",
  one_line="말하지 않는 마이크는 내려 두십시오. 옆 마이크는 세 배 멀리",
  caption="""옆 마이크는 세 배 멀리 둡니다 (소리의 기본 03)
3대1 규칙. 마이크 두 대가 한 소리를 같이 잡을 때 생기는 일입니다.

무대에서 보컬 마이크 옆에 기타 마이크가 있으면, 기타 마이크도 보컬을 조금 잡습니다. 이 둘을 섞으면 늦게 도착한 보컬 소리가 일부 주파수를 지웁니다. 빗살처럼 파인다고 해서 콤 필터라고 합니다. 소리가 얇아지고, 사람이 움직일 때마다 음색이 흔들립니다.

규칙은 간단합니다. 옆 마이크는 음원까지 거리의 세 배 이상 떨어뜨립니다. 보컬 마이크가 입에서 20센티미터라면 기타 마이크는 그 보컬에서 60센티미터 이상입니다. 거리가 세 배면 역제곱 법칙으로 9.5데시벨 작게 들어오고, 섞었을 때 파이는 골이 3.5데시벨 정도로 얕아집니다. 거리가 같으면 특정 주파수가 거의 지워지고, 두 배면 골이 6데시벨입니다.

다만 이것은 무지향 마이크와 반사 없는 공간을 가정한 경험칙입니다. 지향성 마이크면 여유가 생기고, 반사가 많은 방이면 모자랄 수 있습니다. 스테레오 페어처럼 일부러 같이 잡는 마이크에는 쓰지 않습니다.

거리보다 먼저 볼 것도 있습니다. 열린 마이크가 두 배가 될 때마다 하울링 전 여유가 약 3데시벨 줄어듭니다. 회의실과 교회에서 자동 믹서가 쓰이는 이유입니다. 말하지 않는 마이크는 내려 두는 것이 가장 싼 해결입니다.

출처: 3대1 규칙은 Lou Burroughs의 『Microphones: Design and Application』(1974)에서 알려진 경험칙입니다. 데시벨 수치는 자유음장·무지향 마이크·같은 게인을 가정해 뮤킷이 계산한 값(20 log 거리비, 골 20 log(1 − 1/거리비))이며, 열린 마이크 수에 따른 이득 감소는 10 log(NOM) 식 기준입니다. 실제 무대는 마이크 지향성과 반사 때문에 다릅니다.

#소리의기본 #음향 #마이크 #콤필터 #라이브사운드"""),
 "02": dict(
  title="거리가 2배면<br>6데시벨입니다",
  lede="라인어레이만 다릅니다. 그런데 그것도 어느 지점까지만 다릅니다.",
  n_kicker="거리가 2배가 될 때",
  n_head="점음원 6데시벨<br>선음원 3데시벨",
  rows=[("점음원 · 1m → 2m", "-6데시벨"),
        ("점음원 · 10m → 20m", "-6데시벨"),
        ("선음원 · 거리 2배", "-3데시벨"),
        ("라인어레이 · 전이 거리 뒤", "다시 -6데시벨")],
  n_note="점음원은 소리가 구면으로 퍼져 거리 제곱에 반비례합니다. 선음원은 원통으로 퍼져 거리에 반비례합니다. 라인어레이가 팔리는 이유가 이 3데시벨입니다.",
  n_src="자유음장 기준",
  w_kicker="그런데 어디까지",
  w_head="길이와 주파수가<br>정해 줍니다",
  w_top=480,
  w_body="라인어레이가 3데시벨로 떨어지는 구간을 근거리장이라고 합니다. 그 끝은 <b>D = A² ÷ 파장</b>으로 구합니다. A는 어레이의 가장 긴 치수입니다.<br><br>길이 2미터 어레이라면 500Hz에서 5.8미터, 1kHz에서 11.6미터, 2kHz에서 23.3미터까지입니다. 그 뒤로는 평범한 점음원처럼 6데시벨씩 떨어집니다.",
  w_src="Q-SYS 백서 · AES 논문",
  c_kicker="현장에서 뜻하는 것",
  c_head="짧은 어레이는<br>금방 점음원이<br>됩니다",
  c_top=520,
  c_body="길이 1미터짜리 어레이는 1kHz에서 근거리장이 3미터도 안 됩니다. 객석 대부분이 이미 원거리장입니다.<br><br>뒤쪽이 작게 들린다고 어레이를 더 밀어도 앞자리만 커집니다. 어레이를 길게 하거나, 보조 스피커를 뒤에 두고 늦추는 쪽이 맞습니다.",
  c_src="소리의 기본 01 참고",
  one_card="라인어레이가<br>거리를 이기는 건<br>어느 지점까지입니다.",
  one_size=56,
  one_note="어레이 길이를 재고 제곱한 뒤 파장으로 나눠 보십시오. 그 거리까지가 3데시벨 구간입니다.",
  one_line="라인어레이가 거리를 이기는 건 어느 지점까지입니다",
  caption="""거리가 2배면 6데시벨입니다 (소리의 기본 02)
라인어레이만 다릅니다. 그런데 그것도 어느 지점까지만 다릅니다.

소리가 한 점에서 구면으로 퍼지면 거리의 제곱에 반비례해 줄어듭니다. 거리가 2배가 될 때마다 6데시벨입니다. 1미터에서 2미터, 10미터에서 20미터, 어디서 재든 같은 6데시벨입니다.

선음원은 다릅니다. 소리가 원통으로 퍼져 거리에 반비례하므로 거리가 2배가 될 때 3데시벨만 줄어듭니다. 라인어레이가 팔리는 이유가 이 3데시벨입니다. 점음원이 잃는 양의 절반만 잃습니다.

다만 끝까지 그렇지는 않습니다. 3데시벨로 떨어지는 구간을 근거리장이라 하고, 그 끝은 어레이의 가장 긴 치수를 제곱해 파장으로 나눈 값입니다. 길이 2미터 어레이라면 500Hz에서 5.8미터, 1kHz에서 11.6미터, 2kHz에서 23.3미터까지입니다. 그 뒤로는 평범한 점음원처럼 6데시벨씩 떨어집니다.

여기서 현장 판단이 하나 나옵니다. 길이 1미터짜리 짧은 어레이는 1kHz에서 근거리장이 3미터도 안 됩니다. 객석 대부분이 이미 원거리장이라는 뜻입니다. 뒤쪽이 작게 들린다고 그 어레이를 더 밀어 봐야 앞자리만 커집니다. 어레이를 길게 하거나, 보조 스피커를 뒤에 두고 늦추는 쪽이 맞습니다. 늦추는 양은 지난 회에서 다뤘습니다. 미터에 3을 곱하면 밀리초입니다.

출처: 점음원 6데시벨·선음원 3데시벨은 자유음장 기준 표준값, 근거리장 전이 거리 D = A²/λ 와 2미터 어레이의 수치(500Hz 5.8m, 1kHz 11.6m, 2kHz 23.3m)는 Q-SYS 백서 기준입니다. 실제 현장은 반사와 공기 흡음 때문에 계산과 다릅니다.

#소리의기본 #음향 #라인어레이 #역제곱법칙 #라이브사운드"""),
 "01": dict(
  title="1미터는<br>3밀리초입니다",
  lede="현장에서 가장 자주 쓰는 숫자 하나. 거리를 재면 지연이 나옵니다.",
  n_kicker="공기 중 음속",
  n_head="20도에서<br>초속 343미터",
  rows=[("1미터", "약 2.9밀리초"),
        ("10미터", "약 29밀리초"),
        ("근사식", "331.5 + 0.6 × 섭씨온도"),
        ("영상 5도(겨울 체육관)", "초속 334.5미터 · 1미터 3.0밀리초")],
  n_note="온도가 1도 오르면 음속은 약 0.6m/s 빨라집니다. 여름 야외와 겨울 실내는 같은 거리라도 지연이 다릅니다.",
  n_src="공기 중·건조 기준",
  w_kicker="그래서 무엇이 달라지나",
  w_head="뒤쪽 스피커는<br>늦춰야 맞습니다",
  w_body="메인에서 20미터 뒤에 보조 스피커를 달면, 메인 소리는 그 자리에 <b>약 58밀리초</b> 뒤에 도착합니다. 보조 스피커를 그만큼 늦춰야 두 소리가 같은 시간에 도착합니다.<br><br>늦추지 않으면 보조 스피커가 먼저 울리고, 말이 두 번 들립니다. 음량을 줄여도 해결되지 않습니다. 시간 문제이기 때문입니다.",
  w_src="딜레이 타워·보조 스피커",
  c_kicker="한 가지 더 — 선행음 효과",
  c_head="먼저 도착한 쪽에서<br>소리가 납니다",
  c_body="같은 소리가 두 곳에서 날 때, 사람은 <b>먼저 도착한 쪽</b>을 소리의 출처로 듣습니다. 뒤 소리가 2밀리초에서 약 50밀리초 사이에 도착하면 둘을 하나로 듣습니다. 범위는 신호에 따라 달라서, 클릭음은 1~5밀리초, 말소리는 40~50밀리초, 음악은 100밀리초 가까이까지 버팁니다.<br><br>다만 뒤 소리가 앞 소리보다 <b>15데시벨 이상</b> 크면 이 효과는 깨집니다.",
  c_src="Wallach 1949 · Haas",
  one_card="줄자가<br>측정기보다<br>먼저입니다.",
  one_note="오늘 현장에서 보조 스피커까지 거리를 재 보십시오. 미터에 3을 곱하면 넣어야 할 밀리초가 나옵니다.",
  one_line="줄자가 측정기보다 먼저입니다. 미터에 3을 곱하면 밀리초가 나옵니다",
  caption="""1미터는 3밀리초입니다 (소리의 기본 01)
현장에서 가장 자주 쓰는 숫자 하나. 거리를 재면 지연이 나옵니다.

20도 공기 중에서 소리는 초속 343미터로 갑니다. 1미터에 약 2.9밀리초, 10미터면 약 29밀리초입니다. 온도에 따라 달라지고, 근사식은 331.5에 섭씨온도의 0.6배를 더하는 것입니다. 영상 5도인 겨울 체육관이면 초속 334.5미터, 1미터에 3.0밀리초가 됩니다.

이 숫자가 필요한 자리는 분명합니다. 메인에서 20미터 뒤에 보조 스피커를 달면 메인 소리는 그 자리에 약 58밀리초 뒤에 도착합니다. 보조 스피커를 그만큼 늦춰야 두 소리가 같은 시간에 도착합니다. 늦추지 않으면 보조 스피커가 먼저 울리고 말이 두 번 들립니다. 음량을 줄여도 해결되지 않습니다. 시간 문제이기 때문입니다.

왜 굳이 맞추느냐면, 사람은 같은 소리가 두 곳에서 날 때 먼저 도착한 쪽을 출처로 듣기 때문입니다. 선행음 효과라고 합니다. 뒤 소리가 2밀리초에서 약 50밀리초 사이에 도착하면 둘을 하나로 듣습니다. 범위는 신호에 따라 다릅니다. 클릭음은 1~5밀리초, 말소리는 40~50밀리초, 음악은 100밀리초 가까이까지 버팁니다. 다만 뒤 소리가 앞 소리보다 15데시벨 이상 크면 이 효과는 깨집니다.

정리하면 이렇습니다. 보조 스피커를 메인보다 늦추고, 너무 크게 올리지 않습니다. 그러면 소리는 무대에서 나는 것으로 들립니다.

출처: 음속 수치는 공기 중 건조 기준 표준값(20도 343m/s, 근사식 331.5+0.6×℃), 선행음 효과 범위는 Wallach 등(1949)과 이후 심리음향 문헌 기준입니다. 현장 수치는 온도·습도에 따라 달라집니다.

#소리의기본 #음향 #라이브사운드 #딜레이 #선행음효과"""),
}

if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
