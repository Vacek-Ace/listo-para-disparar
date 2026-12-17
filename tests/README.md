# Pruebas

Pruebas de extremo a extremo con Playwright: abren `index.html` en un Chromium sin ventana, como un móvil, y comprueban los flujos principales (asistentes de viaje y de mochila, salidas con días y lugares, planes de foto con semáforo, modo campo, fotos y Calendar simulado, tiempo simulado, botón Atrás, etiqueta…). No necesitan internet: la previsión se simula.

```
pip install playwright
python -m playwright install chromium
python tests/run_all.py
```

Las capturas que hacen algunas pruebas se guardan en la carpeta temporal del sistema (o en `LPD_OUT` si la defines).
