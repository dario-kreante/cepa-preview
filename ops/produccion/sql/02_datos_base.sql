-- SIGE-CEPA — datos base
-- Esquema: UTCEPA01 · versión de la base: 1650 · generado el 04-12-2026
-- Generado con ops/produccion/generar_sql.py a partir de las migraciones de Alembic.
-- No editar a mano: si cambia una migración, se vuelve a generar.

SET DEFINE OFF
SET SQLBLANKLINES ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

UPDATE UTCEPA01.control_medico SET estado_reca = NULL WHERE estado_reca IN ('pendiente', 'aprobado', 'rechazado', 'en_proceso')
/

INSERT INTO UTCEPA01.salutem_sync_lease (nombre, dueno, vence_en) VALUES ('salutem', NULL, TO_DATE('2000-01-01 00:00:00', 'YYYY-MM-DD HH24:MI:SS'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('vencimiento_licencia', 3, 1, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('plazo_ept', 5, 1, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('plazo_isl', 5, 1, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('receta_por_renovar', 5, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('oda_por_vencer', 7, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('control_medico', 7, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('consentimiento_pendiente', 30, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.261977', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-01-01', 'YYYY-MM-DD'), 'Año Nuevo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-04-03', 'YYYY-MM-DD'), 'Viernes Santo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-04-04', 'YYYY-MM-DD'), 'Sábado Santo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-05-01', 'YYYY-MM-DD'), 'Día Nacional del Trabajo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-05-21', 'YYYY-MM-DD'), 'Día de las Glorias Navales')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-06-21', 'YYYY-MM-DD'), 'Día Nacional de los Pueblos Indígenas (provisorio)')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-06-29', 'YYYY-MM-DD'), 'San Pedro y San Pablo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-07-16', 'YYYY-MM-DD'), 'Día de la Virgen del Carmen')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-08-15', 'YYYY-MM-DD'), 'Asunción de la Virgen')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-09-18', 'YYYY-MM-DD'), 'Independencia Nacional')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-09-19', 'YYYY-MM-DD'), 'Día de las Glorias del Ejército')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-10-12', 'YYYY-MM-DD'), 'Encuentro de Dos Mundos')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-10-31', 'YYYY-MM-DD'), 'Día de las Iglesias Evangélicas y Protestantes')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-11-01', 'YYYY-MM-DD'), 'Día de Todos los Santos')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-12-08', 'YYYY-MM-DD'), 'Inmaculada Concepción')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2026-12-25', 'YYYY-MM-DD'), 'Navidad')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-01-01', 'YYYY-MM-DD'), 'Año Nuevo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-03-26', 'YYYY-MM-DD'), 'Viernes Santo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-03-27', 'YYYY-MM-DD'), 'Sábado Santo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-05-01', 'YYYY-MM-DD'), 'Día Nacional del Trabajo')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-05-21', 'YYYY-MM-DD'), 'Día de las Glorias Navales')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-06-21', 'YYYY-MM-DD'), 'Día Nacional de los Pueblos Indígenas (provisorio)')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-06-28', 'YYYY-MM-DD'), 'San Pedro y San Pablo (trasladado; provisorio)')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-07-16', 'YYYY-MM-DD'), 'Día de la Virgen del Carmen')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-08-15', 'YYYY-MM-DD'), 'Asunción de la Virgen')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-09-18', 'YYYY-MM-DD'), 'Independencia Nacional')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-09-19', 'YYYY-MM-DD'), 'Día de las Glorias del Ejército')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-10-11', 'YYYY-MM-DD'), 'Encuentro de Dos Mundos (trasladado; provisorio)')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-10-31', 'YYYY-MM-DD'), 'Día de las Iglesias Evangélicas y Protestantes')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-11-01', 'YYYY-MM-DD'), 'Día de Todos los Santos')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-12-08', 'YYYY-MM-DD'), 'Inmaculada Concepción')
/

INSERT INTO UTCEPA01.festivo (fecha, descripcion) VALUES (TO_DATE('2027-12-25', 'YYYY-MM-DD'), 'Navidad')
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (1, 10, '1-10', 1, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (11, 20, '11-20', 2, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (21, 30, '21-30', 3, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (31, 40, '31-40', 4, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (41, 50, '41-50', 5, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (51, 60, '51-60', 6, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (61, 70, '61-70', 7, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (71, 80, '71-80', 8, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (81, 90, '81-90', 9, 1, 1)
/

INSERT INTO UTCEPA01.gaf_tramo (desde, hasta, etiqueta, orden, activo, provisorio) VALUES (91, 100, '91-100', 10, 1, 1)
/

UPDATE UTCEPA01.licencia_medica SET eeag_gaf_tramo = (
        SELECT t.etiqueta FROM UTCEPA01.gaf_tramo t
        WHERE licencia_medica.eeag_gaf BETWEEN t.desde AND t.hasta
    )
    WHERE eeag_gaf IS NOT NULL AND eeag_gaf_tramo IS NULL
/

UPDATE UTCEPA01.control_medico SET gaf_tramo = (
        SELECT t.etiqueta FROM UTCEPA01.gaf_tramo t
        WHERE control_medico.gaf BETWEEN t.desde AND t.hasta
    )
    WHERE gaf IS NOT NULL AND gaf_tramo IS NULL
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('gaf_licencia', 30, 0, 0, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.265553', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.profesional (nombre, origen, activo, created_at) SELECT DISTINCT control_medico.medico_tratante, 'SALUTEM' AS anon_1, 1 AS anon_2, CURRENT_TIMESTAMP AS current_timestamp_1 
FROM UTCEPA01.control_medico 
WHERE control_medico.origen = 'SALUTEM' AND control_medico.medico_tratante != 'Sin profesional informado'
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('inasistencia', 0, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.270374', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

UPDATE UTCEPA01.alerta_notif SET usuario_id=NULL WHERE alerta_notif.usuario_id IS NOT NULL AND alerta_notif.estado IN ('pendiente', 'leida')
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('posible_encuadre', 0, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.271523', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('cita_fuera_de_oda', 30, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.272144', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('plazo_insumos_ept', 0, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.272630', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('reca_por_solicitar', 5, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.276781', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('proyeccion_reintegro', 0, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.276785', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

UPDATE UTCEPA01.cita SET estado = 'recepcionada' WHERE estado = 'agendada' AND salutem_cita_id IN (SELECT cita_id FROM UTCEPA01.salutem_cita WHERE estado_id = 8)
/

INSERT INTO UTCEPA01.ingreso_cierre (ingreso_id, motivo_cierre, fecha_cierre, cerrado_por, cerrado_en) SELECT id, motivo_cierre, CAST(fecha_cierre AS DATE), COALESCE(cierre_usuario, 'sistema'), fecha_cierre FROM UTCEPA01.ingreso WHERE estado = 'cerrado' AND motivo_cierre IS NOT NULL AND fecha_cierre IS NOT NULL
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('pendiente_remitir_isl', 7, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.280601', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

UPDATE UTCEPA01.config_alerta SET dias = 15 WHERE tipo = 'reca_por_solicitar' AND dias = 5
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('3073', 'ALPRAZOLAM 0.5MG. CAJA 30 COMP.', 'ALPRAZOLAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'TRANQUILIZANTES', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('9784', 'AMITRIPTILINA 25MG. CAJA 24 COMP.', 'AMITRIPTILINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94889', 'NUMAX XL 150 MG X 60 COMP.REC', 'ANFEBUTAMONA', 'B', 'BIOEQUIVALENTE', 'NUMAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('76440', 'BUTRINO 150 MG CAJA 30 COMP.REC.L.P', 'ANFEBUTAMONA (BUPROPION)', 'B', 'BIOEQUIVALENTE', 'BUTRIN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('91672', 'BUTRINO 150MG TABL RECU XL X30 COMP', 'ANFEBUTAMONA CLORHIDRATO (BUPROPION)', 'B', 'BIOEQUIVALENTE', 'BUTRINO XL', 'OTRAS DROGAS DEL SNC', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('91675', 'BUTRINO XL 300MG X 30 COMPRIMIDOS LP', 'ANFEBUTAMONA CLORHIDRATO (BUPROPION)', 'B', 'BIOEQUIVALENTE', 'BUTRINO XL', 'OTRAS DROGAS DEL SNC', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90584', 'NUMAX XL 150 MG X 30 COMP.REC', 'ANFEBUTAMONA CLORHIDRATO (BUPROPION)', 'B', 'BIOEQUIVALENTE', 'NUMAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('88437', 'ARIPIPRAZOL 10 MG 30 COMP', 'ARIPIPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90352', 'ARIPIPRAZOL 10 MG 30 COMP', 'ARIPIPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('89243', 'ARIPIPRAZOL 15 MG 30 COMP', 'ARIPIPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94440', 'ARIPIPRAZOL 10 MG 30 COMP', 'ARIPIPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94441', 'ARIPIPRAZOL 15 MG 30 COMP', 'ARIPIPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('45268', 'CICLOBENZAPRINA 10MG. CAJA 20 COMP.REC.', 'CICLOBENZAPRINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'RELAJANTES MUSCULARES DE ACCION CENTRAL', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('46511', 'CITALOPRAM 20MG. CAJA 30 COMP.', 'CITALOPRAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MINTLAB CO SA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94435', 'CITALOPRAM 20MG X 30 COMP REC BE', 'CITALOPRAM BROMHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87702', 'CITALOPRAM 20MG. CAJA 30 COMP.', 'CITALOPRAM BROMHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('69944', 'CLONAZEPAM 0,5 CAJA 30 COMP.', 'CLONAZEPAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('69943', 'CLONAZEPAM 2MG. CAJA 30 COMP.', 'CLONAZEPAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90399', 'CLONAZEPAM 2MG. CAJA 30 COMP.', 'CLONAZEPAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'INTERPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('74211', 'BETIS CLOTIAZEPAM 10MG.CAJA 30 COMP.REC.', 'CLOTIAZEPAM', 'N', 'MARCA', 'BETIS', 'ANTIEPILEPTICOS', 'SYNTHON')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('74212', 'BETIS CLOTIAZEPAM 5MG.CAJA 30 COMP.REC.', 'CLOTIAZEPAM', 'N', 'MARCA', 'BETIS', 'ANTIEPILEPTICOS', 'SYNTHON')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79973', 'DILASEDAN 10 MG. CAJA 30 COMP.', 'CLOTIAZEPAM', 'B', 'BIOEQUIVALENTE', 'DILASEDAN', 'ANTIEPILEPTICOS', 'BAGO')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87293', 'DILASEDAN 5MG 30COMP', 'CLOTIAZEPAM', 'B', 'BIOEQUIVALENTE', 'DILASEDAN', 'ANTIEPILEPTICOS', 'BAGO')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('75818', 'PLANIDEN ODT 10MG. 30 COMP. DISPERSABLES', 'CLOTIAZEPAM', 'N', 'MARCA', 'PLANIDEN', 'ANTIEPILEPTICOS', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('75816', 'PLANIDEN ODT 5MG. 30COMP. DISPERSABLES', 'CLOTIAZEPAM', 'N', 'MARCA', 'PLANIDEN', 'ANTIEPILEPTICOS', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78701', 'NEUROVAL CD 10 MG 30COMP. DISPERSABLES', 'CLOTIAZEPAM', 'B', 'BIOEQUIVALENTE', 'NEUROVAL', 'ANTIEPILEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78702', 'NEUROVAL CD 5MG. 30 COMP. DISPERSABLES', 'CLOTIAZEPAM', 'B', 'BIOEQUIVALENTE', 'NEUROVAL', 'ANTIEPILEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83890', 'ZUBAM ODT 10MG 30COMP', 'CLOTIAZEPAM', 'B', 'BIOEQUIVALENTE', 'ZUBAM ODT', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83879', 'ZUBAM ODT 5MG 30COMP', 'CLOTIAZEPAM', 'N', 'MARCA', 'ZUBAM ODT', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('85119', 'FAPRIS 100 MG CAJA 30COMP', 'DESVENLAFAXINA', 'B', 'BIOEQUIVALENTE', 'FAPRIS', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('85160', 'FAPRIS 50 MG CAJA 30COMP', 'DESVENLAFAXINA', 'B', 'BIOEQUIVALENTE', 'FAPRIS', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86857', 'DESLAFAX 100 MG 30COMP REC', 'DESVENLAFAXINA SUCCINATO', 'B', 'BIOEQUIVALENTE', 'DESLAFAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GADOR FARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86858', 'DESLAFAX 50 MG 30COMP REC', 'DESVENLAFAXINA SUCCINATO', 'B', 'BIOEQUIVALENTE', 'DESLAFAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GADOR FARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('2380', 'DIAZEPAM 10MG. CAJA 20 COMP.', 'DIAZEPAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'TRANQUILIZANTES', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86680', 'DULOXETINA 30MG. 28CAP', 'DULOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82654', 'DULOXETINA 30MG. CAJA 30CAP.', 'DULOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82653', 'DULOXETINA 60MG. CAJA 30CAP.', 'DULOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86453', 'DULOXETINA 60MG. CAJA 30CAP.', 'DULOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('80790', 'ESC 10MG CAJA 30COMP REC', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'ESC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('92612', 'ESC 15MG X 30 COMP REC', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'ESC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('80791', 'ESC 20MG CAJA 30COMP REC', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'ESC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('60229', 'ESCITALOPRAM 10MG. CAJA 30 COMP. REC.', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79491', 'ESCITAVITAE 10MG. CAJA 28 COMP.REC', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'ESCITAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79492', 'ESCITAVITAE 20MG. CAJA 28 COMP.REC', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'ESCITAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87296', 'ESCITALOPRAM 20 MG 30COMP', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90386', 'ESCITALOPRAM 20 MG 30COMP', 'ESCITALOPRAM OXALATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'PHARMATECH CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87709', 'ESOMEPRAZOL 20MG. CA.30 CAP.GRAN.REC.E.', 'ESOMEPRAZOL MAGNESICO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('69728', 'ESOMEPRAZOL 20MG. CA.30 CAP.GRAN.REC.E.', 'ESOMEPRAZOL MAGNESICO TRIHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('69729', 'ESOMEPRAZOL 40MG. CA.30 CAP.GRAN.REC.E.', 'ESOMEPRAZOL MAGNESICO TRIHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87731', 'ESOMEPRAZOL 40MG. CA.30 CAP.GRAN.REC.E.', 'ESOMEPRAZOL MAGNESIO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94439', 'ESZOPICLONA BE 3 MG 30 COMPRIMIDOS REC', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'HIPNOTICOS / SEDANTES', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90533', 'ESZOPICLONA BE 3 MG 30 COMPRIMIDOS REC', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'HIPNOTICOS / SEDANTES', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('70906', 'NIRVAN 2MG. CAJA 40 COMP. REC.', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'NIRVAN', 'HIPNOTICOS / SEDANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('71070', 'NIRVAN 3MG. CAJA 40 COMP. REC.', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'NIRVAN', 'HIPNOTICOS / SEDANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('62915', 'VALNOC 2 MG 30 COMPRECUBIERTOS', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'VALNOC', 'HIPNOTICOS / SEDANTES', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('62914', 'VALNOC 3 MG 30 COMP.RECUBIERTOS', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'VALNOC', 'HIPNOTICOS / SEDANTES', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('66290', 'ZOPINOM 3MG X 30 COMPRIMIDOS REC', 'ESZOPICLONA', 'B', 'BIOEQUIVALENTE', 'ZOPINOM', 'HIPNOTICOS / SEDANTES', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('13032', 'FLUOXETINA 20MG. CAJA 20 COMP.', 'FLUOXETINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('40701', 'ACTAN 20MG. CAJA 30 CAP.', 'FLUOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ACTAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('9790', 'ACTAN 20MG. CAJA 60 CAP.', 'FLUOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ACTAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('1114', 'SOSTAC 20MG.CAJA 30 COMP.', 'FLUOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SOSTAC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('1205', 'SOSTAC 20MG.CAJA 60 COMP.', 'FLUOXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SOSTAC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('74628', 'HALOPERIDOL 1MG. CAJA 30COMP.', 'HALOPERIDOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'SYNTHON')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('74629', 'HALOPERIDOL 5MG. CAJA 20COMP.', 'HALOPERIDOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'SYNTHON')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86366', 'LAMOTRIGINA 100MG. CAJA 30 COMP', 'LAMOTRIGINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'INTERPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82236', 'LAMOTRIGINA 100MG. CAJA 30 COMP. DISPER.', 'LAMOTRIGINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82234', 'LAMOTRIGINA 25MG. CAJA 30COMP. DISPER.', 'LAMOTRIGINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86365', 'LAMOTRIGINA 50 MG. CAJA 30 COMP', 'LAMOTRIGINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'INTERPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82235', 'LAMOTRIGINA 50 MG. CAJA 30 COMP. DISPER.', 'LAMOTRIGINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIEPILEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('44611', 'LANSOPRAZOL 30 MG. CAJA 30 COMP.', 'LANSOPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'OPKO CHILE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84404', 'LANSOPRAZOL 30 MG. CAJA 30 COMP.', 'LANSOPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('2874', 'LORAZEPAM 2MG. CAJA 30 COMP.', 'LORAZEPAM', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'TRANQUILIZANTES', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('22024', 'MELATONINA 3MG.30CAP.', 'MELATONINA', 'N', 'MARCA', 'FARMACIAS AHUMADA', 'ANSIOLITICOS , SEDANTES, HIPONOTICOS', 'ARAMA NATURAL PROD. DIST. LTDA.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('37190', 'CIBLEX 15MG. CAJA 30 COMP. REC.', 'MIRTAZAPINA', 'B', 'BIOEQUIVALENTE', 'CIBLEX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LAFI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('21557', 'CIBLEX 30MG. CAJA 30 COMP. REC.', 'MIRTAZAPINA', 'B', 'BIOEQUIVALENTE', 'CIBLEX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LAFI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('37952', 'DIVARIL 30MG. CAJA 30 COMP. REC.', 'MIRTAZAPINA', 'B', 'BIOEQUIVALENTE', 'DIVARIL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94680', 'MIRTAVITAE 15MG 30 COMP REC', 'MIRTAZAPINA', 'B', 'BIOEQUIVALENTE', 'MIRTAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94685', 'MIRTAVITAE 30MG 30 COMP REC', 'MIRTAZAPINA', 'B', 'BIOEQUIVALENTE', 'MIRTAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('48335', 'ALERTEX 100MG. CAJA 30 COMP.', 'MODAFINILO', 'B', 'BIOEQUIVALENTE', 'ALERTEX', 'PSICOESTIMULANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('48620', 'ALERTEX 200MG. CAJA 30 COMP.', 'MODAFINILO', 'B', 'BIOEQUIVALENTE', 'ALERTEX', 'PSICOESTIMULANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('38381', 'MENTIX 100MG. CAJA 30 COMP.', 'MODAFINILO', 'B', 'MARCA', 'MENTIX', 'PSICOESTIMULANTES', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('44704', 'MENTIX 200MG. CAJA 30 COMP.', 'MODAFINILO', 'B', 'BIOEQUIVALENTE', 'MENTIX', 'PSICOESTIMULANTES', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('49680', 'OMEPRAZOL 20MG. CAJA 60 CAP.', 'OMEPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('91499', 'OMEPRAZOL 20MG. CAJA 60 CAP.', 'OMEPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'OPKO CHILE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('72248', 'OMEPRAZOL 20MG.CAJA 30 CAP', 'OMEPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84417', 'OMEPRAZOL 20MG. CAJA 60 CAP.', 'OMEPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84522', 'OMEPRAZOL 20MG.CAJA 30 CAP', 'OMEPRAZOL', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIULCEROSOS PEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83901', 'AROTEX 20 MG 30COMP REC', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'AROTEX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'RAFFO S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('44587', 'PAMAX 20 MG. CAJA 30 COMP. REC.', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'PAMAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'INSTITUTO SANITAS S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('66048', 'PARODOX 20MGX30 COMPRIMIDOS REC.', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'PARODOX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90255', 'PARODOX XR 25 MG X 30 CPR', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'PARODOX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('89558', 'PAROXETINA 20 MG 30 COMP REC', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('18637', 'POSIVYL 20MG. CAJA 30 COMP. REC.', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'POSIVYL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('26460', 'TRAVIATA 20 MG. CAJA 30 COMP. REC.', 'PAROXETINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'TRAVIATA', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'ANDROMACO S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('5006', 'SERETRAN 20MG. CAJA 30 COMP.REC.', 'PAROXETINA CLORHIDRATO (HEMIHIDRATADO)', 'B', 'BIOEQUIVALENTE', 'SERETRAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LAFI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('93229', 'LIMIAR 150MG 30 CAPS', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'LIMIAR', 'ANTIEPILEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('93230', 'LIMIAR 75 MG 30 CAPS', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'LIMIAR', 'ANTIEPILEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87151', 'NEURUM 150 MG 30COMP', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'NEURUM', 'OTRAS DROGAS DEL SNC', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('60900', 'NEURUM COMP 75 MG CAJA 30 COMP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'NEURUM', 'OTRAS DROGAS DEL SNC', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83921', 'PREGABALINA 150 MG 30CAP', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'OTRAS DROGAS DEL SNC', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86888', 'PREGABALINA 150 MG 30CAP', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'OTRAS DROGAS DEL SNC', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84571', 'PREGABALINA 75 MG 30CAP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'OTRAS DROGAS DEL SNC', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87723', 'PREGABALINA 75 MG 30CAP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'OTRAS DROGAS DEL SNC', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86863', 'PREGABAX 75 MG 28CAP', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PREGABAX', 'OTRAS DROGAS DEL SNC', 'GADOR FARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('62443', 'PREGALEX 150MG. X 30 COMP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PREGALEX', 'OTRAS DROGAS DEL SNC', 'ANDROMACO S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('62444', 'PREGALEX 75 MG. X 30 COMP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PREGALEX', 'OTRAS DROGAS DEL SNC', 'ANDROMACO S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('49413', 'PREGOBIN 75 MG CAJA 30 CAPS.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PREGOBIN', 'OTRAS DROGAS DEL SNC', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('75427', 'PRESTAT 150MG. CAJA 40 COMP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PRESTAT', 'OTRAS DROGAS DEL SNC', 'BAGO')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82703', 'PRESTAT 50 MG. 40 COMP.', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PRESTAT', 'OTRAS DROGAS DEL SNC', 'BAGO')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('75541', 'PRESTAT 75MG. CAJA 40 COMP', 'PREGABALINA', 'B', 'BIOEQUIVALENTE', 'PRESTAT', 'OTRAS DROGAS DEL SNC', 'BAGO')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84354', 'PROPRANOLOL 10 MG. CAJA 20 COMP.', 'PROPRANOLOL CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'AGENTES BETA-BLOQUEADORES , SOLOS', 'MINTLAB CO SA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('1392', 'PROPRANOLOL 40 MG. CAJA 20 COMP.', 'PROPRANOLOL CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'AGENTES BETA-BLOQUEADORES , SOLOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87881', 'NORTIUM 25 MG 30COMP REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'NORTIUM', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87743', 'NORTIUM XR 150 MG 30COMP REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'NORTIUM XR', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87744', 'NORTIUM XR 50 30COMP REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'NORTIUM XR', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79919', 'QUETIAPINA 100MG. 30 COMP.REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87717', 'QUETIAPINA 100MG. 30 COMP.REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('80888', 'QUETIAPINA 200MG 30 COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79918', 'QUETIAPINA 25MG. 30 COMP. REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86361', 'QUETIAPINA 25MG. 30 COMP. REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87716', 'QUETIAPINA 25MG. 30 COMP. REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79970', 'QUETIAPINA 300MG. 30 COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('92675', 'QUETIAPINA XR 150MG. 30 COMP. REC.L.P.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'NEUROLEPTICOS', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('63755', 'QUETIAZIC 25 MG. CAJA 30 COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIAZIC', 'NEUROLEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('79971', 'QUETIAZIC 25MG. CAJA 60 COMP. REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIAZIC', 'NEUROLEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('37777', 'QUETIDIN 100 MG. CAJA 30 COMP.REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIDIN', 'NEUROLEPTICOS', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('60986', 'QUETIDIN 200 MG. CAJA 30 COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIDIN', 'NEUROLEPTICOS', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('37786', 'QUETIDIN 25 MG. CAJA 30 COMP.REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIDIN', 'NEUROLEPTICOS', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('62278', 'QUETIDIN 300 MG. CAJA 30 COMP. REC', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIDIN', 'NEUROLEPTICOS', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78265', 'QUETIUM 100MG.CAJA 30COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIUM', 'NEUROLEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78264', 'QUETIUM 200MG. CAJA 30 COMP.REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIUM', 'NEUROLEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78266', 'QUETIUM 25MG. CAJA 30 COMP.REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIUM', 'NEUROLEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78263', 'QUETIUM 300MG. CAJA 30 COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QUETIUM', 'NEUROLEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('71241', 'QURAX 25MG. CAJA 30 COMP. REC.', 'QUETIAPINA FUMARATO', 'B', 'BIOEQUIVALENTE', 'QURAX', 'NEUROLEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('63572', 'GOFYL 100MG. CAJA 30 COMP. REC.', 'QUETIAPINA HEMIFUMARATO', 'B', 'BIOEQUIVALENTE', 'GOFYL', 'NEUROLEPTICOS', 'AXON')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('63571', 'GOFYL 25MG. CAJA 30 COMP. REC.', 'QUETIAPINA HEMIFUMARATO', 'B', 'BIOEQUIVALENTE', 'GOFYL', 'NEUROLEPTICOS', 'AXON')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90331', 'QURAX XR 150 MG X 30 COMP', 'QUETIAPINA HEMIFUMARATO', 'B', 'BIOEQUIVALENTE', 'QURAX XR', 'OTRAS DROGAS DEL SNC', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('19081', 'DAGOTIL 1MG. CAJA 30 COMP.', 'RISPERIDONA', 'B', 'BIOEQUIVALENTE', 'DAGOTIL', 'NEUROLEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('19094', 'DAGOTIL 3MG. CAJA 30 COMP.', 'RISPERIDONA', 'B', 'BIOEQUIVALENTE', 'DAGOTIL', 'NEUROLEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84217', 'RIMOX 1MG 30COMP REC', 'RISPERIDONA', 'B', 'BIOEQUIVALENTE', 'RIMOX', 'NEUROLEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('84215', 'RIMOX SOL ORAL C 45ML', 'RISPERIDONA', 'B', 'BIOEQUIVALENTE', 'RIMOX', 'NEUROLEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82981', 'RISMIA 1MG CAJA 30COMP REC', 'RISPERIDONA', 'B', 'BIOEQUIVALENTE', 'RISMIA', 'NEUROLEPTICOS', 'INDOPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('39181', 'SPIRON 1 MG. CAJA 30 COMP. REC.', 'RISPERIDONA', 'B', 'BIOEQUIVALENTE', 'SPIRON', 'NEUROLEPTICOS', 'ANDROMACO S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('23416', 'DEPRAX 100MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPRAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('20205', 'DEPRAX 50MG. CAJA 30 COMP. REC', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPRAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('71373', 'DEPRAX 50MG. CAJA 60 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPRAX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('29938', 'ELEVAL 100MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ELEVAL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LAFI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78660', 'ELEVAL 50MG. 30COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ELEVAL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LAFI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('29754', 'ELEVAL 50MG. CAJA 60 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ELEVAL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LAFI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('92938', 'ISEREN 100MG 30 COM', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ISEREN', 'COMBINACIONES PSICOLEPTICOS/PSICOANALEPTICOS', 'OPKO CHILE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('39185', 'SERONEX 100 MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SERONEX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EXELTIS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('39184', 'SERONEX 50 MG. CAJA 30 COMP. REC', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SERONEX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EXELTIS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('45101', 'SERTAC 100 MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SERTAC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'ANDROMACO S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('45100', 'SERTAC 50MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SERTAC', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'ANDROMACO S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('81757', 'SERTRALINA 100MG. CAJA 30 COMP.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87718', 'SERTRALINA 100MG. CAJA 30 COMP.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MINTLAB CO SA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('91497', 'SERTRALINA 100MG. CAJA 30 COMP.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'OTRAS DROGAS DEL SNC', 'ASCEND')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('38420', 'SERTRALINA 50 MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('88792', 'SERTRALINA 50 MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'OPKO CHILE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('89393', 'SERTRALINA 50 MG. CAJA 30 COMP. REC.', 'SERTRALINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MINTLAB CO SA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('50195', 'TOPICTAL 100MG. CAJA 28 COMP. REC.', 'TOPIRAMATO', 'B', 'BIOEQUIVALENTE', 'TOPICTAL', 'ANTIEPILEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('50194', 'TOPICTAL 25MG. CAJA 28 COMP. REC.', 'TOPIRAMATO', 'B', 'BIOEQUIVALENTE', 'TOPICTAL', 'ANTIEPILEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('50162', 'TOPICTAL 50MG. CAJA 28 COMP. REC.', 'TOPIRAMATO', 'B', 'BIOEQUIVALENTE', 'TOPICTAL', 'ANTIEPILEPTICOS', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83159', 'TOPIVITAE 100MG CAJA 28COMP REC.', 'TOPIRAMATO', 'B', 'BIOEQUIVALENTE', 'TOPIVITAE', 'ANTIEPILEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('88686', 'TOPIVITAE 25MG CAJA 28COMP REC', 'TOPIRAMATO', 'B', 'BIOEQUIVALENTE', 'TOPIVITAE', 'ANTIEPILEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83170', 'TOPIVITAE 50 MG CAJA 28COMP REC', 'TOPIRAMATO', 'B', 'BIOEQUIVALENTE', 'TOPIVITAE', 'ANTIEPILEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('2718', 'TRITTICO 100MG. CAJA 20 COMP. REC.', 'TRAZODONA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'TRITTICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('2003', 'TRITTICO 25MG CAJA 20 CAP.', 'TRAZODONA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'TRITTICO', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('92524', 'TRONSALAN 100MG 30 COMP', 'TRAZODONA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'TRONSALAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EUROFARMA CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('94682', 'VENLAVITAE 37.5MG 30CAPS', 'VENLAFAXINA', 'B', 'BIOEQUIVALENTE', 'VENLAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('29102', 'DEPUROL RETARD 150MG. CAJA 30CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPUROL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('38117', 'DEPUROL RETARD 37,5MG. CAJA 20 CAP', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPUROL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('73343', 'DEPUROL RETARD 37,5MG.CAJA 30CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPUROL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('29089', 'DEPUROL RETARD 75MG. CAJA 30 CAP', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'DEPUROL', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('77854', 'ECTIEN XR 150 MG CAJA 30 CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ECTIEN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('77852', 'ECTIEN XR 37.5 MG CAJA 30CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ECTIEN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('77853', 'ECTIEN XR 75 MG CAJA 30 CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'ECTIEN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('42873', 'SENEXON SR 150MG CAJA 30 COMP. REC.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SENEXON', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'RECBEN XENERICS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('88641', 'SUBELAN OR 225 MG X30 COMP REC LP', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SUBELAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EXELTIS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('39183', 'SUBELAN XR 150 MG. CAJA 30 CAP', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SUBELAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EXELTIS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('39161', 'SUBELAN XR 37,5 MG. CAJA 30 CAP', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SUBELAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EXELTIS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('39162', 'SUBELAN XR 75 MG. CAJA 30 CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'SUBELAN', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'EXELTIS')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82499', 'VENLAVITAE XR 150MG. CAJA 30 CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'VENLAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('82520', 'VENLAVITAE XR 75MG. CAJA 30CAP.', 'VENLAFAXINA CLORHIDRATO', 'B', 'BIOEQUIVALENTE', 'VENLAVITAE', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'GALENICUM HEALTH CHI')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('78300', 'BRINTELLIX 10MG. CAJA 28 COMP.REC.', 'VORTIOXETINA BROMHIDRATO', 'N', 'MARCA', 'BRINTELLIX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LUNDBECK')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90886', 'BRINTELLIX 15 MG. X 28 COMP.REC', 'VORTIOXETINA BROMHIDRATO', 'N', 'MARCA', 'BRINTELLIX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LUNDBECK')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('83304', 'BRINTELLIX 20 MG CAJA 28COMP REC', 'VORTIOXETINA BROMHIDRATO', 'N', 'MARCA', 'BRINTELLIX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LUNDBECK')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86964', 'BRINTELLIX 5MG 7COMP REC', 'VORTIOXETINA BROMHIDRATO', 'N', 'MARCA', 'BRINTELLIX', 'ANTIDEPRESORES / TIMOANALEPTICOS', 'LUNDBECK')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('17464', 'SOMNIL 10 MG. CAJA 30 COMP.REC.', 'ZOLPIDEM HEMITARTRATO', 'B', 'BIOEQUIVALENTE', 'SOMNIL', 'HIPNOTICOS / SEDANTES', 'TECNOFARMA S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('88843', 'SOMNIPRON 10MG 30COMP REC', 'ZOLPIDEM HEMITARTRATO', 'B', 'BIOEQUIVALENTE', 'SOMNIPRON', 'HIPNOTICOS / SEDANTES', 'INSTITUTO SANITAS S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('43001', 'SOMNO 10 MG. CAJA 30 COMP.REC.', 'ZOLPIDEM HEMITARTRATO', 'B', 'BIOEQUIVALENTE', 'SOMNO', 'HIPNOTICOS / SEDANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('43729', 'SUCEDAL 10 MG. CAJA 30 COMP.REC.', 'ZOLPIDEM HEMITARTRATO', 'B', 'BIOEQUIVALENTE', 'SUCEDAL', 'HIPNOTICOS / SEDANTES', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('43002', 'SOMNO 5 MG. CAJA 30 COMP.REC.', 'ZOLPIDEM HEMITARTRATO', 'B', 'BIOEQUIVALENTE', 'SOMNO', 'HIPNOTICOS / SEDANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('87886', 'SUCEDAL LP 12,5 MG X COMP.REC.30COMP REC', 'ZOLPIDEM HEMITARTRATO', 'N', 'MARCA', 'SUCEDAL', 'HIPNOTICOS / SEDANTES', 'MEGALABS CHILE S.A')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('90600', 'SONIREM 10 MG/30ML SOLUCION GOTAS ORALES', 'ZOLPIDEM TARTRATO', 'B', 'BIOEQUIVALENTE', 'SONIREM', 'HIPNOTICOS / SEDANTES', 'ITF - LABOMED')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('85216', 'SOMNIPAX 10 MG CAJA 30COMP.', 'ZOLPIDEM TARTRATO', 'B', 'BIOEQUIVALENTE', 'SOMNIPAX', 'HIPNOTICOS / SEDANTES', 'BAGO')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('66116', 'SOMNO-XR 12,5 MG. 30 COMP.REC.LP', 'ZOLPIDEM TARTRATO', 'N', 'MARCA', 'SOMNO', 'HIPNOTICOS / SEDANTES', 'SAVAL S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('69706', 'ZAVIANA FS 12,5 MG 30 COMP. REC. L.P', 'ZOLPIDEM TARTRATO', 'N', 'MARCA', 'ZAVIANA', 'HIPNOTICOS / SEDANTES', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('69707', 'ZAVIANA FS 6,25 MG 30 COMP. REC. LP', 'ZOLPIDEM TARTRATO', 'N', 'MARCA', 'ZAVIANA', 'HIPNOTICOS / SEDANTES', 'RECALCINE S.A.')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('89780', 'ZOLPAST 5 MG X 30 COMPRIMIDOS BD', 'ZOLPIDEM TARTRATO', 'B', 'BIOEQUIVALENTE', 'ZOLPAST', 'HIPNOTICOS / SEDANTES', 'PASTEUR')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('81441', 'NOCTIDEM 7,5 MG CAJA 30 COMP. REC.', 'ZOPICLONA', 'B', 'BIOEQUIVALENTE', 'NOCTIDEM', 'HIPNOTICOS / SEDANTES', 'INTERPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('6868', 'ZOMETIC 7.5 MG. CAJA 30 COMP. REC.', 'ZOPICLONA', 'B', 'BIOEQUIVALENTE', 'ZOMETIC', 'HIPNOTICOS / SEDANTES', 'CHEMOPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('81440', 'ZOPICLONA 7,5 MG CAJA 30 COMP. REC.', 'ZOPICLONA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'HIPNOTICOS / SEDANTES', 'INTERPHARMA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('86363', 'ZOPICLONA 7,5 MG CAJA 30 COMP. REC.', 'ZOPICLONA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'HIPNOTICOS / SEDANTES', 'MINTLAB CO SA')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('91473', 'ZOPICLONA 7,5 MG CAJA 30 COMP. REC.', 'ZOPICLONA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'HIPNOTICOS / SEDANTES', 'CHILE')
/

INSERT INTO UTCEPA01.farmaco_canasta (codigo_sap, descripcion, principio_activo, bioequivalencia, detalle_be, marca, familia, laboratorio) VALUES ('92790', 'ZOPICLONA 7,5 MG CAJA 30 COMP. REC.', 'ZOPICLONA', 'B', 'BIOEQUIVALENTE', 'GENERICO', 'HIPNOTICOS / SEDANTES', 'SEVEN PHARMA CHILE SPA')
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ALPRAZOLAM 0.5MG. CAJA 30', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('BETIS CLOTIAZEPAM 10MG.CA', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('BETIS CLOTIAZEPAM 5MG.CAJ', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('BUTRINO 150 MG CAJA 30 CO', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('BUTRINO 150MG TABL RECU X', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('BUTRINO XL 300MG X 30 COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('CIRCALIFE MELATONINA 3MG', 1, 0)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('CLONAZEPAM 0,5 CAJA 30 CO', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('DEPRAX 100MG. CAJA 30 COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('DEPRAX 50MG. CAJA 60 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('DESLAFAX 100 MG 30COMP RE', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('DESLAFAX 50 MG 30COMP REC', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('DILASEDAN 10 MG. CAJA 30', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('DILASEDAN 5MG 30COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ECTIEN XR 75 MG CAJA 30 C', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ELEVAL 50MG. 30COMP. REC.', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ELEVAL 50MG. CAJA 60 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ESCITALOPRAM 10MG. CAJA 3', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ESCITALOPRAM 20 MG 30COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ESCITAVITAE 10MG. CAJA 28', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ESCITAVITAE 20MG. CAJA 28', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ESZOPICLONA BE 3 MG 30 CO', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('FLUOXETINA 20MG. CAJA 20', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('MELATONINA 3 MG 60 CAPS', 1, 0)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('NEUROVAL CD 10 MG 30COMP.', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('NEUROVAL CD 5MG. 30 COMP.', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('NUMAX XL 150 MG X 60 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('PAROXETINA 20 MG 30 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('PLANIDEN ODT 10MG. 30 COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('PLANIDEN ODT 5MG. 30COMP.', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('PREGABALINA 75MG 30 CAP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('PRESTAT 75MG. CAJA 40 COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('PROPRANOLOL 40 MG. CAJA 2', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('QUETIAPINA 100 MG X 30 CO', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('QUETIAPINA 25 MG X 30 COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('QUETIDIN 25 MG. CAJA 30 C', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SERTAC 100 MG. CAJA 30 CO', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SERTAC 50MG. CAJA 30 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SERTRALINA 100MG. CAJA 30', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SERTRALINA 50 MG. CAJA 30', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SOMNIPAX 10 MG CAJA 30COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SOMNIPRON 10MG 30COMP REC', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SOMNO 10 MG. CAJA 30 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SOMNO-XR 12,5 MG. 30 COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SOSTAC 20MG.CAJA 60 COMP.', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('SUCEDAL LP 12,5 MG X COMP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('TRITTICO 25MG CAJA 20 CAP', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ZAVIANA FS 12,5 MG 30 COM', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ZOMETIC 7.5 MG. CAJA 30 C', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ZOPICLONA 7,5 MG CAJA 30', 0, 1)
/

INSERT INTO UTCEPA01.farmaco_externalizado (glosa, convenio_001, convenio_002) VALUES ('ZOPINOM 3MG X 30 COMPRIMI', 0, 1)
/

INSERT INTO UTCEPA01.config_alerta (tipo, dias, habiles, activo, actualizado_por, updated_at) VALUES ('licencia_sin_reintegro', 90, 0, 1, 'migracion', TO_TIMESTAMP('2026-12-04 22:15:27.311692', 'YYYY-MM-DD HH24:MI:SS.FF'))
/

UPDATE UTCEPA01.reca SET tipo_reca='3' WHERE reca.tipo_reca = 'EP'
/

UPDATE UTCEPA01.reca SET tipo_reca='7' WHERE reca.tipo_reca = 'EC'
/

UPDATE UTCEPA01.reca SET tipo_reca='1' WHERE reca.tipo_reca = 'AT'
/

UPDATE UTCEPA01.reca SET tipo_reca='6' WHERE reca.tipo_reca = 'AC'
/

INSERT INTO UTCEPA01.alembic_version (version_num) VALUES ('1650')
/

COMMIT
/

