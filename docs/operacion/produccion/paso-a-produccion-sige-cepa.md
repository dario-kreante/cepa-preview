# PASO A PRODUCCIÓN — SIGE-CEPA
## Procedimiento para Infraestructura (QA → PROD, posterior a CAB)

| | |
|---|---|
| Versión del documento | 1.3 |
| Fecha | 23-12-2026 |
| Versión a desplegar | Etiqueta `prod-2026-12-23` en `main`, paquete `sige-cepa-prod-2026-12-23.tar.gz`. Migración de BD 1650 (sin cambios de esquema). Agrega a `prod-2026-12-16` los límites de uso de la API de SALUTEM, que bloqueó la integración de PROD el 22-12-2026; cambia el código y también el crontab. Incluye la versión del CAB (`cab-2026-12-09`: cierre de casos EPT; Lectura de PDF, Formularios dinámicos y Ventanas de proceso ocultos) más la carga inicial de pacientes desde SALUTEM sin los pacientes de prueba (punto 2.2, acordada con el CEPA el 16-12-2026). QA sigue en `prod-2026-12-16`. |
| Si PROD ya está instalado | Seguir solo el **punto 1.7** (actualización), no los puntos 1.1 a 1.6 |
| Forma de instalación | Clon de la VM de QA, decidido por DTI el 14-12-2026 (punto 1.0) |
| Complementa a | *Manual de Instalación SIGE-CEPA* (los pasos técnicos detallados están en ese documento) |

> Los datos marcados **[PENDIENTE: …]** los tiene que entregar DTI o el CEPA antes de presentar en CAB.

## Descripción

Este documento describe los pasos para desplegar **SIGE-CEPA** (Sistema de Gestión del Centro de Psicología Aplicada) en el servidor de producción, a partir de la versión aprobada en QA.

## El sistema consta de los ambientes

1. **Base de datos PROD:** **[PENDIENTE: host / SID / esquema Oracle 19c]**
2. **Servidor productivo:** clon de la VM de QA, con red, hosting y DNS de producción **[PENDIENTE: hostname e IP]**. Corre nginx, la API (uvicorn) y los procesos programados.
3. **Dominio productivo:** **[PENDIENTE: p. ej. `sige-cepa.utalca.cl`]**, con HTTPS.
4. **Integraciones externas:**
    - SALUTEM, API de solo lectura: `https://api.salutem.cl/api/integraciones/salutem`, empresa `96`.
    - IdP institucional SAML: `idprovider.utalca.cl`.
    - Relay SMTP para el correo de alertas: **[PENDIENTE]**.

## Conexiones a los servidores

### Servidor QA (origen)
- **Servidor:** `segicepa-qa.utalca.cl` (192.168.21.202)
- **Puerto SSH:** 22
- **Protocolo:** SSH / SFTP
- **Usuario:** `segicepa`
- **Directorios:** `/home/segicepa/sige-cepa` (backend, scripts, logs, `.env`) y `/var/www/sige-cepa` (frontend)

### Servidor PROD (destino)
- **Servidor:** clon de `segicepa-qa` **[PENDIENTE: hostname e IP]**
- **Puerto SSH:** 22
- **Protocolo:** SSH / SFTP
- **Usuario:** `segicepa`. Los pasos con `sudo` (nginx, systemd) los hace Infraestructura.
- **Directorios:** los mismos que en QA

### Base de datos QA
- **Host:** `oracle19c-test.utalca.cl`
- **Puerto:** 1521
- **SID:** `dbutal9`
- **Esquema / usuario:** `UTCEPA01`

### Base de datos PROD
- **Host:** **[PENDIENTE]**
- **Puerto:** 1521
- **SID:** **[PENDIENTE]**. Ojo: es un SID, no un service name (ver el manual, punto 4.3).
- **Esquema / usuario:** **[PENDIENTE: p. ej. `UTCEPA01` en el servidor productivo]**

---

## Claves y credenciales

**Ninguna clave va en este documento ni en el paquete de la versión.** Cada una se escribe directamente en `/home/segicepa/sige-cepa/backend/.env` (permisos 600) en el servidor PROD.

| Credencial | Variable en .env | Quién la gestiona |
|---|---|---|
| Clave del esquema Oracle PROD | `DATABASE_URL` | DBA de DTI. La define al crear el esquema y la escribe DTI en el servidor; no se entrega a Kreante |
| API key de SALUTEM PROD | `SALUTEM_API_KEY` | La entregó SALUTEM (FabricApp) al CEPA; Kreante la envió a DTI el 14-12-2026 por un enlace de una sola vista. Se avisa a FabricApp cuando quede guardada, para que active el acceso |
| Cuenta del relay SMTP | `SMTP_USERNAME` / `SMTP_PASSWORD` | **[PENDIENTE: DTI]** |
| Certificado público del IdP | `SAML_IDP_CERT` | DTI. Es público, no es secreto. |
| Secreto de firma de tokens | `JWT_SECRET` | Se genera en el servidor (`openssl rand -hex 32`) y es exclusivo de PROD |
| Certificado SSL y llave del dominio | `/etc/nginx/ssl/` | **[PENDIENTE: DTI / Plataformas]** |

### Clave Oracle
En PROD la clave del esquema no se entrega al proveedor. La define el DBA al ejecutar `00_usuario_y_permisos.sql` (punto 2.1) y la escribe DTI directamente en el `.env` del servidor.

---

## Requisitos previos (antes del día del paso)

| # | Requisito | Responsable | Estado |
|---|---|---|---|
| 1 | VM PROD: clon de la VM de QA (Debian 12, usuario `segicepa`, zona horaria America/Santiago), hecho después de pausar QA (punto 1.1) | DTI / Infraestructura | **[PENDIENTE]** |
| 2 | Registro DNS del dominio productivo apuntando a la VM | DTI | **[PENDIENTE]** |
| 3 | Certificado SSL del dominio | DTI / Plataformas | **[PENDIENTE]** |
| 4 | Esquema Oracle PROD creado con los scripts de `ops/produccion/sql/` (punto 2.1) | DBA | **[PENDIENTE]** |
| 5 | Reglas de red: VM → Oracle (1521), VM → SALUTEM (443), VM → `idprovider.utalca.cl` (443), VM → relay SMTP (587) | DTI / Redes | **[PENDIENTE]** |
| 6 | SIGE registrado como Service Provider SAML en `idprovider.utalca.cl`, con la URL ACS de PROD | DTI | **[PENDIENTE]** |
| 7 | Credenciales de SALUTEM productivo | CEPA / SALUTEM | Entregadas a DTI el 14-12-2026 |
| 8 | Relay SMTP y cuenta remitente (`cepa-alertas@utalca.cl` o la que se defina) | DTI | **[PENDIENTE]** |
| 9 | Paquete de la versión `sige-cepa-prod-2026-12-23.tar.gz`, con su checksum SHA-256. **Hay que instalarlo también con el clon** (punto 1.7): QA corre la versión anterior | Kreante | Reemplaza al entregado el 16-12-2026 |
| 11 | Fecha desde la que se cargan los pacientes de SALUTEM (`<FECHA>` del punto 2.2) | CEPA | **[PENDIENTE]** |
| 10 | Lista de usuarios iniciales y sus roles (Coordinación, Administrativo, Médico, Psicólogo, etc.) | CEPA | **[PENDIENTE]** |

---

## Archivos de configuración (carpeta `ops/produccion/config/`)

El paquete de la versión trae listos los archivos de configuración del servidor PROD. Infraestructura solo los copia a su ruta y completa los marcadores `<<COMPLETAR: …>>` con los datos de la tabla de requisitos. Ninguno trae claves.

| Archivo | Destino en el servidor |
|---|---|
| `backend.env` | `/home/segicepa/sige-cepa/backend/.env` (600) |
| `oracle/tnsnames.ora` | `/home/segicepa/opt/tns/tnsnames.ora` |
| `nginx/sige-cepa.conf` | `/etc/nginx/sites-available/sige-cepa` |
| `systemd/sige-cepa-api.service` | `/etc/systemd/system/sige-cepa-api.service` |
| `cron/crontab-segicepa.txt` | crontab del usuario `segicepa` |
| `logrotate/sige-cepa` | `/etc/logrotate.d/sige-cepa` |

`frontend.env` no va al servidor: Kreante lo usa para compilar el frontend del paquete. El detalle de cada archivo, sus marcadores y quién entrega cada dato está en `ops/produccion/config/README.md`. Antes de arrancar, ningún archivo instalado debe tener marcadores:
```bash
sudo grep -rn 'COMPLETAR' ~/sige-cepa/backend/.env ~/opt/tns/tnsnames.ora /etc/nginx/sites-available/sige-cepa /etc/systemd/system/sige-cepa-api.service /etc/logrotate.d/sige-cepa
crontab -l | grep COMPLETAR
```

---

## RESPALDO

Al ser la **primera instalación**, en PROD no hay una versión anterior que respaldar. Para futuras versiones:

- **Aplicación:** copiar los directorios actuales con fecha antes de reemplazarlos.
  ```bash
  cp -a ~/sige-cepa ~/sige-cepa-backup-AAAAMMDD
  cp -a /var/www/sige-cepa ~/sige-cepa-web-backup-AAAAMMDD
  ```
- **Base de datos:** el DBA exporta el esquema PROD con Data Pump (`expdp`) antes de aplicar migraciones. Si una migración modifica datos, también se exportan aparte las tablas afectadas.

---

## 1.0 PASO A PRODUCCIÓN — SERVIDOR DE APLICACIÓN

**DTI decidió el 14-12-2026 pasar a PROD clonando la VM de QA**, cambiando la red, el hosting y el DNS, y apuntando a la base PROD. El clon ya trae el código, Python, el Instant Client y nginx; lo que no puede traer es nada de QA: su `.env`, su alias TNS y su crontab apuntan a la base y a SALUTEM de QA. Si el clon arrancara así, PROD quedaría escribiendo en QA sin que se note. Por eso los pasos 1.1 a 1.4 son **obligatorios y en este orden**.

> Si Infraestructura prefiere instalar desde cero, el procedimiento está en el *Manual de Instalación*, secciones 3 a 8, con el paquete `sige-cepa-prod-2026-12-23.tar.gz`.

### 1.1 Antes de clonar (QA)
1. Infraestructura avisa a Kreante el día y la hora del clon.
2. Kreante **pausa los procesos programados de QA**: deja comentado el crontab de `segicepa` (sincronización SALUTEM, alertas, `@reboot` y watchdog de la API). Así el clon arranca sin procesos que se conecten a la base de QA. Kreante confirma por correo antes de que se clone.
3. El home de QA ya está limpio: los respaldos de despliegues y las copias de credenciales se borraron el 14-12-2026 y el 16-12-2026.
4. Después del clon, Kreante reactiva el crontab de QA.

### 1.2 En el clon, antes de arrancar cualquier servicio
1. Borrar los logs y el historial de comandos de QA:
   ```bash
   rm -f ~/sige-cepa/logs/* ~/sige-cepa/logs/.*.lock ~/.bash_history
   ```
2. Revisar `~/.ssh/authorized_keys` y dejar solo las llaves que correspondan a PROD.
3. Sacar `sige-cepa.bkp` de `/etc/nginx/sites-enabled/`, porque nginx también lo carga.
4. Confirmar que el crontab sigue pausado (`crontab -l` sin líneas activas).

### 1.3 Código
El clon trae la versión que corre en QA (`prod-2026-12-16`), que **no respeta los límites de uso de SALUTEM**. Antes de arrancar los servicios hay que instalar encima el paquete `sige-cepa-prod-2026-12-23.tar.gz`: punto 1.7, pasos 3 y 4. Para comprobar que quedó:
```bash
ls ~/sige-cepa/backend/app/integrations/salutem/limites.py   # existe desde esta versión
```

### 1.4 Configuración (.env y alias TNS)
1. **Reemplazar el archivo completo** `/home/segicepa/sige-cepa/backend/.env` por la plantilla `ops/produccion/config/backend.env` del paquete (manual, sección 6), con permisos 600. No se edita el de QA: así no queda ninguna credencial de QA.
2. Valores de PROD:

    | Variable | Valor |
    |---|---|
    | `ENTORNO` | `prod` |
    | `SSO_HUEMUL_MODO` | `deshabilitado`. Obligatorio antes de abrir el acceso |
    | `DATABASE_URL` | Base PROD, con el alias `CEPAPROD` |
    | `JWT_SECRET` | Uno nuevo, generado en el servidor con `openssl rand -hex 32` |
    | `FRONTEND_URL`, `CORS_ORIGINS`, `SAML_SP_ENTITY_ID`, `SAML_SP_ACS_URL` | Con el dominio de PROD |
    | `SAML_IDP_CERT`, `SMTP_*` | Datos de DTI |
    | `SALUTEM_BASE_URL` | `https://api.salutem.cl/api/integraciones/salutem` |
    | `SALUTEM_EMPRESA` | `96` |
    | `SALUTEM_API_KEY` | La enviada a DTI el 14-12-2026 |
    | `SALUTEM_SYNC_HABILITADO` | `true` |
    | `SALUTEM_SYNC_PERSONAS_PERMITIDAS` | vacía |
    | `SALUTEM_EXCLUIR_SIN_IDENTIFICACION` | `true`: deja fuera a los pacientes de prueba (punto 2.2) |
    | `CITAS_SALUTEM_DESDE` | Fecha que confirma el CEPA |
    | `SALUTEM_BORRADORES_DESDE` | **vacía** hasta el paso 2.2 e |

3. La clave Oracle la escribe DTI directamente en el servidor; no pasa por Kreante.
4. En `~/opt/tns/tnsnames.ora`, reemplazar el alias de QA por `CEPAPROD` (archivo `ops/produccion/config/oracle/tnsnames.ora`).
5. Verificar que **ningún** valor apunte a QA. El comando no debe mostrar nada:
   ```bash
   grep -inE 'qa|test|dbutal9|192\.168\.21\.202' ~/sige-cepa/backend/.env ~/opt/tns/tnsnames.ora
   ```

Como la sincronización queda habilitada, el `.env` tiene que estar completo y apuntando a la base PROD antes de activar el crontab (punto 3.0).

### 1.5 nginx y HTTPS
Seguir el manual, sección 7: certificados del dominio de PROD en `/etc/nginx/ssl/`, sitio `sige-cepa` desde `ops/produccion/config/nginx/sige-cepa.conf`, `nginx -t` y `reload`. Exponer a los usuarios solo los puertos 80 y 443.

### 1.6 Servicios
1. En QA la API la levanta un watchdog del crontab. En PROD la levanta systemd: crear y habilitar el servicio `sige-cepa-api` con `ops/produccion/config/systemd/sige-cepa-api.service` (manual, 8.3).
2. Comprobar que el puerto 8000 escucha **solo** en 127.0.0.1:
   ```bash
   ss -ltnp | grep 8000
   ```
3. Reglas de salida desde el servidor: Oracle (1521), `api.salutem.cl` (443), `idprovider.utalca.cl` (443) y el servidor de correo (587).

### 1.7 Actualizar un PROD ya instalado (de `prod-2026-12-16` a `prod-2026-12-23`)
No hay cambios en la base de datos, en las dependencias de Python, en nginx ni en el servicio de systemd. El `.env` se conserva. La API queda detenida uno o dos minutos. Todo se hace como `segicepa`, salvo los comandos con `sudo`.

1. Pausar los procesos programados y guardar el crontab actual. La sincronización que esté corriendo se detiene; no se pierden datos, porque el próximo ciclo retoma:
   ```bash
   crontab -l > ~/crontab-antes-20261223.txt
   crontab -r
   pkill -f app.scripts.salutem_sync || true
   ```
2. Respaldar la versión actual:
   ```bash
   cp -a ~/sige-cepa ~/sige-cepa-backup-20261223
   cp -a /var/www/sige-cepa ~/sige-cepa-web-backup-20261223
   ```
3. Verificar el paquete. Los dos archivos van en la misma carpeta y el resultado debe ser `OK`:
   ```bash
   sha256sum -c sige-cepa-prod-2026-12-23.tar.gz.sha256
   ```
4. Instalar el código. El paquete no trae `.env` ni `.venv`, así que no los toca:
   ```bash
   sudo systemctl stop sige-cepa-api
   tar xzf sige-cepa-prod-2026-12-23.tar.gz -C ~/sige-cepa
   cp -a ~/sige-cepa/frontend-dist/. /var/www/sige-cepa/
   cp ~/sige-cepa/ops/vm/run-*.sh ~/sige-cepa/ && chmod +x ~/sige-cepa/run-*.sh
   ```
5. Comprobar que los límites de SALUTEM quedan activos. Debe mostrar `True`; si muestra `False`, no seguir y avisar a Kreante:
   ```bash
   cd ~/sige-cepa/backend && .venv/bin/python -c "from app.config import get_settings; print(get_settings().salutem_limites_activos)"
   ```
6. Arrancar la API y verificar:
   ```bash
   sudo systemctl start sige-cepa-api
   curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/health    # 200
   ```
7. Instalar el **crontab nuevo**. Es obligatorio, porque cambian los horarios. Si la carga inicial (punto 2.2) no ha terminado, primero se completa la carga y después se instala el crontab:
   ```bash
   crontab ~/sige-cepa/ops/produccion/config/cron/crontab-segicepa.txt && crontab -l
   ```
8. A los 45 minutos, revisar que haya un ciclo OK. Los primeros pueden salir como «omitida», porque el proceso detenido en el paso 1 deja su turno reservado hasta 30 minutos:
   ```bash
   ~/sige-cepa/run-salutem-sync.sh estado
   ```
   Si el log muestra `SIN_INTEGRACION_CONFIGURADA`, SALUTEM mantiene bloqueada la integración: quitar el crontab con `crontab -r` y avisar a Kreante.

**Volver atrás:** detener la API, restaurar los dos respaldos del paso 2 y arrancarla. **No reinstalar el crontab anterior**: la versión anterior vuelve a superar los límites de SALUTEM. Dejar solo la línea de las alertas (`run-alertas.sh`).

---

## 2.0 PASO A PRODUCCIÓN — BASE DE DATOS ORACLE

### 2.1 Creación del esquema
**No se clona el esquema de QA.** QA tiene pacientes y fichas de prueba creados durante la validación. En PROD se crea solo la estructura, sin registros de QA, con tres scripts que el DBA ejecuta en orden como SYSTEM, en SQL*Plus o SQL Developer:

| Orden | Archivo | Qué hace |
|---|---|---|
| 1 | `ops/produccion/sql/00_usuario_y_permisos.sql` | Crea el usuario `UTCEPA01` y le da `CREATE SESSION`, `CREATE TABLE`, `CREATE SEQUENCE` y `CREATE TRIGGER`. Pide la clave al ejecutarse. El DBA ajusta los tablespaces a su estándar. |
| 2 | `ops/produccion/sql/01_estructura.sql` | Crea las 56 tablas de la aplicación y `alembic_version` (57 en total), con sus 63 índices, 31 claves foráneas y el trigger que impide modificar la bitácora de auditoría (`trg_audit_log_inmutable`). No crea secuencias: las claves primarias son columnas `IDENTITY`. Todos los objetos van como `UTCEPA01.OBJETO`. |
| 3 | `ops/produccion/sql/02_datos_base.sql` | Inserta los catálogos que el sistema necesita: festivos, tramos GAF, configuración de alertas, fármacos de canasta y externalizados, y el registro de control de la sincronización con SALUTEM. Deja la versión de la base en `1650` y hace `COMMIT`. |

```sql
-- conectado como SYSTEM
@00_usuario_y_permisos.sql
@01_estructura.sql
@02_datos_base.sql
```

Cada script se detiene en el primer error (`WHENEVER SQLERROR EXIT`). Si el esquema PROD se llama distinto de `UTCEPA01`, Kreante vuelve a generar los archivos con el nombre correcto:

```bash
cd backend
uv run python ../ops/produccion/generar_sql.py --esquema <ESQUEMA>
```

Los scripts no se escriben a mano: se generan desde las mismas migraciones que se aplicaron en QA (`alembic upgrade head --sql`), así que la estructura es la misma que se probó. La aplicación no usa objetos de otros esquemas, por lo que no hace falta ningún grant adicional.

**No se migra ningún dato de QA a PROD (confirmado con el CEPA el 16-12-2026).** PROD parte en cero: los scripts solo crean la estructura y los catálogos, sin pacientes, ingresos ni usuarios, así que no hay tablas que truncar. Los pacientes entran directo desde SALUTEM en el punto 2.2, sin los pacientes de prueba, para que no cuenten en los indicadores.

### 2.2 Datos iniciales
1. Crear el primer usuario de Coordinación (manual, 8.2).
2. Ese usuario crea las cuentas de la lista entregada por el CEPA (requisito 10).
3. Carga inicial desde SALUTEM (manual, 8.5). Los comandos se corren a mano, en este orden, **antes de instalar el crontab** (punto 3.0):

    | # | Comando | Qué hace |
    |---|---|---|
    | a | Revisar el `.env` | `SALUTEM_SYNC_HABILITADO=true`, `SALUTEM_EXCLUIR_SIN_IDENTIFICACION=true` y `SALUTEM_BORRADORES_DESDE` **vacía**. |
    | b | `run-salutem-sync.sh backfill` | **Solo entre las 18:05 y las 07:55** (límites de uso de SALUTEM). Si se corta en la mañana, relanzarlo esa noche: sigue con los días que faltan. Trae las citas y atenciones de SALUTEM. Las de los pacientes de prueba (personas «SIN IDENTIFICACION») no se copian. |
    | c | `run-salutem-sync.sh pacientes --desde <FECHA> --simular` | Copia todas las personas de SALUTEM creadas desde `<FECHA>` y **solo cuenta** cuántos pacientes entrarían. No crea nada. El resultado se informa al CEPA antes de seguir. |
    | d | `run-salutem-sync.sh pacientes --desde <FECHA>` | Crea los pacientes (detalle abajo). Si se corta, se vuelve a lanzar y sigue donde quedó. |
    | e | Editar el `.env`: `SALUTEM_BORRADORES_DESDE=<fecha de hoy>` y reiniciar el servicio | Desde ese día, cada paciente nuevo en SALUTEM entra solo al SIGE. |
    | f | `run-salutem-sync.sh vincular --todo` y `run-salutem-sync.sh estado` | Vincula las atenciones con los pacientes y muestra el estado. |

    `<FECHA>`: dos meses antes del día de la carga. SALUTEM permite una consulta de personas creadas cada 10 minutos y cada una cubre un solo día: 60 días toman unas 10 horas; partir en 2021 tomaría unas dos semanas. Las personas más antiguas con alguna cita ya las trajo el `backfill` y también entran; solo quedan fuera las creadas antes de `<FECHA>` que nunca tuvieron una cita **[PENDIENTE: que el CEPA confirme este criterio, requisito 11]**.

    Reglas de la carga (acordadas con el CEPA el 16-12-2026):
    - **Pacientes de prueba:** las personas «SIN IDENTIFICACION» de SALUTEM (identificación `sin_id_<n>`) no entran. Los pacientes reales traen RUT, RUT provisorio o pasaporte.
    - **Pacientes con actividad en los últimos 2 meses** (atención, cita agendada o persona creada en ese plazo): entran **pendientes de folio**, con la alerta de siempre, para que el CEPA les asigne folio.
    - **Pacientes sin actividad en 2 meses o más:** entran como **históricos**, sin ingreso abierto y sin alerta. Si vuelven a tener una cita o una atención en SALUTEM, el sistema los pasa a pendientes de folio con su alerta.
    - **Pacientes nuevos** (después de la carga): entran solos, pendientes de folio, al crearlos en SALUTEM.

    Resultado esperado en el log: `Carga de pacientes: N días de personas copiados; X pendientes de folio, Y históricos, Z SIN IDENTIFICACION excluidas`. Verificación en la base: ningún paciente cuya persona de SALUTEM sea «SIN IDENTIFICACION».

### 2.3 Verificación del esquema
- `alembic current` = `1650 (head)`.
- El DBA confirma que en el esquema PROD hay 57 tablas (las 56 de la aplicación más `alembic_version`) y el trigger `TRG_AUDIT_LOG_INMUTABLE` en estado `ENABLED`:
  ```sql
  SELECT COUNT(*) FROM all_tables WHERE owner = 'UTCEPA01';            -- 57
  SELECT status FROM all_triggers WHERE owner = 'UTCEPA01';             -- ENABLED
  SELECT version_num FROM UTCEPA01.alembic_version;                    -- 1650
  ```

---

## 3.0 PROCESOS PROGRAMADOS

Instalar el crontab de PROD del usuario `segicepa` (manual, 8.4). **Reemplaza completo** el crontab pausado que trajo el clon de QA: en PROD no van `@reboot` ni el watchdog, porque la API la levanta systemd.
- Sincronización SALUTEM: caliente cada 10 minutos, tibia cada hora de 19:07 a 06:07 y fría a las 03:30. Los horarios responden a los límites de uso de SALUTEM (anexo de FabricApp, 22-12-2026): superarlos bloquea la integración completa.
- Job de alertas: de lunes a viernes a las 07:00.

**Activarlos solo después de la verificación del punto 4.0.**

---

## 4.0 VERIFICACIÓN POST-DESPLIEGUE

1. `https://[DOMINIO]` carga la pantalla de inicio de sesión con certificado válido, y `http://` redirige a `https://`.
2. `https://[DOMINIO]/health` responde HTTP 200.
3. El usuario de Coordinación inicia sesión y ve el dashboard.
4. El login institucional (SAML) devuelve al sistema autenticado. Mientras DTI no registre a SIGE como Service Provider con el dominio de PROD, el ingreso es con usuario y contraseña, y este punto queda pendiente.
5. `run-salutem-sync.sh estado` muestra un ciclo OK.
6. Llega un correo de alerta de prueba a una cuenta del CEPA.
7. Sin errores en:
    - `/var/log/nginx/sige-cepa.error.log`
    - `journalctl -u sige-cepa-api`
    - `~/sige-cepa/logs/`
8. Validación funcional breve con el CEPA: buscar un paciente, abrir su ficha y generar un reporte.

---

## 5.0 ROLLBACK (en caso de falla o indisponibilidad)

**Primera instalación.** No hay versión previa a la que volver; el CEPA sigue operando como hasta hoy.
1. Detener los servicios: `sudo systemctl stop sige-cepa-api` y comentar el crontab. QA no se ve afectado: es otra VM y otra base.
2. Quitar el sitio de nginx, o dejarlo con una página de mantenimiento.
3. Revisar la causa con Kreante. Si fuera necesario, el DBA vacía el esquema PROD para reinstalar desde cero.

**Versiones posteriores:**
1. Detener la API.
2. Restaurar `~/sige-cepa-backup-AAAAMMDD` y `~/sige-cepa-web-backup-AAAAMMDD`.
3. Si la versión aplicó migraciones, se puede hacer una de dos cosas:
    - `alembic downgrade <versión anterior>`, si la migración lo permite.
    - Que el DBA restaure el export de Data Pump tomado en el respaldo.
4. Levantar la API y verificar:
    - Los logs de nginx y de la API.
    - Que el dominio resuelve.
    - La conexión con Oracle (`/health` y el inicio de sesión).
    - La comunicación con SALUTEM (`run-salutem-sync.sh estado`).
    - El login SAML.

---

## 6.0 CONTACTOS

| Rol | Nombre | Para qué |
|---|---|---|
| Coordinación DTI del proyecto | [ver documento de DTI] | Coordinación del CAB y del paso a PROD |
| Jefe Unidad de Sistemas | [ver documento de DTI] | Aprobación de claves Oracle |
| Jefe Unidad de Plataformas | [ver documento de DTI] | Servidor, red, certificados |
| DBA | [ver documento de DTI] | Esquema Oracle PROD, claves, respaldos |
| Contraparte CEPA | María del Pilar García Zerene | Validación funcional y lista de usuarios |
| Proveedor (Kreante) | Darío Ramírez | Paquete de la versión, soporte del despliegue |
