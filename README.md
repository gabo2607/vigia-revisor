# Vigía · revisor de alertas

Programa que cada 15 minutos revisa, para los lugares de quienes activaron las alertas en https://vigia-pe.vercel.app,
si hay algo que avisar y pide al servidor de Vigía que envíe la notificación:

1. Tormenta acercándose (satélite GOES, NOAA)
2. Lluvia muy fuerte con su probabilidad (51 pronósticos ECMWF, Open-Meteo; escala de lluvia del SENAMHI por ciudad)
3. Río en naranja o rojo medido en vivo (estaciones del SENAMHI)
4. Inundación pronosticada (GloFAS, Copernicus)
5. Daños reportados cerca (noticias)
6. Lluvia fuerte en zona de riesgo de huaicos o inundación (CENEPRED)

Los avisos oficiales del SENAMHI los envía el propio SENAMHI; Vigía suma lo demás.
El cálculo lo hace la misma página de Vigía (abierta sin pantalla), así las alertas dicen lo mismo que se ve en el mapa.
No guarda ni ve nombres, correos ni teléfonos: solo lugares redondeados a ~1 km.
