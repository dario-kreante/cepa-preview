# Runbook — Sync SALUTEM (fase 1, solo lectura)

Diseño: `docs/superpowers/specs/2026-09-16-salutem-sync-fase1-design.md`.

## Qué hace
- Copia todo SALUTEM (empresa 96) a las tablas `salutem_persona`, `salutem_cita`, `salutem_atencion`.
- Vincula las atenciones con `ficha_clinica` por RUT y ventana del ingreso.
- Nunca escribe en SALUTEM (D12).

## Variables (`~/sige-cepa/backend/.env`)

| Variable | Valor en la VM | Nota |
|---|---|---|
| `SALUTEM_BASE_URL` | `https://api.salutem.cl/api/integraciones/salutem` (PROD) | QA: `https://qa.salutem.cl/...` |
| `SALUTEM_EMPRESA` | `96` | |
| `SALUTEM_API_KEY` | (clave de producción) | no versionar |
| `SALUTEM_SYNC_HABILITADO` | `true` | `false` apaga todo sin tocar el cron |
| `SALUTEM_SYNC_LLAMADAS_POR_SEG` | `2` | ajustar con el límite que confirme FabricApp |
| `SALUTEM_BACKFILL_DIAS_VACIOS` | `365` | |
| `SALUTEM_SYNC_LOG` | `/home/segicepa/sige-cepa/logs/salutem-sync.log` | rota a 5 × 10 MB; un archivo por modo, ver abajo |
| `SALUTEM_EXCLUIR_SIN_IDENTIFICACION` | PROD: `true` · QA: `false` | `true` = las personas «SIN IDENTIFICACION» (pacientes de prueba del CEPA) no se copian ni reciben paciente (16-12-2026) |
| `SALUTEM_ESPECIALIDADES_CONTROL` | (sin definir: usa el valor por defecto) | especialidades cuya atención "Atendido" crea un control médico, separadas por coma; por defecto las categorías médicas/psiquiátricas (QA-002, 22-10-2026): `Médico/a,Médico/a AT,Primera consulta médica AT,Primera consulta médica EP,Psiquiatría,Evaluación médica,Evaluación médica AT,Evaluación médica EP,Evaluación médica PIPT,Evaluación psiquiátrica,Consultoría Psiquiátrica`. Se compara sin tildes ni mayúsculas. Si el `.env` la define, manda sobre el default: borrarla o actualizarla. Tras cambiarla: reiniciar y `vincular --todo` |
| `SALUTEM_ESPECIALIDADES_ALERTA` | (sin definir: usa el valor por defecto) | atenciones médicas que no son control pero alertan licencia/receta; por defecto `Evaluación médica,Evaluación psiquiátrica` (con el default de control ya son control: la alerta va al control y no se duplica) |

## Puesta en marcha (una vez)
Requiere aprobación explícita de Darío, la clave de producción y el aviso a DTI.

1. Desplegar el backend con el procedimiento habitual (memoria `despliegue-vm-utalca`) y aplicar migraciones:
   `cd ~/sige-cepa/backend && LD_LIBRARY_PATH=$HOME/opt/instantclient_19_26 TNS_ADMIN=$HOME/opt/tns .venv/bin/alembic upgrade head`
2. `ops/` no viaja en el deploy (solo se copian `backend/` y el build del frontend), así que
   hay que copiar estos dos archivos aparte desde la máquina de desarrollo (macOS —
   `COPYFILE_DISABLE=1` evita que scp arrastre metadatos `._*`):
   ```
   COPYFILE_DISABLE=1 scp ops/vm/run-salutem-sync.sh ops/vm/crontab-salutem-sync.txt \
       segicepa@192.168.22.183:~/sige-cepa/
   ```
   Luego, ya en la VM: `chmod +x ~/sige-cepa/run-salutem-sync.sh`.
   Comparar sus `export` con los de `~/sige-cepa/run-api.sh`; deben coincidir.
3. Configurar las variables del `.env` con `SALUTEM_SYNC_HABILITADO=true` (todos los modos,
   incluido `vincular`, salen sin hacer nada si falta o está en `false`).
4. Probar: `~/sige-cepa/run-salutem-sync.sh estado` → JSON con `"atrasado": true`.
   Corrido a mano (con terminal) imprime directo; por cron, todo lo previo a que el script
   configure su log cae en `~/sige-cepa/logs/salutem-sync-cron.log`.
5. Carga inicial fuera de horario:
   `nohup ~/sige-cepa/run-salutem-sync.sh backfill > /dev/null 2>&1 &`
   Seguir con `tail -F ~/sige-cepa/logs/salutem-sync-backfill.log` (un archivo por modo; ver
   la sección de logs más abajo). Se puede cortar y relanzar: retoma (salta los días ya
   registrados), pero:
   - Una ejecución cortada (`kill`, `timeout`/SIGTERM, caída de la VM) no suelta el lease de
     la base: queda tomado hasta 30 minutos. Si se relanza antes, la nueva ejecución registra
     `omitida` y sale con código 0 sin hacer nada. Esperar 30 minutos desde el corte antes de
     relanzar; si hay dudas, revisar con `run-salutem-sync.sh estado` (y el log del modo) que
     el relanzamiento no haya quedado como `omitida`.
   - Cada relanzamiento vuelve a barrer los 180 días futuros (~14 min a 2 llamadas/s) antes
     de seguir con el pasado.
6. Al terminar, revisar el log: primer día con datos, días con error y la advertencia de
   "atenciones anteriores" (si aparece, relanzar con `--desde` más antiguo).
   Sin `--desde`, lo normal es que el backfill termine porque SALUTEM rechaza las fechas
   antiguas: el log muestra `BackfillAbortadoError` con la fecha D donde abortó, y en ese
   caso **no** corrieron la verificación por persona ni la vinculación. Relanzar con
   `--desde` = D + 1 día (los días ya registrados se saltan) para que ambas se ejecuten.
7. Instalar el cron de forma idempotente (usar rutas absolutas, no relativas al checkout):
   ```
   crontab -l > ~/crontab-backup-$(date +%F).txt
   crontab -l | grep -v 'run-salutem-sync' > /tmp/ct.salutem
   cat ~/sige-cepa/crontab-salutem-sync.txt >> /tmp/ct.salutem
   crontab /tmp/ct.salutem
   crontab -l
   ```
   El `grep -v` también descarta los comentarios del fragmento porque todos incluyen la
   marca `run-salutem-sync` — por eso se puede volver a correr este bloque sin duplicar
   entradas (por ejemplo tras editar `crontab-salutem-sync.txt` y copiarlo de nuevo).

   Para revertir: `crontab -l | grep -v 'run-salutem-sync' | crontab -` (o restaurar el
   backup hecho en la primera línea de este paso 7 con
   `crontab ~/crontab-backup-<fecha>.txt`).

## Logs
- Cada modo escribe su propio archivo, derivado de `SALUTEM_SYNC_LOG`: con
  `salutem-sync.log` configurado, `caliente` cae en `salutem-sync-caliente.log`, `backfill`
  en `salutem-sync-backfill.log`, etc. Es así para que dos modos corriendo a la vez no
  compitan por rotar el mismo archivo. Seguirlos con `tail -F` (no `-f`): rota por tamaño
  y `-F` reabre el archivo nuevo en vez de quedarse mirando el inodo viejo.
- `~/sige-cepa/logs/salutem-sync-cron.log` es aparte: solo recibe lo que revienta antes de
  que el script logre configurar su log por modo (crashes, tracebacks). Revisarlo de vez en
  cuando y truncarlo si crece: `: > ~/sige-cepa/logs/salutem-sync-cron.log`.
- El lock de cada modo (`flock`, para que no se apilen dos ejecuciones del mismo) vive en
  `~/sige-cepa/logs/.salutem-sync-<modo>.lock`.

## Límites de uso de SALUTEM
FabricApp bloquea la integración completa si se superan (pasó en PROD el 22-12-2026: desde ese
momento toda llamada responde `SIN_INTEGRACION_CONFIGURADA` hasta que ellos la reactivan). Los
límites de su anexo, para lo que usa el SIGE:

| Consulta | 08:01–18:00 | 18:01–08:00 |
|---|---|---|
| Listado de citas, datos de una persona, atenciones o archivos de una persona | 5/min | 5/s |
| Detalle de una atención, contenido de un archivo | 1/min | 300/min |
| Personas creadas por fecha | 1 cada 10 min | 1 cada 10 min |

- Los aplica el cliente HTTP (`app/integrations/salutem/limites.py`), así que ninguna llamada se
  los salta. La API y el cron comparten los turnos en `~/sige-cepa/logs/salutem-limites.json`
  (`SALUTEM_LIMITES_ARCHIVO` para moverlo; no a `/tmp`, que en PROD es privado de la API).
- Se aplican solos, salvo contra `qa.salutem.cl`. `SALUTEM_LIMITES=true|false` lo fuerza.
- **De día** (07:55 a 18:05, con margen) la `caliente` corre cada 10 minutos y tarda casi 10: personas
  creadas hoy, citas creadas hoy y citas de hoy en cada ciclo; los otros días de -7..+14 se
  reparten por turnos y se completan en unas 2 horas. Las atenciones entran de a una por minuto.
- **De noche** corren la ventana completa, la `tibia` y la `fria`. `tibia`, `fria` y `backfill` no
  parten de día; si los alcanza la mañana se cortan y quedan con `estado = error`.
- `pacientes` pide un día de personas cada 10 minutos: 60 días son unas 10 horas.
- En pantalla, abrir dos documentos de SALUTEM en el mismo minuto de día muestra cuántos segundos
  esperar.

Con los límites activos, esto reemplaza los tiempos de la sección siguiente.

## Operación diaria
- Estado: `~/sige-cepa/run-salutem-sync.sh estado` o `GET /api/v1/salutem/sync/estado` (Coordinación).
- `atrasado: true` → revisar `~/sige-cepa/logs/salutem-sync-caliente.log` y la última ejecución con `estado = error`.
- `con_errores` → la ejecución terminó pero algo quedó sin traer: un día rechazado por
  SALUTEM, un registro puntual rechazado (una cita, persona o atención), o un error de
  vinculación. El detalle está en el campo `error` de esa ejecución. La ventana siguiente
  lo reintenta. Solo una credencial rechazada o SALUTEM caído tras los reintentos detienen
  la ejecución (`estado = error`).
- La `caliente` copia las personas creadas hoy y barre las citas creadas hoy y las de -7..+14 días
  (208 llamadas, 5/11/2026); la `tibia` copia las personas creadas en la última semana. Una persona
  nueva genera su paciente borrador aunque todavía no tenga citas. El
  CEPA espera ver en SIGE en 5 minutos lo que hace en SALUTEM. Un cambio fuera de ese rango espera
  a la `tibia` o a la `fria`. Si una `caliente` tarda más de 5 minutos, la siguiente queda `omitida`:
  en ese caso, achicar `CALIENTE_DIAS_ATRAS` y `CALIENTE_DIAS_ADELANTE` en `incremental.py`.
- Cada noche la `fria` (~35–40 min) tiene el lease: entre ~03:30 y 04:15 las `caliente`
  quedan `omitida` y `estado` puede mostrar `atrasado: true`. Es esperado; si sigue atrasado
  pasadas las 04:30, revisar.
- Revincular todo tras cambiar la regla de ventana: `run-salutem-sync.sh vincular --todo`
  (también requiere `SALUTEM_SYNC_HABILITADO=true`). Hazlo también después de desplegar un
  cambio en cómo se arman fichas o controles desde la copia.
  Corrido a mano, `vincular` imprime el resultado en la consola. Si el cron tiene el lease,
  reintenta cada 20 s hasta 5 minutos (`--esperar N` para cambiar el límite, `0` para no
  esperar). Si no lo consigue, avisa "omitido" y sale con código 3: no vinculó nada. `backfill`
  omitido por lease también sale con 3. Los modos del cron siguen saliendo con 0.

## Límites conocidos
- Una atención borrada en SALUTEM con fecha de más de 30 días atrás no se detecta en la
  operación diaria (la `fria` relee solo el último mes): solo la marca una nueva
  verificación de backfill.
- Achicar la ventana de un ingreso o corregir el RUT de un paciente no desvincula las fichas
  ya vinculadas. Las fichas que correspondan tras corregir un RUT sí se vinculan en la `fria`
  de esa noche.

## Apagar
`SALUTEM_SYNC_HABILITADO=false` en el `.env`. El cron sigue corriendo pero cada ejecución
(incluida `vincular`) sale sin hacer nada.
Para retirar del todo: `crontab -l | grep -v 'run-salutem-sync' | crontab -`.

## Validación en QA (antes de producción)

Hecha el 2026-09-16 contra `qa.salutem.cl`, empresa 96, con una BD Postgres local (`cepa_salutem_qa`). Solo lectura.

| Verificación | Resultado |
|---|---|
| `obtener_persona` por `persona_id` | ✅ Devuelve la persona; coincide con `resolver_persona` por RUT |
| Estabilidad del hash (dos barridos seguidos de 2025-01-22) | ✅ Vuelta 1: 52 citas, 141 registros nuevos, 98 llamadas. Vuelta 2: 0 nuevos, 0 cambiados, 9 llamadas. `CAMPOS_VOLATILES` queda vacío |
| Re-lectura de atenciones (`refrescar_atenciones`) | ✅ 0 cambios falsos |
| Atenciones fuera del estado Atendido | ✅ Ninguna en la muestra (5 Anuladas, 3 No Asiste; sin citas en otros estados ese día). `ESTADOS_CON_ATENCION` queda solo Atendido. Muestra chica: revisar en producción |
| `backfill --desde 2026-09-01` | ✅ `ok`, 196 días (180 futuros), 2.808 llamadas en 26 min (~1,8 llamadas/s efectivas). El rango no tenía citas; la verificación por persona recuperó 999 atenciones históricas (2023-02-16 a 2026-01-21) |
| `caliente` | ✅ `ok`, 27 llamadas en 40 s |
| Vinculación con un paciente CEPA de prueba (RUT de una persona de QA, ingreso desde 2023-01-01) | ✅ 78 atenciones → 78 fichas; segunda vinculación completa: 0 nuevas, 0 actualizadas |
| `estado` | ✅ `atrasado: false`, 0 atenciones pendientes |

Hallazgo corregido: el aviso de "atenciones anteriores" comparaba contra el primer día con citas y no se emitía si el rango barrido no tenía ninguna (caso de este backfill). Ahora compara contra el primer día barrido.

Estimaciones para producción: la API responde ~0,5–0,6 s por llamada, así que el ritmo real ronda 1,8 llamadas/s aunque el límite configurado sea 2. En QA los datos llegan hasta 2026-01-21, más de 7 meses sin citas: en producción conviene revisar el log del backfill por si se detiene antes de la historia real, y apoyarse en la verificación por persona.

## Biblioteca de archivos y alertas de licencia/receta (2026-10)

- El ciclo `caliente`, después de vincular, lista `/personas-archivos` de las personas con un
  control de los últimos 7 días y guarda solo la metadata en `salutem_archivo` (migración 1320).
  El contenido nunca se copia: el botón "Ver" lo pide a SALUTEM al abrirlo.
- La vinculación crea las alertas `licencia_en_control` y `receta_en_control` (una por control y
  tipo; solo controles de los últimos 14 días). Se apagan en `/config-alertas`.
- La API de SALUTEM no informa carpeta ni cita del archivo: se unen al control por fecha.
- `receta_en_control` también se activa con un campo de selección con «receta» en el nombre
  marcado «Sí» (cualquier sección). La API no entrega adendum (ni en la doc ni en las atenciones
  copiadas): las correcciones de un adendum se hacen a mano en SIGE y el sync no las pisa.
- En QA los archivos antiguos llegan con `archivo_base64` vacío; los subidos recientemente sí traen
  contenido.
- Despliegue: aplicar la migración (`alembic upgrade head`) antes de reiniciar la API y el cron.
- La migración 1320 crea `salutem_archivo` con los índices `ix_salutem_archivo_persona_id` y
  `ix_salutem_archivo_fecha` (Oracle limita los identificadores a 30 caracteres).
- Las alertas solo salen cuando el control se crea o su atención cambia: la primera `fria` tras el
  despliegue no genera alertas de controles que ya existían y no cambiaron.
- Cuánto tarda una alerta: SALUTEM no avisa cambios, así que una edición se detecta al volver a
  leer la atención. La `caliente` (cada 5 min) relee los controles médicos (especialidades de
  `SALUTEM_ESPECIALIDADES_CONTROL`) de hoy y ayer; la `tibia` (cada hora, a los :07) relee todas
  las atenciones de los últimos 7 días. Una licencia o receta agregada hoy o ayer alerta en ~5 min;
  una editada en un control más antiguo, en hasta una hora.
- Orden recomendado: correr `alembic upgrade head` primero en la Oracle de QA (segicepa-qa, BD
  CEPAQA) y recién después en dev y prod.

## Pacientes borrador pendientes de folio (2026-10)

- Qué hace: al final de cada ciclo del sync (después de la vinculación), las personas de SALUTEM
  con una atención Atendida desde la fecha de corte y que no tienen paciente en el SIGE pasan a ser
  pacientes **borrador** (`estado_registro = pendiente_folio`, origen SALUTEM). Un borrador no tiene
  ingreso ni folio; no aparece en Ingresos.
- `SALUTEM_BORRADORES_DESDE` (fecha ISO `AAAA-MM-DD`): vacía = apagado, no se crea ningún borrador.
  En cada VM configurarla con el día de activación en `~/sige-cepa/backend/.env`. No poner una
  fecha de corte pasada con mucha historia: cada persona atendida desde esa fecha y sin paciente
  se convertiría en borrador de golpe. Si el valor es
  inválido, el error queda en la bitácora del sync, no se crea ningún borrador y el ciclo sigue.
- Migración 1330 (`paciente`): aplicarla **primero en la Oracle de QA** (segicepa-qa, BD CEPAQA) y
  recién después en dev. El código y la migración 1330 van juntos: el modelo `Paciente` ya incluye
  las columnas nuevas, así que sin la migración falla **toda** consulta a paciente (no solo el
  paso de borradores).
- En las VMs solo pueden generar borrador las personas de `SALUTEM_SYNC_PERSONAS_PERMITIDAS`, porque
  esa lista limita qué personas se copian desde SALUTEM.
- Completar: un administrativo o coordinador registra el folio desde la ficha del paciente (botón
  "Completar registro", en la pantalla "Pendientes de folio"). Eso crea el ingreso y el paciente pasa
  a `completo`. Si el RUT ya existe en otro paciente, el sistema responde con conflicto y el borrador
  sigue pendiente. Las atenciones del paciente se unen en el siguiente ciclo de vinculación.
- Descartar: si la persona no es un caso del CEPA, se descarta con un motivo (1 a 300 caracteres).
  El borrador queda guardado como `descartado` y el sync nunca lo vuelve a crear. Solo
  administrativos y coordinadores pueden descartar; el auditor ve la señal "Falta folio" pero no la
  lista.
- Alerta `paciente_pendiente_folio` ("Paciente nuevo pendiente de folio"): sale por cada borrador,
  sin profesional asignado, y la ven administrativos y coordinación. Viene encendida por defecto y se
  apaga en `/config-alertas`; con la alerta apagada el borrador se crea igual. Se resuelve sola al
  completar o descartar.
- Limitaciones conocidas de pacientes sin RUT: un borrador completado puede quedar sin RUT. El
  reporte de auditoría y sus vistas lo muestran con "—". Pero el alta de reintegro
  (`CasoReintegroCreate.rut`) y la de EPT (`rut_trabajador`) exigen RUT, y el pull manual de la
  ficha clínica busca a la persona por RUT (`resolver_persona(rut)`), por lo que con RUT nulo
  devuelve vacío. La vinculación automática sí funciona, porque usa `salutem_persona_id`.

## Carga inicial de pacientes y pacientes de prueba (paso a producción, 16-12-2026)

- Acuerdo con el CEPA: PROD parte en cero (no se migra nada de QA) y los pacientes entran directo
  desde SALUTEM. Los pacientes de prueba del CEPA son las personas «SIN IDENTIFICACION»
  (`tipoIdentificacion`, identificación `sin_id_<n>`); los reales traen RUT, RUT provisorio o pasaporte.
- `SALUTEM_EXCLUIR_SIN_IDENTIFICACION=true` (solo PROD): el barrido no guarda las citas ni las
  atenciones de esas personas (si ya estaban en la copia, las borra), la verificación del backfill no
  pide su historia y nunca generan paciente borrador. La persona sí queda en `salutem_persona`: así
  se sabe que es de prueba sin volver a pedirla. En QA va en `false` porque ahí se prueba con ellas.
- Modo `pacientes --desde AAAA-MM-DD [--meses 2] [--simular]` (manual, toma el lease):
  1. Copia todas las personas de SALUTEM por día de creación desde `--desde` (`GET /personas`, un día
     por llamada). Cada día cerrado queda en `salutem_sync_dia` con `tipo = 3`: relanzado, sigue donde
     quedó. Aborta tras 7 días seguidos sin respuesta.
  2. Crea un paciente (origen SALUTEM, auditado) por persona sin paciente, salvo las SIN
     IDENTIFICACION con la exclusión activa. Última actividad = la fecha más reciente entre sus
     atenciones, sus citas vigentes (incluidas las futuras) y su creación en SALUTEM. Dentro de los
     últimos `--meses`: `pendiente_folio` con alerta. Fuera: `historico`, sin alerta y sin ingreso.
  3. `--simular` copia las personas pero no crea pacientes: solo informa los conteos.
- Un paciente `historico` con una atención o una cita vigente con fecha desde
  `SALUTEM_BORRADORES_DESDE` pasa a `pendiente_folio` con su alerta, en el ciclo siguiente del sync
  (auditado como UPDATE `historico → pendiente_folio`). También se le puede crear el ingreso directo
  desde la ficha.
- Orden en PROD: ver el documento de paso a producción, punto 2.2. `SALUTEM_BORRADORES_DESDE` queda
  vacía durante la carga y se completa con la fecha del día de la carga al terminarla.

