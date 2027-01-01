CREATE OR ALTER PROCEDURE agent.usp_write_log
    @user_name NVARCHAR(100), @action_name NVARCHAR(40), @detail NVARCHAR(1000) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO intake.AgentLog (UserName, ActionName, Detail) VALUES (@user_name, @action_name, @detail);
    SELECT N'ok' AS result;
END
