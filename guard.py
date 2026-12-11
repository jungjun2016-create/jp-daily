#!/usr/bin/env python3
"""중복 실행 판정 → GITHUB_OUTPUT 에 skip=true/false.

가장 최근에 '마감된' 도쿄 세션을 이미 정상 빌드했으면 건너뛴다. (외부 트리거 + 예비 cron 이 겹쳐도 한 번만 돈다)
공휴일처럼 새 세션이 없는 날은, 그날 15:45 JST 이후 한 번 빌드했으면 건너뛴다.
직전 빌드가 '부분 실패(degraded)'였거나 장중 스냅샷이었으면 다시 돈다. FORCE=true 면 항상 돈다.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
force = os.environ.get('FORCE') == 'true'
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'state.json')
st = {}
if os.path.exists(path):
    try:
        st = json.load(open(path, encoding='utf-8'))
    except Exception:
        st = {}

now = datetime.now(JST)
d = now.date()
if not (now.weekday() < 5 and (now.hour, now.minute) >= (15, 45)):
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
expected = d.isoformat()
ready = datetime(d.year, d.month, d.day, 15, 45, tzinfo=JST)

skip, why = False, '첫 빌드'
if force:
    why = '강제 실행'
elif st.get('built'):
    built = datetime.fromisoformat(st['built'])
    if st.get('degraded'):
        why = f"직전 빌드({st['built']})가 부분 실패 → 재시도"
    elif st.get('intraday'):
        why = '직전 빌드가 장중 스냅샷 → 재빌드'
    elif (st.get('session') or '') >= expected:
        skip, why = True, f"세션 {st.get('session')} 이미 갱신됨 ({st['built']})"
    elif built >= ready:
        skip, why = True, f"{expected} 마감 이후 이미 빌드함 — 휴장일로 보임 ({st['built']})"
    else:
        why = f"마지막 갱신 {st['built']} (세션 {st.get('session')}) → {expected} 세션 필요"
print(f'[guard] {why} → skip={skip}', file=sys.stderr)
print('skip=' + ('true' if skip else 'false'))
