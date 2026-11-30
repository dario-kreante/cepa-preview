-- SIGE-CEPA — usuario y permisos del esquema
-- Lo ejecuta el DBA como SYSTEM (o un usuario con privilegios de DBA), antes de
-- 01_estructura.sql. La clave no va en este archivo: la define el DBA y se entrega
-- por el conducto formal de DTI.
--
-- La aplicación se conecta con el mismo usuario dueño del esquema, como en QA.
-- No usa objetos de otros esquemas, así que no necesita grants sobre ellos.
--
-- Revisar antes de ejecutar:
--   - Nombre del esquema (UTCEPA01, igual que en QA).
--   - Tablespace por defecto y temporal según el estándar de DTI.

SET DEFINE ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

ACCEPT clave CHAR PROMPT 'Clave para UTCEPA01: ' HIDE

CREATE USER UTCEPA01 IDENTIFIED BY "&clave"
    DEFAULT TABLESPACE USERS
    TEMPORARY TABLESPACE TEMP
    QUOTA UNLIMITED ON USERS;

-- Conexión de la aplicación.
GRANT CREATE SESSION TO UTCEPA01;

-- Objetos que crean 01_estructura.sql y las migraciones de versiones futuras.
-- CREATE SEQUENCE es necesario porque las claves primarias son columnas IDENTITY.
GRANT CREATE TABLE    TO UTCEPA01;
GRANT CREATE SEQUENCE TO UTCEPA01;
GRANT CREATE TRIGGER  TO UTCEPA01;

UNDEFINE clave
