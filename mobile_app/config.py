"""
Configuración de la app móvil.

IMPORTANTE: si vas a probar la app en un celular físico, "localhost"
NO funciona porque apunta al propio celular, no a tu computadora.

Opciones:
1. Celular y PC en la misma red WiFi: reemplaza por la IP local de tu
   PC, ej. "http://192.168.1.35:8000" (revisa con `ipconfig` en Windows
   o `ip addr` en WSL).
2. Sin estar en la misma red: usa ngrok -> `ngrok http 8000` y pega la
   URL pública que te da (https://xxxx.ngrok-free.app).

Para probar en escritorio (python main.py) puedes dejar localhost.
"""

API_BASE_URL = "http://127.0.0.1:8000"
