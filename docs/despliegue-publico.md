# Preparación de demo pública

## Alcance y límites

La configuración usa [Vercel Hobby](https://vercel.com/pricing) para el frontend,
[Render Free](https://render.com/docs/free) para la API y [Neon Free](https://neon.com/pricing)
para PostgreSQL. Es una demo pública de costo cero, no un servicio de producción con
disponibilidad garantizada:

- Render Free suspende la API tras inactividad; la primera petición puede tardar en responder.
- Neon Free tiene límites de uso y no ofrece SLA. No cargues datos sensibles ni dependas de este
  entorno como único respaldo.
- Render Free bloquea SMTP saliente. En el despliegue, la recuperación usa la API HTTPS de Brevo.
  El envío SMTP local sigue disponible.
- Neon soporta `btree_gist`, requerido por la migración de reservas
  ([extensiones](https://neon.com/docs/extensions/pg-extensions)).
- La API y la base pueden tener arranques en frío. La pantalla puede necesitar reintentar una
  petición inicial después de un periodo sin uso.

Para usuarios reales o disponibilidad continua, migra a planes pagos y configura copias
automáticas, retención y una restauración probada antes de anunciar el servicio como producción.

## Recursos preparados

- `render.yaml`: servicio Docker de Render Free, con despliegue automático desactivado y las
  variables sensibles marcadas para cargarlas directamente en el panel.
- `be/Dockerfile`: imagen backend no-root; aplica las migraciones versionadas y luego escucha el
  puerto `PORT` del proveedor. No ejecuta seed ni `--reload`.
- `be/app/scripts/migrate_production.py`: serializa despliegues con un advisory lock de PostgreSQL,
  crea el esquema inicial solo en una base vacía y registra las migraciones aplicadas.
- `fe/vercel.json`: fallback de rutas SPA de React Router.
- `VITE_API_BASE_URL`: obligatorio en builds de producción y debe usar HTTPS. En desarrollo local
  se conserva `http://localhost:8000`.

El esquema nuevo se crea con `db/migrations/000_uuid_initial_schema.sql`; después se aplican las
migraciones UUID 004, 005 y 006. Las migraciones 001–003 corresponden a `dash_parking_v2` y no se
ejecutan contra la base pública UUID. Una base existente con un esquema parcial detiene el arranque
para evitar cambios ambiguos.

## Configuración manual (sin compartir secretos)

No se han creado cuentas, servicios ni despliegues. Antes de publicar, sigue este orden:

1. **Neon:** crea una base PostgreSQL en AWS US East (N. Virginia), región `aws-us-east-1`, para
   mantenerla cerca del backend Render Virginia. Neon no permite cambiar la región después de
   crear el proyecto. Copia su URL pooled con SSL y guárdala en Render como `DATABASE_URL`. El backend
   normaliza URLs `postgres://` y `postgresql://` al driver psycopg.
2. **Vercel:** importa el repositorio y selecciona `fe` como directorio raíz. Usa `npm run build`
   y `dist` como salida. Configura temporalmente `VITE_API_BASE_URL` con una URL HTTPS válida,
   despliega para obtener el dominio asignado y copia ese dominio exacto.
3. **Brevo:** desde la cuenta existente, genera una API key y verifica el correo remitente. No la
   pegues en el repositorio ni en el chat.
4. **Render:** importa el Blueprint desde `render.yaml`. Antes de crear el servicio, completa los
   valores marcados `sync: false` en el panel; el despliegue aplicará las migraciones y creará la
   cuenta inicial de plataforma antes de arrancar la API. Si el correo ya pertenece a una cuenta
   activa, esa cuenta se promoverá, recibirá la contraseña configurada y deberá cambiarla al
   iniciar sesión; una cuenta inactiva no se promueve automáticamente. `PLATFORM_OWNER_PASSWORD`
   debe ser aleatoria y tener entre 16 y 72 bytes; elimínala del entorno después del primer
   bootstrap. Despliegue automático está desactivado.
5. **Render ↔ Vercel:** en Render configura `CORS_ORIGINS` y `FRONTEND_BASE_URL` con el dominio
   HTTPS exacto de Vercel. En Vercel reemplaza `VITE_API_BASE_URL` por la URL HTTPS de Render y
   vuelve a desplegar.
6. **Prueba antes de compartir:** verifica `/health` y `/ready` en la URL de Render y valida
   registro, inicio de sesión, recuperación de contraseña (incluida la recepción del correo),
   mapa, consulta de disponibilidad y flujo de reserva. Verifica también una ruta interna del
   frontend al recargar la página.

Genera `JWT_SECRET` localmente y pégalo directamente en el panel, sin enviarlo por el chat. En
PowerShell:

```powershell
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
$bytes = New-Object byte[] 48
$rng.GetBytes($bytes)
[Convert]::ToBase64String($bytes)
```

### Variables del backend

| Variable | Configuración |
|---|---|
| `APP_ENV` | `production` (definida en `render.yaml`) |
| `DATABASE_URL` | URL pooled de Neon con SSL |
| `JWT_SECRET` | Secreto aleatorio de al menos 32 caracteres |
| `CORS_ORIGINS` | Origen HTTPS exacto de Vercel, sin comodines |
| `FRONTEND_BASE_URL` | URL HTTPS de Vercel; se usa en los enlaces de recuperación |
| `PLATFORM_OWNER_EMAIL` | Correo para la cuenta dueña de la plataforma |
| `PLATFORM_OWNER_PASSWORD` | Contraseña inicial temporal (16–72 bytes); retirarla tras el primer bootstrap |
| `EMAIL_PROVIDER` | `brevo` (definida en `render.yaml`) |
| `BREVO_API_KEY` | API key de Brevo |
| `EMAIL_FROM_EMAIL` | Remitente verificado en Brevo |
| `EMAIL_FROM_NAME` | Nombre mostrado como remitente |
| `EMAIL_TIMEOUT_SECONDS` | Timeout HTTP; el Blueprint usa 10 segundos |

### Variable del frontend

| Variable | Configuración |
|---|---|
| `VITE_API_BASE_URL` | URL HTTPS pública de la API de Render; se inyecta en el build de Vercel |

## Verificación, monitoreo y respaldos

- `/health` verifica que FastAPI responde; `/ready` ejecuta `SELECT 1` contra PostgreSQL y responde
  `503` si la base no está disponible. Render usa `/ready` como health check.
- Configura alertas en Render para caídas/reinicios y errores del servicio. Revisa los logs
  estructurados para fallos de conexión y envíos de correo; no se registran tokens, claves ni
  direcciones de usuarios.
- Brevo acepta el mensaje por `POST https://api.brevo.com/v3/smtp/email`; una respuesta aceptada
  no garantiza entrega. Verifica eventos de entrega/rebote, el remitente autenticado (SPF/DKIM) y
  spam/promociones desde el panel de Brevo. Nunca compartas la API key para depurar.
- Para diagnosticar una recuperación, confirma que el correo pertenece a una cuenta activa y que
  no se excedieron los límites de 3 solicitudes por correo o 10 por IP en una hora. Render registra
  si la solicitud se omitió por cuenta inexistente o límite, si se encoló y el identificador de
  mensaje devuelto por Brevo cuando lo hay; búscalo en el registro transaccional de Brevo para
  distinguir aceptación, entrega, rebote o bloqueo. No compartas enlaces ni tokens.
- `render.yaml` tiene `autoDeployTrigger: "off"`: después de integrar cambios en la rama desplegada,
  inicia el despliegue manual desde Render y comprueba que termine correctamente. Revisa variables
  y eventos de Brevo en la cuenta de producción; no se pueden validar desde el repositorio.
- La primera petición tras inactividad puede tardar por la suspensión del plan gratuito; vuelve a
  intentar y comprueba los logs del servicio si persiste.
- Confirma en los logs que el runner completó las migraciones `000`, `004`–`008`. Si una migración falla,
  el contenedor no inicia; revisa el error antes de reintentar.
- Habilita en el proveedor de PostgreSQL la retención de backups/PITR que corresponda al plan y
  exporta además una copia cifrada fuera del proveedor. El procedimiento, retención y restauración
  de prueba están en [db/README.md](../db/README.md#respaldo-y-restauracion).
- La demo gratuita no ofrece por sí sola un plan de recuperación garantizado. Define RPO/RTO y
  prueba una restauración antes de aceptar datos reales.
- Nunca publiques `DATABASE_URL`, `JWT_SECRET` ni `BREVO_API_KEY`; rota cualquier secreto expuesto.
