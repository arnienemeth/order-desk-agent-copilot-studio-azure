CREATE OR ALTER PROCEDURE agent.usp_save_supplier_delay
    @po_no NVARCHAR(20), @material NVARCHAR(20), @new_date NVARCHAR(10), @reason NVARCHAR(300) = NULL, @approved_by NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO intake.SupplierDelays (PurchaseNo, MaterialNo, OldDate, NewDate, Reason, ApprovedBy)
    SELECT h.PurchaseNo, i.ItemNo, l.ExpectedDate, TRY_CONVERT(DATE, @new_date, 23), @reason, @approved_by
    FROM erp.PurchaseOrders h JOIN erp.PurchaseOrderLines l ON l.PurchaseId = h.PurchaseId JOIN erp.Items i ON i.ItemId = l.ItemId
    WHERE h.PurchaseNo = @po_no AND h.Status = N'Open' AND l.Quantity > l.ReceivedQty
      AND (COALESCE(@material, N'') = N'' OR i.ItemNo = @material) AND TRY_CONVERT(DATE, @new_date, 23) IS NOT NULL;
    DECLARE @saved INT = @@ROWCOUNT;
    SELECT @saved AS lines_saved, CASE WHEN @saved = 0 THEN N'Nothing saved: check the purchase order, material and date.' ELSE N'Saved. The ERP import job will take it over.' END AS message;
END
