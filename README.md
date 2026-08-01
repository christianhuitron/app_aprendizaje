# Ruta de Aprendizaje Adaptativa

Proyecto de hackathon: app móvil que ajusta la dificultad del contenido
según el desempeño del usuario, y usa IA (Claude) para explicar los
errores de forma personalizada.

## Estructura

```
adaptive-learning-app/
├── backend/
│   ├── main.py              # API FastAPI
│   ├── adaptive_engine.py   # lógica de adaptabilidad (niveles 1-5)
│   ├── ia_helper.py         # explicaciones con Claude (con fallback sin IA)
│   ├── topics.json          # banco de preguntas por tema/dificultad
│   └── requirements.txt
└── mobile_app/
    ├── main.py              # app Kivy (3 pantallas)
    ├── config.py            # URL del backend
    ├── requirements_mobile.txt
    └── buildozer.spec       # configuración para compilar el APK
```

Ya probé el backend en el sandbox: levanta con uvicorn, responde
`/temas`, `/session/start`, `/session/answer` y `/session/progress`
correctamente, subiendo y bajando de nivel según aciertos/errores.

## 1. Correr el backend

```bash
cd backend
pip install -r requirements.txt
export ANTHROPIC_API_KEY="tu-api-key"   # opcional, si no la pones usa explicaciones de respaldo
uvicorn main:app --host 0.0.0.0 --port 8000 --reload #si no corre el uvicorn instalelo con el siguiente vomando UNICAMENTE SI NO SE INSTALO CORRECTAMENTE
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
``` 

Prueba rápida:
```bash
curl http://localhost:8000/temas
```

## 2. Probar la app en escritorio (antes de compilar el APK)

```bash
cd mobile_app
pip install -r requirements_mobile.txt #en caso de que arroje un error en el "kivy" revisar la version de python instalada
                                        #si esta es 3.12 o superior la solucion debera ser
python -m pip install --upgrade pip wheel setuptools #linea de correccion
python -m pip install "kivy[base]" --no-cache-dir  #linea de correccion dos, ambas son UNICAMENTE SI EL KIVY NO FUNCIONA
python main.py
```

Con `config.py` apuntando a `http://127.0.0.1:8000` esto ya debería
funcionar igual que en el celular.

## 3. Preparar la conexión para el celular

`localhost` en el celular apunta al propio celular, no a tu PC. Antes
de compilar:

- Si celular y PC están en la misma WiFi: en `mobile_app/config.py`
  cambia `API_BASE_URL` por la IP local de tu PC, ej.
  `http://192.168.1.35:8000` (en Windows: `ipconfig`, busca la IPv4).
- Si no vas a estar en la misma red durante la demo: usa
  [ngrok](https://ngrok.com/) → `ngrok http 8000` y pon la URL pública
  que te da (`https://xxxx.ngrok-free.app`) en `config.py`.

## 4. Compilar el APK (dentro de WSL)

Ya tienes Buildozer instalado en WSL, así que desde ahí:

```bash
cd mobile_app
buildozer -v android debug
```

La primera compilación tarda bastante (descarga el Android SDK/NDK).
El APK queda en `mobile_app/bin/aprendizajeadaptativo-0.1-debug.apk`.

Instalarlo en el celular (con el cable USB y depuración USB activada):
```bash
buildozer android deploy run
```
O simplemente copia el `.apk` al celular y ábrelo (activa "instalar de
fuentes desconocidas" si te lo pide).

## 5. Ideas para mejorar si te sobra tiempo

Persistencia real con SQLite en vez de memoria (para que el progreso
no se pierda al reiniciar el server), generación dinámica de preguntas
nuevas con el LLM en vez de solo el banco fijo, pantalla de selección
de más temas, gráfica de progreso con una librería simple de Kivy.

## Notas para el pitch

El "wow moment" es mostrar en vivo cómo el sistema baja la dificultad
cuando el usuario falla dos veces seguidas y cómo la IA genera una
explicación distinta según el nivel detectado (no es un texto fijo).
Vale la pena mencionar que el modelo de adaptabilidad es una versión
simplificada de mastery learning / Bayesian Knowledge Tracing.
