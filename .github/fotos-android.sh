#!/usr/bin/env bash
# TEMPORÁRIO: instala o APK de release no emulador, usa como uma pessoa usaria e fotografa.
set -ux
P=com.cyberalerta.guardian
L=$P/$P.watch.WhatsAppListener
mkdir -p fotos
foto() { sleep 2; adb exec-out screencap -p > "fotos/$1.png"; }
tocar() {
  adb shell uiautomator dump /sdcard/t.xml >/dev/null
  adb exec-out cat /sdcard/t.xml > /tmp/t.xml
  adb shell input tap $(python3 - "$1" <<'PY'
import re, sys
x = open('/tmp/t.xml', encoding='utf8').read()
m = re.search(r'text="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(sys.argv[1]), x)
a, b, c, d = map(int, m.groups())
print((a + c) // 2, (b + d) // 2)
PY
)
}

adb install -r apps/android/app/build/outputs/apk/release/app-release.apk
adb shell am start -W -n $P/.MainActivity
foto 1-desligado
tocar Ativar || true
foto 2-permissao
adb exec-out cat /sdcard/t.xml > fotos/t.xml || true
adb shell input keyevent BACK
sleep 1
adb shell pm grant $P android.permission.POST_NOTIFICATIONS
foto 3-chave-do-android
adb shell cmd notification allow_listener $L
adb shell am start -W -n $P/.MainActivity
adb shell input keyevent BACK
adb shell am start -W -n $P/.MainActivity
foto 4-ligado
tocar "Testar agora"
cp /tmp/t.xml fotos/t2.xml
sleep 1
adb exec-out screencap -p > fotos/5-aviso-chegando.png
sleep 6
foto 6-lista
adb shell input keyevent HOME
adb shell cmd statusbar expand-notifications
foto 7-notificacao
adb shell cmd statusbar collapse
adb shell cmd uimode night yes
adb shell am start -W -n $P/.MainActivity
foto 8-ligado-escuro
adb logcat -d -s AndroidRuntime:E > fotos/erros.txt
