"""
Evalúa el analizador de direcciones URL basado en reglas con el conjunto
público PhiUSIIL (Prasad y Chandra, 2023).

En PhiUSIIL la etiqueta 1 corresponde a una URL legítima y la etiqueta 0
a una URL de phishing. En este script se invierte para que, como en el
resto de la evaluación, la clase positiva sea la de fraude.

Se calculan las métricas con dos criterios de alerta:
  - alerta = riesgo medio o alto;
  - alerta = solo riesgo alto.
Además, se indica con qué frecuencia aparece cada indicio en las URL
legítimas y en las de phishing.

"""

import csv
import os
import time
from collections import Counter

from analizador import analizar_url

RUTA_CSV = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "datos", "phiusiil.csv"
)

# Nombre corto de cada indicio del analizador, para las tablas.
NOMBRES_INDICIOS = {
    "HTTP sin cifrado": "Protocolo HTTP sin cifrado",
    "dirección IP": "Dirección IP como dominio",
    "'@'": "Carácter @ en la dirección",
    "acortamiento": "Servicio de acortamiento",
    "accesos o verificaciones": "Términos de acceso o verificación",
    "formato válido": "Formato no válido",
}


def cargar_urls(ruta):
    """Devuelve una lista de (url, etiqueta) con 1 = phishing y 0 = legítima."""

    datos = []

    with open(ruta, encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            url = (fila.get("URL") or "").strip()

            if not url:
                continue

            etiqueta = 1 if fila["label"].strip() == "0" else 0
            datos.append((url, etiqueta))

    # Eliminar URL repetidas.
    return list(dict.fromkeys(datos))


def nombre_indicio(texto):
    for clave, nombre in NOMBRES_INDICIOS.items():
        if clave in texto:
            return nombre
    return texto


def metricas(alertas, etiquetas):
    vp = sum(1 for a, e in zip(alertas, etiquetas) if a and e == 1)
    fp = sum(1 for a, e in zip(alertas, etiquetas) if a and e == 0)
    fn = sum(1 for a, e in zip(alertas, etiquetas) if not a and e == 1)
    vn = sum(1 for a, e in zip(alertas, etiquetas) if not a and e == 0)

    precision = vp / (vp + fp) if vp + fp else 0
    sensibilidad = vp / (vp + fn) if vp + fn else 0
    f1 = (2 * precision * sensibilidad / (precision + sensibilidad)
          if precision + sensibilidad else 0)
    exactitud = (vp + vn) / len(etiquetas)

    return exactitud, precision, sensibilidad, f1, fn, fp


if __name__ == "__main__":
    if not os.path.exists(RUTA_CSV):
        raise SystemExit(
            f"No se encuentra {RUTA_CSV}. El conjunto PhiUSIIL debe "
            "guardarse como backend/datos/phiusiil.csv."
        )

    datos = cargar_urls(RUTA_CSV)
    urls = [u for u, _ in datos]
    etiquetas = [e for _, e in datos]

    total_phishing = sum(etiquetas)
    total_legitimas = len(etiquetas) - total_phishing

    print("EVALUACIÓN DEL ANALIZADOR DE URL (PhiUSIIL)")
    print(f"URL: {len(datos)} (phishing: {total_phishing}, "
          f"legítimas: {total_legitimas})")

    inicio = time.time()
    resultados = [analizar_url(u) for u in urls]
    segundos = time.time() - inicio

    niveles = [r["nivel_riesgo"] for r in resultados]

    # Distribución de niveles por clase.
    print("\nNIVEL ASIGNADO POR CLASE")
    print("-" * 60)
    print(f"{'Clase':<12}{'Bajo':>12}{'Medio':>12}{'Alto':>12}")

    for nombre, clase, total in [("Phishing", 1, total_phishing),
                                 ("Legítimas", 0, total_legitimas)]:
        cuenta = Counter(n for n, e in zip(niveles, etiquetas) if e == clase)
        print(f"{nombre:<12}"
              + "".join(f"{cuenta[n] / total:>12.1%}"
                        for n in ("bajo", "medio", "alto")))

    # Métricas con los dos criterios de alerta.
    print("\nMÉTRICAS")
    print("-" * 82)
    print(f"{'Criterio de alerta':<26}{'Exact.':>8}{'Prec.':>8}{'Recall':>8}"
          f"{'F1':>8}{'FN':>10}{'FP':>10}")

    for nombre, alertas in [
        ("Riesgo medio o alto", [n != "bajo" for n in niveles]),
        ("Solo riesgo alto", [n == "alto" for n in niveles]),
    ]:
        ex, p, r, f, fn, fp = metricas(alertas, etiquetas)
        print(f"{nombre:<26}{ex:>8.1%}{p:>8.1%}{r:>8.1%}{f:>8.1%}"
              f"{fn:>10}{fp:>10}")

    # Frecuencia de cada indicio en cada clase.
    print("\nFRECUENCIA DE CADA INDICIO")
    print("-" * 60)
    print(f"{'Indicio':<36}{'Phishing':>12}{'Legítimas':>12}")

    por_clase = {0: Counter(), 1: Counter()}
    for resultado, e in zip(resultados, etiquetas):
        for indicio in resultado["indicios"]:
            por_clase[e][nombre_indicio(indicio)] += 1

    for nombre in NOMBRES_INDICIOS.values():
        print(f"{nombre:<36}"
              f"{por_clase[1][nombre] / total_phishing:>12.2%}"
              f"{por_clase[0][nombre] / total_legitimas:>12.2%}")

    print(f"\nTiempo de análisis: {segundos:.1f} s "
          f"({segundos / len(urls) * 1000:.3f} ms por URL)")
    print("FN = URL de phishing no detectadas | FP = URL legítimas marcadas.")