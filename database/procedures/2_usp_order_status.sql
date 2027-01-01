CREATE OR ALTER PROCEDURE agent.usp_order_status
    @search NVARCHAR(100)   -- our order number, customer order number, or a part of the customer name
AS
BEGIN
    SET NOCOUNT ON;
    SELECT TOP (10) o.OrderNo AS order_no, c.Name AS customer, o.CustomerOrderNo AS customer_order_no, o.Status AS status,
        CONVERT(NVARCHAR(10), o.OrderDate, 23) AS order_date, CONVERT(NVARCHAR(10), o.PromisedDate, 23) AS promised_date,
        CONVERT(NVARCHAR(10), o.ShippedDate, 23) AS shipped_date, o.TrackingNo AS tracking_no,
        i.ItemNo AS item_no, i.Name AS item_name, l.Quantity AS quantity, l.AllocatedQty AS ready_in_stock,
        COALESCE(p.FinishedQty, 0) AS finished_in_production, COALESCE(p.Status, N'-') AS production_status
    FROM erp.SalesOrders o JOIN erp.Customers c ON c.CustomerId = o.CustomerId
    JOIN erp.SalesOrderLines l ON l.OrderId = o.OrderId JOIN erp.Items i ON i.ItemId = l.ItemId
    LEFT JOIN erp.ProductionOrders p ON p.OrderId = l.OrderId AND p.LineNum = l.LineNum
    WHERE LEN(LTRIM(RTRIM(@search))) >= 3
      AND (o.OrderNo = @search OR o.CustomerOrderNo = @search OR c.Name LIKE CONCAT(N'%', @search, N'%'))
    ORDER BY CASE WHEN o.Status = N'Shipped' THEN 1 ELSE 0 END, o.PromisedDate, o.OrderNo, l.LineNum;
END
