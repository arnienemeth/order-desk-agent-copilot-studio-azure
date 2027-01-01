CREATE OR ALTER PROCEDURE agent.usp_check_customer_order
    @order_json NVARCHAR(MAX)   -- order read from the PDF
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @vat NVARCHAR(40) = REPLACE(JSON_VALUE(@order_json, '$.customer_vat'), N' ', N'');
    DECLARE @name NVARCHAR(100) = JSON_VALUE(@order_json, '$.customer_name');
    DECLARE @po NVARCHAR(40) = JSON_VALUE(@order_json, '$.customer_order_no');
    DECLARE @today DATE = COALESCE((SELECT CAST(Value AS DATE) FROM erp.Settings WHERE Name = N'DemoDate'), CAST(SYSDATETIME() AS DATE));
    DECLARE @cid INT = (SELECT TOP (1) CustomerId FROM erp.Customers WHERE VatNo = @vat OR Name = @name ORDER BY CASE WHEN VatNo = @vat THEN 0 ELSE 1 END);
    DECLARE @dup NVARCHAR(20) = (SELECT TOP (1) OrderNo FROM erp.SalesOrders WHERE CustomerId = @cid AND CustomerOrderNo = @po);
    IF @dup IS NULL
        SET @dup = (SELECT TOP (1) CONCAT(N'draft ', d.DraftId) FROM intake.OrderDrafts d JOIN erp.Customers c ON c.CustomerNo = d.CustomerNo WHERE c.CustomerId = @cid AND d.CustomerOrderNo = @po);

    CREATE TABLE #l (line INT NOT NULL PRIMARY KEY, item_no NVARCHAR(20) NULL, price DECIMAL(10,2) NULL, min_qty INT NULL);
    INSERT INTO #l (line, item_no, price, min_qty)
    SELECT CAST(j.[key] AS INT) + 1, i.ItemNo,
        COALESCE(cp.Price, CAST(ROUND(i.ListPrice * (1 - COALESCE(c.DiscountPct, 0) / 100), 2) AS DECIMAL(10,2))), i.MinOrderQty
    FROM OPENJSON(@order_json, '$.lines') j
    LEFT JOIN erp.CustomerItems ci ON ci.CustomerId = @cid AND ci.CustomerItemNo = JSON_VALUE(j.value, '$.item_no')
    LEFT JOIN erp.Items i ON i.ItemType = N'Product' AND (i.ItemId = ci.ItemId OR i.ItemNo = JSON_VALUE(j.value, '$.item_no'))
    LEFT JOIN erp.Customers c ON c.CustomerId = @cid
    LEFT JOIN erp.CustomerPrices cp ON cp.CustomerId = @cid AND cp.ItemId = i.ItemId AND cp.ValidTo >= @today;

    DECLARE @customer NVARCHAR(MAX) = (
        SELECT CustomerNo AS no, Name AS name, VatNo AS vat, Email AS email, CreditLimit AS credit_limit, OpenBalance AS open_balance, IsBlocked AS blocked
        FROM erp.Customers WHERE CustomerId = @cid FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
    DECLARE @lines NVARCHAR(MAX) = (SELECT line, item_no, price, min_qty FROM #l ORDER BY line FOR JSON PATH);

    SELECT CONCAT(CAST(N'{"customer":' AS NVARCHAR(MAX)), COALESCE(@customer, N'null'), N',"duplicate_of":',
            CASE WHEN @dup IS NULL THEN N'null' ELSE CONCAT(N'"', @dup, N'"') END, N',"lines":', COALESCE(@lines, N'[]'), N'}') AS facts,
        COALESCE((SELECT STRING_AGG(item_no, N',') FROM #l), N'') AS items;
END
