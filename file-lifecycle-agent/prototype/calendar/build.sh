#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p ../bin
swiftc -O bridge.swift -o ../bin/kcc-calendar -Xlinker -sectcreate -Xlinker __TEXT -Xlinker __info_plist -Xlinker Info.plist

APP=../bin/KCCCalendarBridge.app
mkdir -p "$APP/Contents/MacOS"
cp Info.plist "$APP/Contents/Info.plist"
cp ../bin/kcc-calendar "$APP/Contents/MacOS/kcc-calendar"
codesign --force --sign - "$APP"
