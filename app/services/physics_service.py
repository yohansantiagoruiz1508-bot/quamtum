from app.services.search_service import tokenize


PHYSICS_TERMS = {
    "aceleracion", "amperio", "angulo", "arquimedes", "calor", "campo", "caida",
    "carga", "cinetica", "cinematica", "circuito", "colision", "conservacion",
    "corriente", "coulomb", "densidad", "dinamica", "distancia", "electricidad",
    "electrica", "electrico", "energia", "equilibrio", "fisica", "foton", "frecuencia",
    "fuerza", "gravedad", "hooke", "impulso", "joule", "kelvin", "longitud",
    "masa", "mecanica", "movimiento", "mru", "mruv", "newton", "ohm", "onda",
    "ondas", "optica", "palanca", "pascal", "periodo", "peso", "potencia",
    "presion", "rapidez", "resistencia", "rozamiento", "sonido", "temperatura",
    "tension", "termodinamica", "tiempo", "torque", "trabajo", "trayectoria",
    "vector", "vectores", "velocidad", "voltaje", "watt"
}

FORMULA_TERMS = {
    "calcula", "calcular", "formula", "formulas", "resolver", "resuelve",
    "problema", "ejercicio", "hallar", "sacar", "cuanto", "convertir"
}


def is_physics_question(text):
    tokens = set(tokenize(text))
    if tokens & PHYSICS_TERMS:
        return True
    if tokens & FORMULA_TERMS and {"masa", "velocidad", "fuerza", "energia", "distancia", "tiempo"} & tokens:
        return True
    return False
