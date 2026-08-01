"""
App móvil (Kivy) de ruta de aprendizaje adaptativa.

Probar en escritorio:
    python main.py

Compilar APK (dentro de WSL, con buildozer instalado):
    buildozer -v android debug
"""

import threading

import requests
from kivy.app import App
from kivy.clock import mainthread
from kivy.lang import Builder
from kivy.properties import StringProperty, ListProperty, NumericProperty
from kivy.uix.screenmanager import Screen, ScreenManager

from config import API_BASE_URL

KV = """
ScreenManager:
    WelcomeScreen:
    QuizScreen:
    ProgressScreen:

<WelcomeScreen>:
    name: "welcome"
    BoxLayout:
        orientation: "vertical"
        padding: 30
        spacing: 20

        Label:
            text: "Ruta de Aprendizaje Adaptativa"
            font_size: 24
            size_hint_y: 0.2

        Label:
            text: "Tu nombre:"
            size_hint_y: 0.1
        TextInput:
            id: nombre_input
            multiline: False
            size_hint_y: 0.15

        Label:
            text: "Elige un tema:"
            size_hint_y: 0.1
        Spinner:
            id: tema_spinner
            text: "matematicas"
            values: ["matematicas", "ingles"]
            size_hint_y: 0.15

        Button:
            text: "Comenzar diagnóstico"
            size_hint_y: 0.2
            on_release:
                app.iniciar_sesion(nombre_input.text, tema_spinner.text)

        Label:
            id: welcome_status
            text: root.status
            size_hint_y: 0.1

<QuizScreen>:
    name: "quiz"
    BoxLayout:
        orientation: "vertical"
        padding: 30
        spacing: 15

        Label:
            text: "Nivel actual: " + str(root.nivel) + "  |  Dificultad: " + root.dificultad
            size_hint_y: 0.1

        Label:
            text: root.pregunta_texto
            font_size: 20
            size_hint_y: 0.25
            text_size: self.width, None

        BoxLayout:
            id: opciones_box
            orientation: "vertical"
            spacing: 10
            size_hint_y: 0.35

        Label:
            text: root.feedback_texto
            size_hint_y: 0.2
            text_size: self.width, None
            color: (0.1, 0.6, 0.1, 1) if root.feedback_correcta else (0.7, 0.1, 0.1, 1)

        BoxLayout:
            size_hint_y: 0.1
            spacing: 10
            Button:
                text: "Ver progreso"
                on_release: app.ir_a_progreso()
            Button:
                text: "Volver al inicio"
                on_release: app.ir_a_inicio()

<ProgressScreen>:
    name: "progress"
    BoxLayout:
        orientation: "vertical"
        padding: 30
        spacing: 15

        Label:
            text: "Tu progreso"
            font_size: 22
            size_hint_y: 0.15

        Label:
            id: progreso_label
            text: root.progreso_texto
            text_size: self.width, None
            size_hint_y: 0.7

        Button:
            text: "Volver al inicio"
            size_hint_y: 0.15
            on_release: app.ir_a_inicio()
"""


class WelcomeScreen(Screen):
    status = StringProperty("")


class QuizScreen(Screen):
    pregunta_texto = StringProperty("Cargando pregunta...")
    dificultad = StringProperty("-")
    nivel = NumericProperty(3)
    opciones = ListProperty([])
    feedback_texto = StringProperty("")
    feedback_correcta = True


class ProgressScreen(Screen):
    progreso_texto = StringProperty("Cargando progreso...")


class AdaptiveLearningApp(App):
    user_id = ""
    topic = ""
    current_question_id = ""

    def build(self):
        return Builder.load_string(KV)

    # ---------- Flujo de inicio ----------

    def iniciar_sesion(self, nombre, tema):
        nombre = (nombre or "").strip()
        if not nombre:
            self._set_welcome_status("Escribe tu nombre primero.")
            return

        self.user_id = nombre
        self.topic = tema
        self._set_welcome_status("Conectando con el servidor...")

        threading.Thread(target=self._start_request, daemon=True).start()

    def _start_request(self):
        try:
            resp = requests.post(
                f"{API_BASE_URL}/session/start",
                json={"user_id": self.user_id, "topic": self.topic},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()["pregunta"]
            self._mostrar_pregunta(data)
            self._ir_a_quiz()
        except Exception as e:
            self._set_welcome_status(f"Error de conexión: {e}")

    @mainthread
    def _set_welcome_status(self, texto):
        welcome = self.root.get_screen("welcome")
        welcome.status = texto

    @mainthread
    def _ir_a_quiz(self):
        self.root.current = "quiz"

    # ---------- Flujo del quiz ----------

    @mainthread
    def _mostrar_pregunta(self, pregunta):
        quiz = self.root.get_screen("quiz")
        quiz.pregunta_texto = pregunta["texto"]
        quiz.dificultad = pregunta["dificultad"]
        quiz.nivel = pregunta["nivel_actual"]
        quiz.feedback_texto = ""
        self.current_question_id = pregunta["id"]

        opciones_box = quiz.ids.opciones_box
        opciones_box.clear_widgets()
        from kivy.uix.button import Button
        for opcion in pregunta["opciones"]:
            btn = Button(text=opcion)
            btn.bind(on_release=lambda inst, o=opcion: self.responder(o))
            opciones_box.add_widget(btn)

    def responder(self, opcion_elegida):
        threading.Thread(
            target=self._answer_request, args=(opcion_elegida,), daemon=True
        ).start()

    def _answer_request(self, opcion_elegida):
        try:
            resp = requests.post(
                f"{API_BASE_URL}/session/answer",
                json={
                    "user_id": self.user_id,
                    "topic": self.topic,
                    "question_id": self.current_question_id,
                    "respuesta": opcion_elegida,
                },
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            self._mostrar_feedback(data)
        except Exception as e:
            self._mostrar_error_quiz(str(e))

    @mainthread
    def _mostrar_feedback(self, data):
        quiz = self.root.get_screen("quiz")
        resultado = data["resultado"]
        if resultado["correcta"]:
            texto = "¡Correcto! " + (data.get("mensaje") or "")
        else:
            texto = (data.get("explicacion") or "Respuesta incorrecta.") + " " + (data.get("mensaje") or "")
        quiz.feedback_texto = texto
        quiz.feedback_correcta = resultado["correcta"]
        # Cargar la siguiente pregunta después de mostrar el feedback
        self._mostrar_pregunta(data["siguiente_pregunta"])

    @mainthread
    def _mostrar_error_quiz(self, mensaje):
        quiz = self.root.get_screen("quiz")
        quiz.feedback_texto = f"Error de conexión: {mensaje}"
        quiz.feedback_correcta = False

    # ---------- Progreso ----------

    def ir_a_progreso(self):
        self.root.current = "progress"
        threading.Thread(target=self._progress_request, daemon=True).start()

    def _progress_request(self):
        try:
            resp = requests.get(f"{API_BASE_URL}/session/progress/{self.user_id}", timeout=10)
            resp.raise_for_status()
            data = resp.json()
            self._mostrar_progreso(data)
        except Exception as e:
            self._mostrar_progreso_error(str(e))

    @mainthread
    def _mostrar_progreso(self, data):
        progress_screen = self.root.get_screen("progress")
        if not data:
            progress_screen.progreso_texto = "Aún no hay progreso registrado."
            return
        lineas = []
        for topic_info in data.values():
            lineas.append(
                f"{topic_info['nombre']}\n"
                f"  Nivel actual: {topic_info['nivel']}/5\n"
                f"  Preguntas respondidas: {topic_info['preguntas_respondidas']}\n"
                f"  Aciertos: {topic_info['aciertos']} ({topic_info['porcentaje_acierto']}%)\n"
            )
        progress_screen.progreso_texto = "\n".join(lineas)

    @mainthread
    def _mostrar_progreso_error(self, mensaje):
        progress_screen = self.root.get_screen("progress")
        progress_screen.progreso_texto = f"Error de conexión: {mensaje}"

    # ---------- Navegación ----------

    def ir_a_inicio(self):
        self.root.current = "welcome"


if __name__ == "__main__":
    AdaptiveLearningApp().run()
