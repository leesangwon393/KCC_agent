"""Screenshot OCR text -> one calendar event, or None.
Only fires when the text has an event word, a date and a time, so ordinary screenshots (chats, status-bar clocks) are skipped.
usage: python screenshot_event.py IMAGE [--create]   (prints the parsed event; --create registers it)"""
import datetime as dt
import re
import uuid

KST = dt.timezone(dt.timedelta(hours=9))
EVENT_WORDS = re.compile(r'시험|고사|퀴즈|마감|제출|일정|회의|미팅|면접|발표|세미나|행사|설명회|접수|모집|예약|약속|deadline|exam|meeting|interview', re.I)
DATE = re.compile(r'(?:(20\d\d)\s*[./-]\s*)?(\d{1,2})\s*[./]\s*(\d{1,2})(?!\d)|(?:(20\d\d)\s*년\s*)?(\d{1,2})\s*월\s*(\d{1,2})\s*일')
TIME = r'(오전|오후|AM|PM)?\s*(\d{1,2})(?::(\d{2})|\s*시(?:\s*(\d{1,2})\s*분)?)'
RANGE = re.compile(TIME + r'\s*[-~–—]\s*' + TIME, re.I)
SINGLE = re.compile(TIME, re.I)
DATE_LINE = re.compile(r'날짜|일시|일자|기간|마감|date', re.I)
TIME_LINE = re.compile(r'시간|시각|일시|time', re.I)
PLACE = re.compile(r'(?:장소|위치|강의실|place|location)\s*[:：]\s*(.+)', re.I)


def _hour(ampm, h, m, m2):
    h, m = int(h), int(m or m2 or 0)
    if ampm and ampm.upper() in ('오후', 'PM') and h < 12: h += 12
    if ampm and ampm.upper() in ('오전', 'AM') and h == 12: h = 0
    return (h, m) if h < 24 and m < 60 else None


def _date(m, today):
    y, mo, d = (m.group(1), m.group(2), m.group(3)) if m.group(2) else (m.group(4), m.group(5), m.group(6))
    try:
        if y: return dt.date(int(y), int(mo), int(d))
        day = dt.date(today.year, int(mo), int(d))
        return day if day >= today - dt.timedelta(days=30) else day.replace(year=today.year + 1)  # "1/5" seen in December is next year
    except ValueError:
        return None


def parse(text, title, today=None):
    today = today or dt.date.today()
    if not EVENT_WORDS.search(text + ' ' + title): return None
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    dated = [(i, m) for i, l in enumerate(lines) for m in DATE.finditer(l) if not re.match(r'\d{1,2}:\d', l[m.start():])]
    if not dated: return None
    i, m = next(((i, m) for i, m in dated if DATE_LINE.search(lines[i])), dated[0])  # a "날짜:" line beats any other date
    day = _date(m, today)
    if not day: return None
    # The time must sit near the date (same line, or a "시간:" line within 3 lines): a status-bar clock never qualifies.
    near = [lines[i][m.end():]] + [l for l in lines[i + 1:i + 4] if TIME_LINE.search(l)]
    start = end = None
    for l in near:
        r = RANGE.search(l)
        if r:
            start, end = _hour(*r.groups()[:4]), _hour(*r.groups()[4:])
            if end and start and end <= start and not r.group(5) and end[0] + 12 < 24: end = (end[0] + 12, end[1])  # "11:00-1:00"
            break
        s = SINGLE.search(l)
        if s and (s.group(3) or '시' in s.group(0)):
            start, end = _hour(*s.groups()), 'hour'
            break
    if not start or not end: return None
    s = dt.datetime.combine(day, dt.time(*start), KST)
    e = s + dt.timedelta(hours=1) if end == 'hour' else dt.datetime.combine(day, dt.time(*end), KST)  # no end given: one hour
    if e <= s: return None
    place = next((p.group(1).strip() for l in lines if (p := PLACE.search(l))), None)
    event = {'title': title, 'start': s.isoformat(), 'end': e.isoformat(),
             # Same title + start -> same key, so a re-taken screenshot is a duplicate, not a second event.
             'source_key': str(uuid.uuid5(uuid.NAMESPACE_URL, f'kcc-screenshot:{title}:{s.isoformat()}')),
             'notes': 'MOA: 스크린샷에서 자동 등록'}
    if place: event['location'] = place
    return event


if __name__ == '__main__':
    import json, sys
    from pathlib import Path
    from agent_v5 import content
    p = Path(sys.argv[1]); ev = parse(content(p), p.stem)
    print(json.dumps(ev, ensure_ascii=False, indent=1))
    if ev and '--create' in sys.argv:
        import mac_calendar
        print(mac_calendar.create_event(ev, confirmed=True))
