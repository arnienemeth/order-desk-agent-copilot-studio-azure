-- Run this whole script once in the Query editor (Azure portal) or in SSMS / VS Code.
-- Order Desk Agent: simulated ERP of Vardena Hydraulics (fictional manufacturer, 120 employees)
-- erp    = system of record, the agent never writes here
-- intake = approved proposals waiting for the ERP import job
-- agent  = stored procedures, the only thing the agent can run
EXEC(N'CREATE SCHEMA erp');
EXEC(N'CREATE SCHEMA intake');
EXEC(N'CREATE SCHEMA agent');

CREATE TABLE erp.Settings (Name NVARCHAR(40) NOT NULL PRIMARY KEY, Value NVARCHAR(100) NOT NULL);
CREATE TABLE erp.Holidays (HolidayDate DATE NOT NULL PRIMARY KEY, Name NVARCHAR(60) NOT NULL);
CREATE TABLE erp.Customers (CustomerId INT NOT NULL PRIMARY KEY, CustomerNo NVARCHAR(10) NOT NULL UNIQUE, Name NVARCHAR(100) NOT NULL, VatNo NVARCHAR(20) NOT NULL, Country NCHAR(2) NOT NULL, City NVARCHAR(60) NOT NULL, Street NVARCHAR(80) NOT NULL, Email NVARCHAR(100) NOT NULL, PaymentDays INT NOT NULL, CreditLimit DECIMAL(12,2) NOT NULL, OpenBalance DECIMAL(12,2) NOT NULL, DiscountPct DECIMAL(5,2) NOT NULL, IsBlocked BIT NOT NULL);
CREATE TABLE erp.Suppliers (SupplierId INT NOT NULL PRIMARY KEY, SupplierNo NVARCHAR(10) NOT NULL UNIQUE, Name NVARCHAR(100) NOT NULL, Country NCHAR(2) NOT NULL, Email NVARCHAR(100) NOT NULL);
CREATE TABLE erp.Items (ItemId INT NOT NULL PRIMARY KEY, ItemNo NVARCHAR(20) NOT NULL UNIQUE, Name NVARCHAR(100) NOT NULL, ItemType NVARCHAR(10) NOT NULL, Unit NVARCHAR(5) NOT NULL, ListPrice DECIMAL(10,2) NOT NULL, OnHand DECIMAL(12,2) NOT NULL, SafetyStock DECIMAL(12,2) NOT NULL, MinOrderQty INT NOT NULL, SupplierId INT NULL REFERENCES erp.Suppliers(SupplierId), LeadTimeDays INT NOT NULL);
CREATE TABLE erp.BomLines (ProductId INT NOT NULL REFERENCES erp.Items(ItemId), MaterialId INT NOT NULL REFERENCES erp.Items(ItemId), QtyPer DECIMAL(9,3) NOT NULL, PRIMARY KEY (ProductId, MaterialId));
CREATE TABLE erp.WorkCenters (WorkCenterId INT NOT NULL PRIMARY KEY, Code NVARCHAR(10) NOT NULL UNIQUE, Name NVARCHAR(60) NOT NULL, HoursPerDay DECIMAL(5,1) NOT NULL);
CREATE TABLE erp.Routings (ProductId INT NOT NULL REFERENCES erp.Items(ItemId), Seq INT NOT NULL, WorkCenterId INT NOT NULL REFERENCES erp.WorkCenters(WorkCenterId), SetupHours DECIMAL(6,2) NOT NULL, HoursPerPiece DECIMAL(8,4) NOT NULL, PRIMARY KEY (ProductId, Seq));
CREATE TABLE erp.CustomerPrices (CustomerId INT NOT NULL REFERENCES erp.Customers(CustomerId), ItemId INT NOT NULL REFERENCES erp.Items(ItemId), Price DECIMAL(10,2) NOT NULL, ValidTo DATE NOT NULL, PRIMARY KEY (CustomerId, ItemId));
CREATE TABLE erp.CustomerItems (CustomerId INT NOT NULL REFERENCES erp.Customers(CustomerId), CustomerItemNo NVARCHAR(40) NOT NULL, ItemId INT NOT NULL REFERENCES erp.Items(ItemId), PRIMARY KEY (CustomerId, CustomerItemNo));
CREATE TABLE erp.SalesOrders (OrderId INT NOT NULL PRIMARY KEY, OrderNo NVARCHAR(20) NOT NULL UNIQUE, CustomerId INT NOT NULL REFERENCES erp.Customers(CustomerId), CustomerOrderNo NVARCHAR(40) NOT NULL, OrderDate DATE NOT NULL, PromisedDate DATE NOT NULL, Status NVARCHAR(20) NOT NULL, ShippedDate DATE NULL, TrackingNo NVARCHAR(30) NULL);
CREATE TABLE erp.SalesOrderLines (OrderId INT NOT NULL REFERENCES erp.SalesOrders(OrderId), LineNum INT NOT NULL, ItemId INT NOT NULL REFERENCES erp.Items(ItemId), Quantity INT NOT NULL, AllocatedQty INT NOT NULL, UnitPrice DECIMAL(10,2) NOT NULL, PRIMARY KEY (OrderId, LineNum));
CREATE TABLE erp.ProductionOrders (ProductionId INT NOT NULL PRIMARY KEY, ProductionNo NVARCHAR(20) NOT NULL UNIQUE, OrderId INT NOT NULL REFERENCES erp.SalesOrders(OrderId), LineNum INT NOT NULL, ItemId INT NOT NULL REFERENCES erp.Items(ItemId), Quantity INT NOT NULL, FinishedQty INT NOT NULL, Status NVARCHAR(20) NOT NULL);
CREATE TABLE erp.PurchaseOrders (PurchaseId INT NOT NULL PRIMARY KEY, PurchaseNo NVARCHAR(20) NOT NULL UNIQUE, SupplierId INT NOT NULL REFERENCES erp.Suppliers(SupplierId), OrderDate DATE NOT NULL, Status NVARCHAR(20) NOT NULL);
CREATE TABLE erp.PurchaseOrderLines (PurchaseId INT NOT NULL REFERENCES erp.PurchaseOrders(PurchaseId), LineNum INT NOT NULL, ItemId INT NOT NULL REFERENCES erp.Items(ItemId), Quantity DECIMAL(12,2) NOT NULL, ReceivedQty DECIMAL(12,2) NOT NULL, ExpectedDate DATE NOT NULL, PRIMARY KEY (PurchaseId, LineNum));
CREATE TABLE erp.StockMovements (MovementId INT NOT NULL PRIMARY KEY, ItemId INT NOT NULL REFERENCES erp.Items(ItemId), MovementDate DATE NOT NULL, MovementType NVARCHAR(12) NOT NULL, Quantity DECIMAL(12,2) NOT NULL);

CREATE TABLE intake.OrderDrafts (DraftId INT IDENTITY(1,1) NOT NULL PRIMARY KEY, CustomerNo NVARCHAR(10) NOT NULL, CustomerOrderNo NVARCHAR(40) NOT NULL, TotalEur DECIMAL(12,2) NOT NULL, Decision NVARCHAR(20) NOT NULL, Payload NVARCHAR(MAX) NOT NULL, ApprovedBy NVARCHAR(100) NOT NULL, CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(), ErpStatus NVARCHAR(20) NOT NULL DEFAULT N'Waiting', CONSTRAINT UQ_Draft UNIQUE (CustomerNo, CustomerOrderNo));
CREATE TABLE intake.SupplierDelays (DelayId INT IDENTITY(1,1) NOT NULL PRIMARY KEY, PurchaseNo NVARCHAR(20) NOT NULL, MaterialNo NVARCHAR(20) NOT NULL, OldDate DATE NOT NULL, NewDate DATE NOT NULL, Reason NVARCHAR(300) NULL, ApprovedBy NVARCHAR(100) NOT NULL, CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(), ErpStatus NVARCHAR(20) NOT NULL DEFAULT N'Waiting');
CREATE TABLE intake.AgentLog (LogId INT IDENTITY(1,1) NOT NULL PRIMARY KEY, LoggedAt DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(), UserName NVARCHAR(100) NOT NULL, ActionName NVARCHAR(40) NOT NULL, Detail NVARCHAR(1000) NULL);

CREATE INDEX IX_Orders_Customer ON erp.SalesOrders (CustomerId, CustomerOrderNo);
CREATE INDEX IX_Orders_Status ON erp.SalesOrders (Status) INCLUDE (PromisedDate);
CREATE INDEX IX_Lines_Item ON erp.SalesOrderLines (ItemId);
CREATE INDEX IX_PoLines_Item ON erp.PurchaseOrderLines (ItemId);

EXEC(N'CREATE OR ALTER PROCEDURE agent.usp_planning_snapshot
    @items NVARCHAR(400) = N''''   -- products or a purchase order number, separated by commas; empty = only open production
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @today NVARCHAR(10) = (SELECT Value FROM erp.Settings WHERE Name = N''DemoDate'');
    IF @today IS NULL SET @today = CONVERT(NVARCHAR(10), SYSDATETIME(), 23);

    CREATE TABLE #p (ItemId INT NOT NULL PRIMARY KEY);
    INSERT INTO #p (ItemId)
    SELECT ItemId FROM erp.ProductionOrders WHERE Status <> N''Finished''
    UNION
    SELECT i.ItemId FROM erp.Items i JOIN STRING_SPLIT(@items, N'','') x ON i.ItemNo = LTRIM(RTRIM(x.value)) WHERE i.ItemType = N''Product'';

    CREATE TABLE #m (ItemId INT NOT NULL PRIMARY KEY);
    -- only materials that can delay something: short for open production, used by the products asked about, or on the purchase order asked about
    INSERT INTO #m (ItemId)
    SELECT b.MaterialId FROM erp.ProductionOrders p JOIN erp.BomLines b ON b.ProductId = p.ItemId JOIN erp.Items m ON m.ItemId = b.MaterialId
    WHERE p.Status <> N''Finished'' GROUP BY b.MaterialId, m.OnHand HAVING SUM(b.QtyPer * (p.Quantity - p.FinishedQty)) > m.OnHand
    UNION
    SELECT b.MaterialId FROM erp.BomLines b JOIN erp.Items i ON i.ItemId = b.ProductId JOIN STRING_SPLIT(@items, N'','') x ON i.ItemNo = LTRIM(RTRIM(x.value))
    UNION
    SELECT l.ItemId FROM erp.PurchaseOrderLines l JOIN erp.PurchaseOrders h ON h.PurchaseId = l.PurchaseId JOIN STRING_SPLIT(@items, N'','') x ON h.PurchaseNo = LTRIM(RTRIM(x.value));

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
        WHERE h.Status = N''Open'' AND l.Quantity > l.ReceivedQty FOR JSON PATH);
    DECLARE @jobs NVARCHAR(MAX) = (
        SELECT p.ProductionNo AS n, i.ItemNo AS i, p.Quantity - p.FinishedQty AS q, CONVERT(NVARCHAR(10), o.PromisedDate, 23) AS d, o.OrderNo AS o, c.Name AS c
        FROM erp.ProductionOrders p JOIN erp.SalesOrders o ON o.OrderId = p.OrderId JOIN erp.Customers c ON c.CustomerId = o.CustomerId
        JOIN erp.Items i ON i.ItemId = p.ItemId
        WHERE p.Status <> N''Finished'' AND p.Quantity > p.FinishedQty FOR JSON PATH);
    DECLARE @free NVARCHAR(MAX) = (
        SELECT i.ItemNo AS i, i.Name AS name, i.OnHand - COALESCE(a.Allocated, 0) AS free
        FROM erp.Items i JOIN STRING_SPLIT(@items, N'','') x ON i.ItemNo = LTRIM(RTRIM(x.value))
        LEFT JOIN (SELECT l.ItemId, SUM(l.AllocatedQty) AS Allocated FROM erp.SalesOrderLines l JOIN erp.SalesOrders o ON o.OrderId = l.OrderId
                   WHERE o.Status IN (N''Confirmed'', N''In production'') GROUP BY l.ItemId) a ON a.ItemId = i.ItemId
        WHERE i.ItemType = N''Product'' FOR JSON PATH);

    -- one row, one column: works the same way through the on-premises data gateway
    SELECT CONCAT(CAST(N''{"today":"'' AS NVARCHAR(MAX)), @today,
        N''","holidays":'', COALESCE(@holidays, N''[]''), N'',"centres":'', COALESCE(@centres, N''[]''),
        N'',"routing":'', COALESCE(@routing, N''[]''), N'',"bom":'', COALESCE(@bom, N''[]''),
        N'',"materials":'', COALESCE(@materials, N''[]''), N'',"incoming":'', COALESCE(@incoming, N''[]''),
        N'',"jobs":'', COALESCE(@jobs, N''[]''), N'',"items":'', COALESCE(@free, N''[]''), N''}'') AS snapshot;
END');

EXEC(N'CREATE OR ALTER PROCEDURE agent.usp_order_status
    @search NVARCHAR(100)   -- our order number, customer order number, or a part of the customer name
AS
BEGIN
    SET NOCOUNT ON;
    SELECT TOP (10) o.OrderNo AS order_no, c.Name AS customer, o.CustomerOrderNo AS customer_order_no, o.Status AS status,
        CONVERT(NVARCHAR(10), o.OrderDate, 23) AS order_date, CONVERT(NVARCHAR(10), o.PromisedDate, 23) AS promised_date,
        CONVERT(NVARCHAR(10), o.ShippedDate, 23) AS shipped_date, o.TrackingNo AS tracking_no,
        i.ItemNo AS item_no, i.Name AS item_name, l.Quantity AS quantity, l.AllocatedQty AS ready_in_stock,
        COALESCE(p.FinishedQty, 0) AS finished_in_production, COALESCE(p.Status, N''-'') AS production_status
    FROM erp.SalesOrders o JOIN erp.Customers c ON c.CustomerId = o.CustomerId
    JOIN erp.SalesOrderLines l ON l.OrderId = o.OrderId JOIN erp.Items i ON i.ItemId = l.ItemId
    LEFT JOIN erp.ProductionOrders p ON p.OrderId = l.OrderId AND p.LineNum = l.LineNum
    WHERE LEN(LTRIM(RTRIM(@search))) >= 3
      AND (o.OrderNo = @search OR o.CustomerOrderNo = @search OR c.Name LIKE CONCAT(N''%'', @search, N''%''))
    ORDER BY CASE WHEN o.Status = N''Shipped'' THEN 1 ELSE 0 END, o.PromisedDate, o.OrderNo, l.LineNum;
END');

EXEC(N'CREATE OR ALTER PROCEDURE agent.usp_check_customer_order
    @order_json NVARCHAR(MAX)   -- order read from the PDF
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @vat NVARCHAR(40) = REPLACE(JSON_VALUE(@order_json, ''$.customer_vat''), N'' '', N'''');
    DECLARE @name NVARCHAR(100) = JSON_VALUE(@order_json, ''$.customer_name'');
    DECLARE @po NVARCHAR(40) = JSON_VALUE(@order_json, ''$.customer_order_no'');
    DECLARE @today DATE = COALESCE((SELECT CAST(Value AS DATE) FROM erp.Settings WHERE Name = N''DemoDate''), CAST(SYSDATETIME() AS DATE));
    DECLARE @cid INT = (SELECT TOP (1) CustomerId FROM erp.Customers WHERE VatNo = @vat OR Name = @name ORDER BY CASE WHEN VatNo = @vat THEN 0 ELSE 1 END);
    DECLARE @dup NVARCHAR(20) = (SELECT TOP (1) OrderNo FROM erp.SalesOrders WHERE CustomerId = @cid AND CustomerOrderNo = @po);
    IF @dup IS NULL
        SET @dup = (SELECT TOP (1) CONCAT(N''draft '', d.DraftId) FROM intake.OrderDrafts d JOIN erp.Customers c ON c.CustomerNo = d.CustomerNo WHERE c.CustomerId = @cid AND d.CustomerOrderNo = @po);

    CREATE TABLE #l (line INT NOT NULL PRIMARY KEY, item_no NVARCHAR(20) NULL, price DECIMAL(10,2) NULL, min_qty INT NULL);
    INSERT INTO #l (line, item_no, price, min_qty)
    SELECT CAST(j.[key] AS INT) + 1, i.ItemNo,
        COALESCE(cp.Price, CAST(ROUND(i.ListPrice * (1 - COALESCE(c.DiscountPct, 0) / 100), 2) AS DECIMAL(10,2))), i.MinOrderQty
    FROM OPENJSON(@order_json, ''$.lines'') j
    LEFT JOIN erp.CustomerItems ci ON ci.CustomerId = @cid AND ci.CustomerItemNo = JSON_VALUE(j.value, ''$.item_no'')
    LEFT JOIN erp.Items i ON i.ItemType = N''Product'' AND (i.ItemId = ci.ItemId OR i.ItemNo = JSON_VALUE(j.value, ''$.item_no''))
    LEFT JOIN erp.Customers c ON c.CustomerId = @cid
    LEFT JOIN erp.CustomerPrices cp ON cp.CustomerId = @cid AND cp.ItemId = i.ItemId AND cp.ValidTo >= @today;

    DECLARE @customer NVARCHAR(MAX) = (
        SELECT CustomerNo AS no, Name AS name, VatNo AS vat, Email AS email, CreditLimit AS credit_limit, OpenBalance AS open_balance, IsBlocked AS blocked
        FROM erp.Customers WHERE CustomerId = @cid FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
    DECLARE @lines NVARCHAR(MAX) = (SELECT line, item_no, price, min_qty FROM #l ORDER BY line FOR JSON PATH);

    SELECT CONCAT(CAST(N''{"customer":'' AS NVARCHAR(MAX)), COALESCE(@customer, N''null''), N'',"duplicate_of":'',
            CASE WHEN @dup IS NULL THEN N''null'' ELSE CONCAT(N''"'', @dup, N''"'') END, N'',"lines":'', COALESCE(@lines, N''[]''), N''}'') AS facts,
        COALESCE((SELECT STRING_AGG(item_no, N'','') FROM #l), N'''') AS items;
END');

EXEC(N'CREATE OR ALTER PROCEDURE agent.usp_save_order_draft
    @review_json NVARCHAR(MAX), @approved_by NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @customer NVARCHAR(10) = JSON_VALUE(@review_json, ''$.customer_no''), @po NVARCHAR(40) = JSON_VALUE(@review_json, ''$.customer_order_no'');
    IF @customer IS NULL OR @po IS NULL OR LEN(@approved_by) = 0
        SELECT 0 AS draft_id, N''Not saved: customer, order number or approver is missing.'' AS message;
    ELSE IF EXISTS (SELECT 1 FROM intake.OrderDrafts WHERE CustomerNo = @customer AND CustomerOrderNo = @po)
        SELECT DraftId AS draft_id, N''This order is already in the intake table.'' AS message FROM intake.OrderDrafts WHERE CustomerNo = @customer AND CustomerOrderNo = @po;
    ELSE
    BEGIN
        INSERT INTO intake.OrderDrafts (CustomerNo, CustomerOrderNo, TotalEur, Decision, Payload, ApprovedBy)
        VALUES (@customer, @po, CAST(JSON_VALUE(@review_json, ''$.total_eur'') AS DECIMAL(12,2)), JSON_VALUE(@review_json, ''$.decision''), @review_json, @approved_by);
        SELECT CAST(SCOPE_IDENTITY() AS INT) AS draft_id, N''Saved. The ERP import job will take it over.'' AS message;
    END
END');

EXEC(N'CREATE OR ALTER PROCEDURE agent.usp_save_supplier_delay
    @po_no NVARCHAR(20), @material NVARCHAR(20), @new_date NVARCHAR(10), @reason NVARCHAR(300) = NULL, @approved_by NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO intake.SupplierDelays (PurchaseNo, MaterialNo, OldDate, NewDate, Reason, ApprovedBy)
    SELECT h.PurchaseNo, i.ItemNo, l.ExpectedDate, TRY_CONVERT(DATE, @new_date, 23), @reason, @approved_by
    FROM erp.PurchaseOrders h JOIN erp.PurchaseOrderLines l ON l.PurchaseId = h.PurchaseId JOIN erp.Items i ON i.ItemId = l.ItemId
    WHERE h.PurchaseNo = @po_no AND h.Status = N''Open'' AND l.Quantity > l.ReceivedQty
      AND (COALESCE(@material, N'''') = N'''' OR i.ItemNo = @material) AND TRY_CONVERT(DATE, @new_date, 23) IS NOT NULL;
    DECLARE @saved INT = @@ROWCOUNT;
    SELECT @saved AS lines_saved, CASE WHEN @saved = 0 THEN N''Nothing saved: check the purchase order, material and date.'' ELSE N''Saved. The ERP import job will take it over.'' END AS message;
END');

EXEC(N'CREATE OR ALTER PROCEDURE agent.usp_write_log
    @user_name NVARCHAR(100), @action_name NVARCHAR(40), @detail NVARCHAR(1000) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO intake.AgentLog (UserName, ActionName, Detail) VALUES (@user_name, @action_name, @detail);
    SELECT N''ok'' AS result;
END');

SELECT (SELECT COUNT(*) FROM sys.tables) AS tables_created, (SELECT COUNT(*) FROM sys.procedures) AS procedures_created;
