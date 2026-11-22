# Conectar Google y Spotify

Se hace **una vez, en el PC**, con el servidor corriendo en el PC (Google y Spotify solo vuelven a `127.0.0.1`)..
Las credenciales quedan en `datos/credenciales.json` (fuera de git). Si después montas el servidor en la Pi, se copia esa carpeta (ver [pi.md](pi.md)).

Dirección de vuelta (la misma para los dos): `http://127.0.0.1:8000/api/cuentas/vuelta`

## 1. Proyecto de Google Cloud (Gmail, Calendario y Tareas)

1. Entra en <https://console.cloud.google.com/> y crea un proyecto (por ejemplo «Dashboard»).
2. **APIs y servicios → Biblioteca**: activa **Gmail API**, **Google Calendar API** y **Google Tasks API**.
3. **Google Auth Platform** (antes «Pantalla de consentimiento OAuth»). Si es la primera vez, empieza con el asistente **Comenzar** (información de la app, audiencia, contacto y aceptar la política). Después:
   - *Branding*: nombre de la app y tu correo.
   - *Audiencia*: tipo **Externo**. En **Usuarios de prueba** añade las cuentas de Google que vas a conectar.
     Así la app se queda en **Prueba**: funciona, pero Google caduca los permisos **cada 7 días** y hay que volver a conectar las cuentas.
     Para que no caduquen hay que **Publicar app** (En producción, sin verificar), y Google solo deja hacerlo si en *Branding* hay una página principal y una política de privacidad públicas en un dominio autorizado (por ejemplo, una página de GitHub Pages con su `privacidad.html`, y `<usuario>.github.io` como dominio autorizado). Tras publicar hay que volver a conectar las cuentas: los tokens dados en «Prueba» siguen caducando.
   - *Acceso a datos*: añade `.../auth/gmail.metadata`, `.../auth/calendar.readonly` y `.../auth/tasks` (este último es opcional: solo lo usa el widget de tareas).
4. *Clientes → Crear cliente*: tipo **Aplicación de escritorio**. Copia el **ID de cliente** y el **secreto** en ese mismo cuadro de creación (o descarga el JSON entonces): después Google solo enseña las últimas cifras. Si lo pierdes, crea un secreto nuevo en el cliente.
   (Los clientes de escritorio aceptan cualquier dirección `127.0.0.1`; no hay que registrar la de vuelta.)

## 2. App de Spotify

1. Entra en <https://developer.spotify.com/dashboard> con tu cuenta (Premium) y crea una app. Desde febrero de 2026, las apps en modo desarrollo exigen que el dueño tenga Premium y admiten hasta 5 usuarios por app.
2. *Redirect URI*: `http://127.0.0.1:8000/api/cuentas/vuelta`. API: **Web API**.
3. En *Settings* copia el **Client ID** (no hace falta el secreto: se usa PKCE).
4. En *User Management* añade tu nombre y el correo de tu cuenta de Spotify (las apps en modo desarrollo solo dejan entrar a los usuarios de esa lista).

## 3. Conectar desde el dashboard

1. Compila la web y arranca el servidor en el puerto 8000 (ver «Probarlo como en la Pi» en el [README](../README.md)). Abre `http://127.0.0.1:8000`.
2. ⚙ → **Cuentas**. La primera vez pide crear un **PIN** (4 a 8 cifras).
   Créalo enseguida: mientras no haya PIN, cualquiera de la red de casa podría crearlo.
3. Pega el ID y el secreto de Google y pulsa **Guardar cliente**; lo mismo con el ID de Spotify.
4. **Conectar cuenta de Google**: se abre Google. Saldrá «Google no ha verificado esta app»: pulsa **Continuar** (o **Configuración avanzada → Ir a <nombre de tu app>**) y marca los permisos (el de Tareas es opcional: sin él la cuenta se conecta igual, pero el widget de tareas pedirá reconectar). La pestaña dice «Cuenta conectada». Repite con la segunda cuenta.
5. **Conectar Spotify** y acepta.
6. Añade los widgets (＋ Widget) y elige la cuenta en sus ajustes.

## Si algo falla

- **El puerto 8000 está ocupado en el PC**: hay que liberarlo. La dirección de vuelta `http://127.0.0.1:8000/api/cuentas/vuelta` está registrada en Spotify; cambiar el puerto obligaría a cambiarla también allí y a definir `DASHBOARD_URL_VUELTA`.
- **Google deja de funcionar a la semana**: la app está en «Prueba» y los permisos caducan a los 7 días. Vuelve a conectar las cuentas desde «Cuentas» (o publica la app, ver paso 1.3).
- **«No llegó el token de renovación»**: quita el acceso de la app en <https://myaccount.google.com/permissions> y vuelve a conectar.
- **El servidor ya está en la Pi**: abre `http://dashboard.local` en el PC, ⚙ → Cuentas → Conectar. Tras autorizar, la página de vuelta fallará (apunta a `127.0.0.1`): copia su dirección completa y pégala en «Si la página de vuelta no carga».
- **Una cuenta de Google Workspace** puede tener bloqueadas las apps sin verificar: para esa cuenta haría falta IMAP (no está hecho).
- **El widget de tareas dice «Reconecta la cuenta…»**: la cuenta se conectó antes de añadir el permiso de Tareas, o se desmarcó al autorizar. Vuelve a conectarla desde «Cuentas» y marca Tareas.
- **El widget de tareas dice «Activa la Google Tasks API…»**: falta activarla en el proyecto de Google Cloud (paso 1.2).
- **Gmail cuenta 0 pero hay correo**: el contador mira la pestaña «Principal». Si las pestañas de Gmail están desactivadas, los correos no llevan esa categoría.
