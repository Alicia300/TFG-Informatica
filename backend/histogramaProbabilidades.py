"""
Genera la figura con la distribución de las probabilidades de fraude que
asignan los modelos a los mensajes legítimos y a los sospechosos.

Las probabilidades se obtienen mediante validación cruzada de 5 particiones,
de modo que cada mensaje se evalúa con un modelo que no lo ha visto durante
el entrenamiento. Las líneas verticales marcan los umbrales de riesgo que
utiliza la aplicación (40 % y 70 %).

La figura se guarda en backend/figuras/histograma_probabilidades.png.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from datasetPublico import RUTA_CSV, cargar_dataset, crear_modelo
from datosEntrenamiento import mensajes as mensajes_sms
from entrenar import CONFIGURACION

UMBRAL_MEDIO = 0.40
UMBRAL_ALTO = 0.70

CARPETA_FIGURAS = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "figuras"
)


def probabilidades_validacion_cruzada(tipo, datos):
    """Probabilidad de fraude de cada mensaje con validación cruzada."""

    textos = [t for t, _ in datos]
    etiquetas = np.array([e for _, e in datos])

    validacion = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    probabilidades = cross_val_predict(
        crear_modelo(**CONFIGURACION[tipo]), textos, etiquetas,
        cv=validacion, method="predict_proba"
    )[:, 1]

    return probabilidades, etiquetas


def dibujar(eje, titulo, probabilidades, etiquetas):
    intervalos = np.linspace(0, 1, 21)

    eje.hist(probabilidades[etiquetas == 0], bins=intervalos, alpha=0.7,
             color="#2e7d32", label="Mensajes legítimos")
    eje.hist(probabilidades[etiquetas == 1], bins=intervalos, alpha=0.7,
             color="#c62828", label="Mensajes sospechosos")

    eje.axvline(UMBRAL_MEDIO, color="black", linestyle="--", linewidth=1)
    eje.axvline(UMBRAL_ALTO, color="black", linestyle=":", linewidth=1)

    eje.set_title(titulo)
    eje.set_xlabel("Probabilidad de fraude estimada por el modelo")
    eje.set_ylabel("Número de mensajes")
    eje.set_xlim(0, 1)

    # Rótulos de las zonas de riesgo en la parte superior.
    alto_eje = eje.get_ylim()[1]
    for x, texto in [(0.20, "Bajo"), (0.55, "Medio"), (0.85, "Alto")]:
        eje.text(x, alto_eje * 0.95, texto, ha="center", va="top", fontsize=9)

    eje.legend(loc="upper center", bbox_to_anchor=(0.5, 0.88), fontsize=8)


def resumen(nombre, probabilidades, etiquetas):
    legitimos = probabilidades[etiquetas == 0]
    sospechosos = probabilidades[etiquetas == 1]

    print(f"\n{nombre}")
    print(f"  Mediana legítimos:   {np.median(legitimos):.2f}")
    print(f"  Mediana sospechosos: {np.median(sospechosos):.2f}")
    print(f"  Legítimos con probabilidad >= {UMBRAL_MEDIO:.0%}: "
          f"{(legitimos >= UMBRAL_MEDIO).sum()} de {len(legitimos)}")
    print(f"  Sospechosos con probabilidad < {UMBRAL_MEDIO:.0%}: "
          f"{(sospechosos < UMBRAL_MEDIO).sum()} de {len(sospechosos)}")


if __name__ == "__main__":
    conjuntos = {
        "SMS": ("sms", list(dict.fromkeys(mensajes_sms))),
        "Correo": ("email", cargar_dataset(RUTA_CSV)),
    }

    figura, ejes = plt.subplots(1, 2, figsize=(11, 4.2))

    for eje, (nombre, (tipo, datos)) in zip(ejes, conjuntos.items()):
        probabilidades, etiquetas = probabilidades_validacion_cruzada(tipo, datos)
        dibujar(eje, f"{nombre} ({len(datos)} mensajes)", probabilidades, etiquetas)
        resumen(nombre, probabilidades, etiquetas)

    figura.tight_layout()

    os.makedirs(CARPETA_FIGURAS, exist_ok=True)
    ruta = os.path.join(CARPETA_FIGURAS, "histograma_probabilidades.png")
    figura.savefig(ruta, dpi=200)

    print(f"\nFigura guardada en: {ruta}")