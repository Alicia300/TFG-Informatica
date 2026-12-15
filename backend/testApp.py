"""
Pruebas del servicio web de la aplicación.

Comprueban el comportamiento de la ruta /analizar de principio a fin:
validación de las peticiones, clasificación de SMS y correos mediante los
modelos de IA, análisis de direcciones URL y regla de los enlaces de
riesgo alto. Se utiliza el cliente de pruebas de Flask, que simula las
peticiones HTTP sin necesidad de arrancar el servidor.

Requiere haber entrenado antes los modelos con: python entrenar.py
"""

import unittest

from app import app


CAMPOS_TEXTO = [
    "nivel_riesgo", "indicios", "palabras_influyentes", "enlaces",
    "clasificacion_ia", "confianza_sospechoso", "recomendaciones",
]


class TestServicioAnalizar(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.cliente = app.test_client()

    def analizar(self, tipo, contenido):
        return self.cliente.post(
            "/analizar", json={"tipo": tipo, "contenido": contenido}
        )

    # Validación de las peticiones

    def test_pagina_principal(self):
        respuesta = self.cliente.get("/")
        self.assertEqual(respuesta.status_code, 200)

    def test_peticion_sin_json(self):
        respuesta = self.cliente.post("/analizar", data="texto plano")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("error", respuesta.get_json())

    def test_contenido_vacio(self):
        respuesta = self.analizar("sms", "   ")
        self.assertEqual(respuesta.status_code, 400)

    def test_contenido_que_no_es_texto(self):
        respuesta = self.analizar("sms", 12345)
        self.assertEqual(respuesta.status_code, 400)

    def test_tipo_no_valido(self):
        respuesta = self.analizar("whatsapp", "Hola")
        self.assertEqual(respuesta.status_code, 400)

    # Clasificación de SMS y correos con IA

    def test_sms_legitimo(self):
        datos = self.analizar("sms", "Hola, ¿quedamos mañana para cenar?").get_json()

        self.assertEqual(datos["nivel_riesgo"], "bajo")
        self.assertEqual(datos["clasificacion_ia"], "legitimo")
        self.assertEqual(datos["palabras_influyentes"], [])

    def test_sms_fraudulento(self):
        datos = self.analizar(
            "sms",
            "Tu cuenta bancaria será bloqueada. Confirma tus datos "
            "bancarios inmediatamente."
        ).get_json()

        self.assertEqual(datos["nivel_riesgo"], "alto")
        self.assertEqual(datos["clasificacion_ia"], "sospechoso")
        self.assertTrue(len(datos["palabras_influyentes"]) > 0)

    def test_respuesta_de_texto_incluye_todos_los_campos(self):
        for tipo in ("sms", "email"):
            datos = self.analizar(tipo, "La reunión será el jueves.").get_json()

            for campo in CAMPOS_TEXTO:
                self.assertIn(campo, datos)

            self.assertTrue(0 <= datos["confianza_sospechoso"] <= 1)
            self.assertTrue(len(datos["recomendaciones"]) > 0)

    def test_enlace_de_riesgo_alto_eleva_el_nivel(self):
        # El texto es legítimo para el modelo, pero el enlace usa una
        # dirección IP: el nivel debe subir de bajo a medio.
        datos = self.analizar(
            "sms",
            "Hola, te paso las fotos de la cena de ayer: http://192.0.2.1/fotos"
        ).get_json()

        self.assertEqual(datos["clasificacion_ia"], "legitimo")
        self.assertEqual(datos["nivel_riesgo"], "medio")
        self.assertEqual(datos["enlaces"][0]["nivel_riesgo"], "alto")

    # Análisis de direcciones URL

    def test_url_con_direccion_ip(self):
        datos = self.analizar("url", "http://192.0.2.1/login").get_json()

        self.assertEqual(datos["nivel_riesgo"], "alto")
        self.assertTrue(len(datos["recomendaciones"]) > 0)

    def test_url_sin_indicios(self):
        datos = self.analizar("url", "https://www.urjc.es").get_json()

        self.assertEqual(datos["nivel_riesgo"], "bajo")
        self.assertEqual(datos["indicios"], [])


if __name__ == "__main__":
    unittest.main()