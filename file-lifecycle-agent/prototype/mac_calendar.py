"""macOS Calendar tools. Build once with calendar/build.sh; no API key required.
Uses the app bundle so calendar permissions belong to KCC Calendar Bridge.
Call preview_event first, then create_event only after user approval.
"""
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

# KCC_CALENDAR_APP: reuse an already-authorized build (a rebuild re-signs it and macOS asks for Calendar access again).
APP = Path(os.environ.get('KCC_CALENDAR_APP') or Path(__file__).resolve().parent / 'bin/KCCCalendarBridge.app')


def call(command, payload=None, event_id=None):
    if not APP.is_dir():
        raise RuntimeError('Build calendar/calendar bridge first: prototype/calendar/build.sh')
    with tempfile.TemporaryDirectory(prefix='kcc-calendar-') as tmp:
        out = Path(tmp) / 'result.json'
        args = [command]
        if event_id is not None:
            args += [event_id, '--confirmed']
        args += ['--output', str(out)]
        if payload is not None:
            src = Path(tmp) / 'event.json'
            src.write_text(json.dumps(payload, ensure_ascii=False))
            args += ['--input', str(src)]
        subprocess.run(['open', '-n', str(APP), '--args', *args],
                       check=True, capture_output=True, text=True, timeout=135)
        deadline = time.monotonic() + 130
        while not out.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        if not out.exists():
            raise RuntimeError('Calendar helper did not return within 130 seconds')
        result = json.loads(out.read_text())
        if result.get('status') == 'error':
            raise ValueError(result['error'])
        return result


def preview_event(event):
    return call('preview', event)


def create_event(event, *, confirmed=False):
    if not confirmed:
        raise ValueError('User confirmation required before calendar registration')
    return call('create', {**event, 'confirmed': True})


def delete_event(event_id, *, confirmed=False):
    if not confirmed:
        raise ValueError('User confirmation required before calendar removal')
    return call('delete', event_id=event_id)


if __name__ == '__main__':
    import sys
    command = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if command not in {'status', 'authorize', 'calendars', 'smoke'}:
        raise SystemExit('usage: python mac_calendar.py status|authorize|calendars|smoke')
    print(json.dumps(call(command), ensure_ascii=False))
