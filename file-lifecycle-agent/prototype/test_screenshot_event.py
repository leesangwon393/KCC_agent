import datetime as dt
from screenshot_event import parse

T = dt.date(2026, 11, 16)
assert parse('4:28\n기말고사\n시험 장소: 미래관\n날짜: 12/9 (수)\n시간: 16:30 - 17:45\n* 12/14 (월) 에는 수업 없습니다.', '기말', T)['start'] == '2026-12-09T16:30:00+09:00'
assert parse('면접 일정 12월 3일 오후 2시', '면접', T)['end'] == '2026-12-03T15:00:00+09:00'
assert parse('과제 제출 1/5 23:59 마감', '과제', T)['start'].startswith('2027-01-05T23:59')
assert parse('4:28\n오늘 점심 뭐 먹지 12/9', '채팅', T) is None          # no event word
assert parse('9:41\n시험 공지\n날짜: 12/9 (수)', '시험', T) is None      # status-bar clock is not the event time
assert parse('회의록 정리', '회의', T) is None                           # no date
print('ok')
