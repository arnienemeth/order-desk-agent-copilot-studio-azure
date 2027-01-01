CREATE OR ALTER PROCEDURE agent.usp_planning_snapshot
    @items NVARCHAR(400) = N''   -- products or a purchase order number, separated by commas; empty = only open production
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @today NVARCHAR(10) = (SELECT Value FROM erp.Settings WHERE Name = N'DemoDate');
    IF @today IS NULL SET @today = CONVERT(NVARCHAR(10), SYSDATETIME(), 23);

    CREATE TABLE #p (ItemId INT NOT NULL PRIMARY KEY);
    INSERT INTO #p (ItemId)
    SELECT ItemId FROM erp.ProductionOrders WHERE Status <> N'Finished'
    UNION
    SELECT i.ItemId FROM erp.Items i JOIN STRING_SPLIT(@items, N',') x ON i.ItemNo = LTRIM(RTRIM(x.value)) WHERE i.ItemType = N'Product';

    CREATE TABLE #m (ItemId INT NOT NULL PRIMARY KEY);
    -- only materials that can delay something: short for open production, used by the products asked about, or on the purchase order asked about
    INSERT INTO #m (ItemId)
    SELECT b.MaterialId FROM erp.ProductionOrders p JOIN erp.BomLines b ON b.ProductId = p.ItemId JOIN erp.Items m ON m.ItemId = b.MaterialId
    WHERE p.Status <> N'Finished' GROUP BY b.MaterialId, m.OnHand HAVING SUM(b.QtyPer * (p.Quantity - p.FinishedQty)) > m.OnHand
    UNION
    SELECT b.MaterialId FROM erp.BomLines b JOIN erp.Items i ON i.ItemId = b.ProductId JOIN STRING_SPLIT(@items, N',') x ON i.ItemNo = LTRIM(RTRIM(x.value))
    UNION
    SELECT l.ItemId FROM erp.PurchaseOrderLines l JOIN erp.PurchaseOrders h ON h.PurchaseId = l.PurchaseId JOIN STRING_SPLIT(@items, N',') x ON h.PurchaseNo = LTRIM(RTRIM(x.value));

    DECLARE @holidays NVARCHAR(MAX) = (
        SELECT CONVERT(NVARCHAR(10), HolidayDate, 23) AS d FROM erp.Holidays FOR JSON PATH);
    DECLARE @centres NVARCHAR(MAX) = (
        SELECT Code AS c, HoursPerDay AS h FROM erp.WorkCenters FOR JSON PATH);
    DECLARE @routing NVARCHAR(MAX) = (
        SELECT i.ItemNo AS i, r.Seq AS s, w.Code AS c, r.SetupHours AS u, r.HoursPerPiece AS r
        FROM erp.Routings r JOIN #p p ON p.ItemId = r.ProductId JOIN erp.Items i ON i.ItemId = r.ProductId
        JOIN erp.WorkCenters w ON w.WorkCenterId = r.WorkCenterId FOR JSON PATH);
    DECLARE @bom NVARCHAR(MAX) = (
        SELECT i.ItemNo AS i, m.ItemNo AS m, b.QtyPer AS q
        FROM erp.BomLines b JOIN #p p ON p.ItemId = b.ProductId JOIN #m x ON x.ItemId = b.MaterialId JOIN erp.Items i ON i.ItemId = b.ProductId
        JOIN erp.Items m ON m.ItemId = b.MaterialId FOR JSON PATH);
    DECLARE @materials NVARCHAR(MAX) = (
        SELECT m.ItemNo AS m, m.Name AS n, m.OnHand AS q, m.SafetyStock AS f, m.MinOrderQty AS o, m.LeadTimeDays AS l, s.Name AS s
        FROM erp.Items m JOIN #m x ON x.ItemId = m.ItemId JOIN erp.Suppliers s ON s.SupplierId = m.SupplierId FOR JSON PATH);
    DECLARE @incoming NVARCHAR(MAX) = (
        SELECT h.PurchaseNo AS p, m.ItemNo AS m, l.Quantity - l.ReceivedQty AS q, CONVERT(NVARCHAR(10), l.ExpectedDate, 23) AS d
        FROM erp.PurchaseOrders h JOIN erp.PurchaseOrderLines l ON l.PurchaseId = h.PurchaseId
        JOIN #m x ON x.ItemId = l.ItemId JOIN erp.Items m ON m.ItemId = l.ItemId
        WHERE h.Status = N'Open' AND l.Quantity > l.ReceivedQty FOR JSON PATH);
    DECLARE @jobs NVARCHAR(MAX) = (
        SELECT p.ProductionNo AS n, i.ItemNo AS i, p.Quantity - p.FinishedQty AS q, CONVERT(NVARCHAR(10), o.PromisedDate, 23) AS d, o.OrderNo AS o, c.Name AS c
        FROM erp.ProductionOrders p JOIN erp.SalesOrders o ON o.OrderId = p.OrderId JOIN erp.Customers c ON c.CustomerId = o.CustomerId
        JOIN erp.Items i ON i.ItemId = p.ItemId
        WHERE p.Status <> N'Finished' AND p.Quantity > p.FinishedQty FOR JSON PATH);
    DECLARE @free NVARCHAR(MAX) = (
        SELECT i.ItemNo AS i, i.Name AS name, i.OnHand - COALESCE(a.Allocated, 0) AS free
        FROM erp.Items i JOIN STRING_SPLIT(@items, N',') x ON i.ItemNo = LTRIM(RTRIM(x.value))
        LEFT JOIN (SELECT l.ItemId, SUM(l.AllocatedQty) AS Allocated FROM erp.SalesOrderLines l JOIN erp.SalesOrders o ON o.OrderId = l.OrderId
                   WHERE o.Status IN (N'Confirmed', N'In production') GROUP BY l.ItemId) a ON a.ItemId = i.ItemId
        WHERE i.ItemType = N'Product' FOR JSON PATH);

    -- one row, one column: works the same way through the on-premises data gateway
    SELECT CONCAT(CAST(N'{"today":"' AS NVARCHAR(MAX)), @today,
        N'","holidays":', COALESCE(@holidays, N'[]'), N',"centres":', COALESCE(@centres, N'[]'),
        N',"routing":', COALESCE(@routing, N'[]'), N',"bom":', COALESCE(@bom, N'[]'),
        N',"materials":', COALESCE(@materials, N'[]'), N',"incoming":', COALESCE(@incoming, N'[]'),
        N',"jobs":', COALESCE(@jobs, N'[]'), N',"items":', COALESCE(@free, N'[]'), N'}') AS snapshot;
END
