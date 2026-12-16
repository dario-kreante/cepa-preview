# PASO A PRODUCCIÓN — SIGE-CEPA
## Procedimiento para Infraestructura (QA → PROD, posterior a CAB)

| | |
|---|---|
| Versión del documento | 1.1 (borrador) |
| Fecha | Diciembre 2026 (actualizado el 16-12-2026) |
| Versión a desplegar | **[PENDIENTE: etiqueta nueva en `main`, se crea al validar en QA]**, migración de BD 1650 (sin cambios de esquema). Es la versión del CAB (`cab-2026-12-09`: cierre de casos EPT; Lectura de PDF, Formularios dinámicos y Ventanas de proceso ocultos) más la carga inicial de pacientes desde SALUTEM sin los pacientes de prueba (punto 2.2, acordado con el CEPA el 16-12-2026) |
| Complementa a | *Manual de Instalación SIGE-CEPA* (los pasos técnicos detallados están en ese documento) |

> Los datos marcados **[PENDIENTE: …]** los tiene que entregar DTI o el CEPA antes de presentar en CAB.

## Descripción

Este documento describe los pasos para desplegar **SIGE-CEPA** (Sistema de Gestión del Centro de Psicología Aplicada) en el servidor de producción, a partir de la versión aprobada en QA.

## El sistema consta de los ambientes

1. **Base de datos PROD:** **[PENDIENTE: host / SID / esquema Oracle 19c]**
2. **Servidor productivo:** **[PENDIENTE: hostname e IP]**. Corre nginx, la API (uvicorn) y los procesos programados.
3. **Dominio productivo:** **[PENDIENTE: p. ej. `sige-cepa.utalca.cl`]**, con HTTPS.
4. **Integraciones externas:**
    - SALUTEM, API de solo lectura: **[PENDIENTE: URL de producción]**.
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
- **Servidor:** **[PENDIENTE]**
- **Puerto SSH:** 22
- **Protocolo:** SSH / SFTP
- **Usuario:** `segicepa`, con sudo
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
| API key de SALUTEM PROD | `SALUTEM_API_KEY` | **[PENDIENTE: responsable SALUTEM / CEPA]** |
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
| 1 | VM PROD con Debian 12, usuario `segicepa` con sudo, zona horaria America/Santiago | DTI / Infraestructura | **[PENDIENTE]** |
| 2 | Registro DNS del dominio productivo apuntando a la VM | DTI | **[PENDIENTE]** |
| 3 | Certificado SSL del dominio | DTI / Plataformas | **[PENDIENTE]** |
| 4 | Esquema Oracle PROD creado con los scripts de `ops/produccion/sql/` (punto 2.1) | DBA | **[PENDIENTE]** |
| 5 | Reglas de red: VM → Oracle (1521), VM → SALUTEM (443), VM → `idprovider.utalca.cl` (443), VM → relay SMTP (587) | DTI / Redes | **[PENDIENTE]** |
| 6 | SIGE registrado como Service Provider SAML en `idprovider.utalca.cl`, con la URL ACS de PROD | DTI | **[PENDIENTE]** |
| 7 | Credenciales de SALUTEM productivo | CEPA / SALUTEM | **[PENDIENTE]** |
| 8 | Relay SMTP y cuenta remitente (`cepa-alertas@utalca.cl` o la que se defina) | DTI | **[PENDIENTE]** |
| 9 | Paquete de la versión `sige-cepa-cab-2026-12-09.tar.gz`, con su checksum SHA-256 | Kreante | Se entrega con la aprobación del CAB |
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

**Se instala desde el paquete de la versión, no clonando la VM de QA.** La VM de QA lleva su `.env`, su alias TNS y su crontab apuntando a la base y a SALUTEM de QA, y además datos de prueba en los logs. Si se clonara, PROD podría quedar escribiendo en QA, o QA en PROD, sin que se note.

> Si Infraestructura prefiere clonar la VM de QA, como se hizo con DAFE, antes de arrancar cualquier servicio en el clon hay que hacer **obligatoriamente** los pasos 1.3 y 1.4. Además hay que **borrar** `~/sige-cepa/logs/*`, `~/.cepa-oracle-qa.pwd` y el respaldo de `.env` de QA.

### 1.1 Software base
Seguir el *Manual de Instalación*, secciones 3 y 4: nginx, uv, Python 3.12, Oracle Instant Client 19.26 y el alias TNS `CEPAPROD`.

### 1.2 Código
1. Copiar el paquete al servidor y comprobar su checksum:
   ```bash
   sha256sum sige-cepa-cab-2026-12-09.tar.gz   # debe coincidir con el entregado por Kreante
   ```
2. Descomprimirlo e instalar las dependencias (manual, sección 5).
3. Copiar el frontend a `/var/www/sige-cepa`.

### 1.3 Configuración (.env)
1. Crear `/home/segicepa/sige-cepa/backend/.env` a partir de `ops/produccion/config/backend.env` (manual, sección 6), con permisos 600.
2. Valores obligatorios en PROD: `ENTORNO=prod`, `DATABASE_URL` hacia `CEPAPROD`, `FRONTEND_URL` y `CORS_ORIGINS` con el dominio productivo, y un `JWT_SECRET` nuevo.
3. La clave Oracle la escribe DTI directamente en el servidor; no pasa por Kreante.
4. SALUTEM, SMTP y SAML: con los datos de producción de la tabla de credenciales.
5. Verificar que **ningún** valor apunte a QA:
   ```bash
   grep -inE 'qa|test|192\.168\.21\.202' ~/sige-cepa/backend/.env ~/opt/tns/tnsnames.ora
   ```
   El único resultado aceptable es `SALUTEM_BASE_URL`, **solo** si SALUTEM confirma que PROD usa esa misma URL.

### 1.4 nginx y HTTPS
Seguir el manual, sección 7: certificados en `/etc/nginx/ssl/`, sitio `sige-cepa`, `nginx -t` y `reload`.

### 1.5 Servicios
1. Crear y habilitar el servicio `sige-cepa-api` (manual, 8.3).
2. Comprobar que el puerto 8000 escucha **solo** en 127.0.0.1:
   ```bash
   ss -ltnp | grep 8000
   ```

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
    | b | `run-salutem-sync.sh backfill` | Trae las citas y atenciones de SALUTEM. Las de los pacientes de prueba (personas «SIN IDENTIFICACION») no se copian. |
    | c | `run-salutem-sync.sh pacientes --desde <FECHA> --simular` | Copia todas las personas de SALUTEM creadas desde `<FECHA>` y **solo cuenta** cuántos pacientes entrarían. No crea nada. El resultado se informa al CEPA antes de seguir. |
    | d | `run-salutem-sync.sh pacientes --desde <FECHA>` | Crea los pacientes (detalle abajo). Si se corta, se vuelve a lanzar y sigue donde quedó. |
    | e | Editar el `.env`: `SALUTEM_BORRADORES_DESDE=<fecha de hoy>` y reiniciar el servicio | Desde ese día, cada paciente nuevo en SALUTEM entra solo al SIGE. |
    | f | `run-salutem-sync.sh vincular --todo` y `run-salutem-sync.sh estado` | Vincula las atenciones con los pacientes y muestra el estado. |

    `<FECHA>`: **[PENDIENTE: primer día de uso de SALUTEM en el CEPA, p. ej. `2021-01-01` (CEPA)]**.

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

Instalar el crontab del usuario `segicepa` (manual, 8.4):
- Sincronización SALUTEM: caliente cada 5 minutos, tibia cada hora y fría una vez al día **[PENDIENTE: horario según disponibilidad de SALUTEM PROD]**.
- Job de alertas: de lunes a viernes a las 07:00.

**Activarlos solo después de la verificación del punto 4.0.**

---

## 4.0 VERIFICACIÓN POST-DESPLIEGUE

1. `https://[DOMINIO]` carga la pantalla de inicio de sesión con certificado válido, y `http://` redirige a `https://`.
2. `https://[DOMINIO]/health` responde HTTP 200.
3. El usuario de Coordinación inicia sesión y ve el dashboard.
4. El login institucional (SAML) devuelve al sistema autenticado.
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
1. Detener los servicios: `sudo systemctl stop sige-cepa-api` y comentar el crontab.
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
