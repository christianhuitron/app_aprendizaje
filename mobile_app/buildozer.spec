[app]

title = Aprendizaje Adaptativo
package.name = aprendizajeadaptativo
package.domain = org.hackathon

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 0.1

requirements = python3,kivy==2.3.0,requests,certifi,urllib3,idna,charset_normalizer

orientation = portrait
fullscreen = 0

# Permiso de internet: OBLIGATORIO porque la app habla con el backend FastAPI
android.permissions = INTERNET

# API mínima/objetivo razonables para 2024-2026
android.api = 34
android.minapi = 21

[buildozer]
log_level = 2
warn_on_root = 1
