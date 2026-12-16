# Carpeta Archivo Config — SIGE-CEPA producción

Archivos de configuración listos para instalar SIGE-CEPA en la VM de producción (Debian 12), RFC-00080. Complementa el *Manual de instalación* y el *Paso a producción* de `docs/operacion/produccion/`; las secciones citadas abajo son de esos documentos.

- Donde va un dato que entrega UTalca hay un marcador `<<COMPLETAR: …>>`. Se reemplaza el marcador completo, incluidos `<<` y `>>`.
- **Ningún archivo trae claves.** Las claves las escribe DTI directamente en el servidor.
- Nada de esto sale del ambiente de QA: no se copia el `.env`, el `tnsnames.ora` ni el crontab de QA.
- Usuario de servicio: `segicepa`. Aplicación en `/home/segicepa/sige-cepa`, frontend en `/var/www/sige-cepa`, API en `127.0.0.1:8000`, servicio `sige-cepa-api`, sitio nginx `sige-cepa`.

## Archivos

| Archivo | Qué es | Destino en el servidor | Dueño / permisos | Manual |
|---|---|---|---|---|
| `backend.env` | Configuración de la API y de los procesos programados: todas las variables de `backend/app/config.py`, con un comentario cada una | `/home/segicepa/sige-cepa/backend/.env` | `segicepa`, `600` | 6 |
| `oracle/tnsnames.ora` | Alias TNS `CEPAPROD` de la base PROD (SID) | `/home/segicepa/opt/tns/tnsnames.ora` | `segicepa`, `644` | 4.3 |
| `nginx/sige-cepa.conf` | Sitio nginx: HTTP→HTTPS, frontend estático, proxy de `/api/` y `/health`, cabeceras de seguridad | `/etc/nginx/sites-available/sige-cepa` (+ enlace en `sites-enabled`) | `root`, `644` | 7 |
| `systemd/sige-cepa-api.service` | Servicio de la API: uvicorn como `segicepa` en `127.0.0.1:8000`, `.env` como `EnvironmentFile`, entorno Oracle, reinicio automático | `/etc/systemd/system/sige-cepa-api.service` | `root`, `644` | 8.3 |
| `cron/crontab-segicepa.txt` | Sincronización SALUTEM (caliente, tibia, fría) y job de alertas de las 07:00 | crontab del usuario `segicepa` (`crontab <archivo>`) | — | 8.4 |
| `logrotate/sige-cepa` | Rotación semanal de `~/sige-cepa/logs/*.log` (12 semanas, comprimidos) | `/etc/logrotate.d/sige-cepa` | `root`, `644` | 8.4 |
| `frontend.env` | Variable de build de Vite (`VITE_API_BASE_URL` vacía) | **No va al servidor**: Kreante la usa al compilar el `frontend-dist/` del paquete | — | 7.3 |

Los scripts que llama el crontab (`run-salutem-sync.sh`, `run-alertas.sh`) vienen en `ops/vm/` y se copian a `~/sige-cepa/` (manual, 8.4).

## Marcadores a completar

| Archivo | Marcador | Quién lo entrega |
|---|---|---|
| `backend.env`, `nginx/sige-cepa.conf` | Dominio productivo (`FRONTEND_URL`, `CORS_ORIGINS`, `SAML_SP_ENTITY_ID`, `SAML_SP_ACS_URL`, `SSO_HUEMUL_CALLBACK_URL`, los dos `server_name`) | DTI |
| `nginx/sige-cepa.conf` | Nombre de los archivos del certificado en `/etc/nginx/ssl/` (`<nombre>.fullchain.crt` y `<nombre>.key`, manual 7.1) | DTI / Plataformas (Infraestructura los instala) |
| `backend.env` | Usuario del esquema y clave Oracle en `DATABASE_URL` | DBA (la clave la escribe DTI en el servidor, no pasa por Kreante) |
| `oracle/tnsnames.ora` | Host, puerto y SID de Oracle PROD | DBA |
| `backend.env` | `JWT_SECRET` | Infraestructura: se genera en el servidor con `openssl rand -hex 32` |
| `backend.env` | `SAML_IDP_CERT`: certificado público de `idprovider.utalca.cl`, en una línea (solo el base64, sin `BEGIN`/`END`) | DTI |
| `backend.env` | `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_ADDR` (usuario y clave vacíos si el relay no pide autenticación) | DTI |
| `backend.env` | `SALUTEM_API_KEY` de producción (la URL y la empresa 96 ya vienen escritas) | CEPA / SALUTEM (enviada a DTI el 14-12-2026) |
| `backend.env` | `CITAS_SALUTEM_DESDE` y `SALUTEM_BORRADORES_DESDE` (fechas AAAA-MM-DD; la de borradores puede quedar vacía) | CEPA |
| `cron/crontab-segicepa.txt` | Minuto y hora de la sincronización fría, cuando SALUTEM productivo responda | CEPA / SALUTEM (lo define Kreante con ese dato) |

Comprobación antes de arrancar (no debe mostrar nada):
```bash
sudo grep -rn 'COMPLETAR' ~/sige-cepa/backend/.env ~/opt/tns/tnsnames.ora /etc/nginx/sites-available/sige-cepa /etc/systemd/system/sige-cepa-api.service /etc/logrotate.d/sige-cepa
crontab -l | grep COMPLETAR
grep -inE 'qa|test|192\.168\.21\.202' ~/sige-cepa/backend/.env ~/opt/tns/tnsnames.ora
```

## Orden de instalación

1. `oracle/tnsnames.ora` → `~/opt/tns/` (manual, 4.3).
2. `backend.env` → `~/sige-cepa/backend/.env`, `chmod 600` (manual, 6).
3. `nginx/sige-cepa.conf` → `sites-available`, enlace en `sites-enabled`, `sudo nginx -t`, `sudo systemctl reload nginx` (manual, 7).
4. `systemd/sige-cepa-api.service` → `/etc/systemd/system/`, `sudo systemd-analyze verify …`, `sudo systemctl daemon-reload`, `sudo systemctl enable --now sige-cepa-api` (manual, 8.3).
5. `logrotate/sige-cepa` → `/etc/logrotate.d/`, `sudo logrotate -d /etc/logrotate.d/sige-cepa`.
6. Después de la verificación post-despliegue (paso a producción, 4.0): `crontab cron/crontab-segicepa.txt` como `segicepa` (manual, 8.4).

## Validación de sintaxis

`nginx -t` y `systemd-analyze verify` no se pudieron correr al preparar estos archivos: no había un Debian con nginx y systemd disponible. Se revisaron a mano contra nginx 1.22 (el de Debian 12; `listen 443 ssl http2` es la sintaxis válida en esa versión) y systemd 252. Infraestructura los valida en el servidor con los pasos 3 y 4 de arriba, que ya incluyen esos comandos.
