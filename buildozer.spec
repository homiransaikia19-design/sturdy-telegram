[app]
title = Global Xiter
package.name = globalxiter
package.domain = org.xiter
source.dir = .
version = 1.0
requirements = python3, kivy, flask, discord.py, aiohttp, pyjnius, certifi, idna, openssl
android.permissions = INTERNET, ACCESS_NETWORK_STATE, WAKE_LOCK
android.wakelock = True
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
