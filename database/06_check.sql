-- Run after 01 to 04. Every row must say OK.
EXEC(N'CREATE OR ALTER PROCEDURE erp.usp_check AS
BEGIN
    SET NOCOUNT ON;
    CREATE TABLE #s (snapshot NVARCHAR(MAX));
    INSERT INTO #s EXEC agent.usp_planning_snapshot @items = N''GP-210'';
    SELECT check_name, found, expected, CASE WHEN found = expected THEN N''OK'' ELSE N''DIFFERENT'' END AS result FROM (
        SELECT N''customers'' AS check_name, (SELECT COUNT(*) FROM erp.Customers) AS found, 60 AS expected
        UNION ALL SELECT N''sales orders'', (SELECT COUNT(*) FROM erp.SalesOrders), 3000
        UNION ALL SELECT N''sales order lines'', (SELECT COUNT(*) FROM erp.SalesOrderLines), 5404
        UNION ALL SELECT N''open production orders'', (SELECT COUNT(*) FROM #s CROSS APPLY OPENJSON(snapshot, ''$.jobs'')), 229
        UNION ALL SELECT N''materials in the snapshot'', (SELECT COUNT(*) FROM #s CROSS APPLY OPENJSON(snapshot, ''$.materials'')), 88
        UNION ALL SELECT N''deliveries in the snapshot'', (SELECT COUNT(*) FROM #s CROSS APPLY OPENJSON(snapshot, ''$.incoming'')), 72
    ) x;
END');
EXEC erp.usp_check;
EXEC agent.usp_order_status @search = N'SO-26-02940';
