-- Database user for the Copilot Studio connection. It can only run the procedures of the schema "agent".
-- 1. Replace CHANGE_ME with your own password (at least 16 characters, letters, digits and a symbol, no apostrophe).
-- 2. Run the script. 3. Keep the password only in your password manager. Do not save it in this file and do not send it to anyone.
CREATE USER order_desk_agent WITH PASSWORD = N'CHANGE_ME';
GRANT EXECUTE ON SCHEMA::agent TO order_desk_agent;

-- check: only one permission besides CONNECT
SELECT pr.name AS user_name, pe.permission_name, pe.state_desc, COALESCE(SCHEMA_NAME(CASE WHEN pe.class = 3 THEN pe.major_id END), N'database') AS applies_to
FROM sys.database_permissions pe JOIN sys.database_principals pr ON pr.principal_id = pe.grantee_principal_id WHERE pr.name = N'order_desk_agent';
