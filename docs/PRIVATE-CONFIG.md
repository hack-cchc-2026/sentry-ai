# Configuración exclusiva del servidor · sin despliegue

field/.env.example enumera nombres vacíos. No contiene claves. El adaptador
field/api/docs.py valida la configuración del proceso y devuelve 503 ante
configuración inválida o 401 sin sesión. El resolvedor todavía deniega todo.
La validación por sí sola no habilita login, licencias ni cifrado. El servidor
local de fixtures es independiente y nunca debe desplegarse como gateway.

## Administrador autorizado

1. Verificar organización y proyecto privado de destino, distinto de la demo
   Torre A. En Settings → Environment Variables, crear entradas para Preview
   y Production separadamente. No introducir secretos en este repositorio,
   chats, registros, argumentos de compilación ni código de navegador.
2. Usar Type Secret para SENTRY_WEB_CLIENT_SECRET y SENTRY_SESSION_SECRET,
   con valores independientes y generados por el proveedor o gestor autorizado
   para cada entorno. Nunca imprimirlos para probar la configuración.
   No compartir valores entre entornos. Restringir acceso a Preview de
   colaboradores autorizados. Sin prefijos públicos, incluido EXPO_PUBLIC_.
3. Configurar SENTRY_STAGE para coincidir con VERCEL_ENV (preview o production).
   Indicadores admitidos: true, false o vacío. OIDC exige emisor HTTPS,
   audiencia, ID web y ambos secretos. DEVICE exige OIDC e ID de cliente
   público Windows distinto. EVIDENCE exige OIDC, referencia KMS y referencia
   al almacenamiento. No introducir claves de cifrado brutas ni exportarlas.
   Mantener funciones apagadas hasta integrar y auditar sus adaptadores.
4. Para futura evidencia privada, usar identidades de servicio de mínimo
   privilegio y almacenamiento cifrado con KMS gestionado por entorno. Usar SDK
   mantenido y cifrado autenticado administrado. Conservar identificador de
   versión y procedencia. Antes de retirar una versión, rotar, migrar o volver
   a envolver claves mediante el proveedor y comprobar restauración de una
   copia aislada con políticas de recuperación. Registrar accesos sin material
   sensible. Rotar secretos de sesión con invalidación controlada.
5. Probar primero en Preview sin datos personales y exigir autorización
   independiente para Production. No se provisionaron recursos ni se
   cambiaron variables reales. No configurar secretos en la app de Expo.

Guía oficial: https://vercel.com/docs/environment-variables/sensitive-environment-variables
