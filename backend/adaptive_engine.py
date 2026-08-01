"""
Motor de adaptabilidad: decide qué nivel de dificultad mostrarle a cada
usuario en cada tema, basado en sus aciertos/errores recientes.

Modelo simple (ideal para hackathon, fácil de explicar en el pitch):
- Cada usuario tiene un "nivel" de maestría por tema, de 1 a 5.
- Nivel 1-2 -> preguntas "facil"
- Nivel 3   -> preguntas "medio"
- Nivel 4-5 -> preguntas "dificil"
- 2 aciertos seguidos suben 1 nivel. 2 errores seguidos bajan 1 nivel.
- Se guarda un historial de rachas para decidir cuándo mover el nivel.

Esto se puede vender en el pitch como una versión simplificada de
"Bayesian Knowledge Tracing" / mastery learning.
"""

import json
import os
import random

DATA_PATH = os.path.join(os.path.dirname(__file__), "topics.json")

with open(DATA_PATH, "r", encoding="utf-8") as f:
    TOPICS = json.load(f)

# Estado en memoria por usuario. Para el hackathon esto es suficiente;
# si se quiere persistencia entre reinicios del server, se puede mover
# a SQLite fácilmente (mismo diccionario -> tabla).
USER_STATE = {}


def _nivel_a_dificultad(nivel: int) -> str:
    if nivel <= 2:
        return "facil"
    if nivel == 3:
        return "medio"
    return "dificil"


def _estado_usuario(user_id: str, topic: str) -> dict:
    USER_STATE.setdefault(user_id, {})
    USER_STATE[user_id].setdefault(topic, {
        "nivel": 3,          # arranca en nivel medio
        "racha_correctas": 0,
        "racha_incorrectas": 0,
        "respondidas": [],   # ids de preguntas ya usadas, para no repetir
        "historial": [],     # lista de True/False
    })
    return USER_STATE[user_id][topic]


def obtener_pregunta(user_id: str, topic: str) -> dict:
    if topic not in TOPICS:
        raise ValueError(f"Tema desconocido: {topic}")

    estado = _estado_usuario(user_id, topic)
    dificultad = _nivel_a_dificultad(estado["nivel"])
    banco = TOPICS[topic]["preguntas"][dificultad]

    candidatas = [p for p in banco if p["id"] not in estado["respondidas"]]
    if not candidatas:
        # si ya se acabaron las preguntas de esta dificultad, reiniciamos
        # el historial de esa dificultad para no trabarnos
        estado["respondidas"] = [
            qid for qid in estado["respondidas"]
            if qid not in [p["id"] for p in banco]
        ]
        candidatas = banco

    pregunta = random.choice(candidatas)
    return {
        "id": pregunta["id"],
        "texto": pregunta["texto"],
        "opciones": pregunta["opciones"],
        "dificultad": dificultad,
        "nivel_actual": estado["nivel"],
    }


def _buscar_respuesta_correcta(topic: str, question_id: str) -> str:
    for dificultad, preguntas in TOPICS[topic]["preguntas"].items():
        for p in preguntas:
            if p["id"] == question_id:
                return p["respuesta"]
    raise ValueError("Pregunta no encontrada")


def responder(user_id: str, topic: str, question_id: str, respuesta_usuario: str) -> dict:
    estado = _estado_usuario(user_id, topic)
    correcta = _buscar_respuesta_correcta(topic, question_id)
    es_correcta = respuesta_usuario.strip().lower() == correcta.strip().lower()

    estado["respondidas"].append(question_id)
    estado["historial"].append(es_correcta)

    subio_nivel = False
    bajo_nivel = False

    if es_correcta:
        estado["racha_correctas"] += 1
        estado["racha_incorrectas"] = 0
        if estado["racha_correctas"] >= 2 and estado["nivel"] < 5:
            estado["nivel"] += 1
            estado["racha_correctas"] = 0
            subio_nivel = True
    else:
        estado["racha_incorrectas"] += 1
        estado["racha_correctas"] = 0
        if estado["racha_incorrectas"] >= 2 and estado["nivel"] > 1:
            estado["nivel"] -= 1
            estado["racha_incorrectas"] = 0
            bajo_nivel = True

    return {
        "correcta": es_correcta,
        "respuesta_correcta": correcta,
        "nivel_nuevo": estado["nivel"],
        "subio_nivel": subio_nivel,
        "bajo_nivel": bajo_nivel,
    }


def progreso(user_id: str) -> dict:
    if user_id not in USER_STATE:
        return {}
    resultado = {}
    for topic, estado in USER_STATE[user_id].items():
        total = len(estado["historial"])
        aciertos = sum(1 for h in estado["historial"] if h)
        resultado[topic] = {
            "nombre": TOPICS[topic]["nombre"],
            "nivel": estado["nivel"],
            "preguntas_respondidas": total,
            "aciertos": aciertos,
            "porcentaje_acierto": round((aciertos / total) * 100, 1) if total else 0,
        }
    return resultado


def listar_temas() -> dict:
    return {key: val["nombre"] for key, val in TOPICS.items()}
