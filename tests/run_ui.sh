#!/bin/bash
# Temiz bir panel sunucusu başlatır, tarayıcı testini çalıştırır, sunucuyu (yalnızca kendi başlattığını) kapatır.
set -u
cd "$(dirname "$0")/.."
T=/tmp/uitest
if [ -f $T/pid ]; then kill "$(cat $T/pid)" 2>/dev/null; sleep 1; fi
rm -rf $T && mkdir -p $T
DATA_DIR=$T/data SITE_DIR=$T/site PANEL_INSECURE_COOKIES=1 PORT=8765 HOST=127.0.0.1 PUBLIC_URL=https://cizgiyapisistemleri.com \
  python3 panel/serve.py > $T/server.log 2>&1 &
echo $! > $T/pid
for i in $(seq 1 40); do curl -sf http://127.0.0.1:8765/yonetim/saglik >/dev/null && break; sleep 0.5; done
python3 tests/ui_test.py "$@"
RC=$?
kill "$(cat $T/pid)" 2>/dev/null
exit $RC
