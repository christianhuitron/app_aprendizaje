"""
API del proyecto de ruta de aprendizaje adaptativa.

Levantar con:
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload

Endpoints:
    GET  /temas                                 -> lista de temas disponibles
    POST /session/start   {user_id, topic}       -> primera pregunta
    POST /session/answer  {user_id, topic, question_id, respuesta} -> feedback + siguiente nivel
    GET  /session/progress/{user_id}             -> progreso por tema
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import adaptive_engine as engine
import ia_helper

app = FastAPI(title="Adaptive Learning API")

# CORS abierto para que la app móvil (o cualquier cliente) pueda pegarle
# a esta API sin restricciones durante el hackathon.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class StartRequest(BaseModel):
    user_id: str
    topic: str


class AnswerRequest(BaseModel):
    user_id: str
    topic: str
    question_id: str
    respuesta: str


@app.get("/temas")
def temas():
    return engine.listar_temas()


@app.post("/session/start")
def start(req: StartRequest):
    try:
        pregunta = engine.obtener_pregunta(req.user_id, req.topic)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"pregunta": pregunta}


@app.post("/session/answer")
def answer(req: AnswerRequest):
    try:
        resultado = engine.responder(req.user_id, req.topic, req.question_id, req.respuesta)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    explicacion = None
    if not resultado["correcta"]:
        pregunta_texto = req.question_id  # fallback simple
        for dificultad, preguntas in engine.TOPICS[req.topic]["preguntas"].items():
            for p in preguntas:
                if p["id"] == req.question_id:
                    pregunta_texto = p["texto"]
        explicacion = ia_helper.explicar_error(
            tema=engine.TOPICS[req.topic]["nombre"],
            pregunta=pregunta_texto,
            respuesta_correcta=resultado["respuesta_correcta"],
            nivel=resultado["nivel_nuevo"],
        )

    mensaje = ia_helper.mensaje_motivacional(
        nombre_tema=engine.TOPICS[req.topic]["nombre"],
        nivel=resultado["nivel_nuevo"],
        subio=resultado["subio_nivel"],
        bajo=resultado["bajo_nivel"],
    )

    siguiente = engine.obtener_pregunta(req.user_id, req.topic)

    return {
        "resultado": resultado,
        "explicacion": explicacion,
        "mensaje": mensaje,
        "siguiente_pregunta": siguiente,
    }


@app.get("/session/progress/{user_id}")
def progress(user_id: str):
    return engine.progreso(user_id)
