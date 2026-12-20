# SENTRY · hackathon Windows x64 · sin firma

Solo datos sintéticos. No instalar servicios, no introducir contraseñas y no
desactivar las protecciones de Windows. Si el sistema bloquea el ejecutable,
detener la prueba y conservar el mensaje. El paquete no está firmado.

1. Extraer el ZIP completo en una carpeta de pruebas. Usar Windows x64
   con Python 3.11 o posterior ya disponible (SQLite 3.37 o posterior).
   No se requieren pip, permisos administrativos ni servicios de red externos.
2. Desde la carpeta que contiene esta guía, abrir PowerShell y comprobar:

```powershell
Get-FileHash .\companion\SentryCompanion.exe -Algorithm SHA256
Get-Content .\companion\SHA256.txt
py -3 -B .\companion\smoke.py
```

Comparar también con la huella entregada fuera del ZIP. Si no hay lanzador
py, usar python -B .\companion\smoke.py con Python 3 compatible.
3. Para comparar en pantalla, repetir con una pausa:

```powershell
py -3 -B .\companion\smoke.py --inspect
```

Cuando aparezca ABRIR, visitar http://127.0.0.1:8197/ en la misma computadora.
En otra consola de la misma carpeta ejecutar:

```powershell
.\companion\SentryCompanion.exe --local-test
```

Comparar Norte, EL-01, R4 y la alerta de revisión obsoleta EL-01/R3/R4.
La web y el cliente leen la misma base temporal. Cerrar la pestaña y pulsar
Enter en la primera consola. Un acuse no autoriza trabajos ni elimina la pausa.

El resultado esperado es PASS Windows tras 3 lecturas correctas, 1 HTTP 401
y 5 HTTP 403 simulados. En caso de puerto ocupado, cerrar únicamente una
sesión de prueba propia o esperar. No detener servicios de terceros.

La prueba crea una carpeta temporal sentry-test-*, cierra el servidor y
elimina esa carpeta al salir normalmente. Ctrl+C interrumpe el modo de
inspección. Si se cierra la consola de forma abrupta, comprobar en TEMP
si quedó la carpeta de esta prueba. El ZIP y la carpeta extraída se pueden
borrar después. El cliente es de consola y requiere el servidor de prueba.
No expone un inicio de sesión real. No conectar a obras ni a producción.
