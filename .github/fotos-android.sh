#!/usr/bin/env bash
# TEMPORÁRIO: instala o APK de release no emulador e fotografa as telas.
set -eux
P=com.cyberalerta.guardian
mkdir -p fotos
foto() { sleep 2; adb exec-out screencap -p > "fotos/$1.png"; }
enviar() { adb shell "am start -W -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT '$1' -n $P/.MainActivity"; }

adb install -r apps/android/app/build/outputs/apk/release/app-release.apk
adb shell am start -W -n $P/.MainActivity
foto 1-inicio
enviar 'Mãe, troquei de número. Preciso fazer um Pix urgente e não liga agora.'
foto 2-golpe
adb shell input swipe 540 1800 540 500 300
foto 3-golpe-fim
enviar 'Você ganhou um prêmio! Resgate aqui: bit.ly/xz9-premio'
foto 4-desconfie
adb shell cmd uimode night yes
enviar 'Oi, chego em casa umas 19h. Beijo!'
foto 5-comum-escuro
adb shell input keyevent BACK
foto 6-inicio-escuro
adb logcat -d -s AndroidRuntime:E > fotos/erros.txt
