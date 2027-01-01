CREATE OR ALTER PROCEDURE agent.usp_save_order_draft
    @review_json NVARCHAR(MAX), @approved_by NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @customer NVARCHAR(10) = JSON_VALUE(@review_json, '$.customer_no'), @po NVARCHAR(40) = JSON_VALUE(@review_json, '$.customer_order_no');
    IF @customer IS NULL OR @po IS NULL OR LEN(@approved_by) = 0
        SELECT 0 AS draft_id, N'Not saved: customer, order number or approver is missing.' AS message;
    ELSE IF EXISTS (SELECT 1 FROM intake.OrderDrafts WHERE CustomerNo = @customer AND CustomerOrderNo = @po)
        SELECT DraftId AS draft_id, N'This order is already in the intake table.' AS message FROM intake.OrderDrafts WHERE CustomerNo = @customer AND CustomerOrderNo = @po;
    ELSE
    BEGIN
        INSERT INTO intake.OrderDrafts (CustomerNo, CustomerOrderNo, TotalEur, Decision, Payload, ApprovedBy)
        VALUES (@customer, @po, CAST(JSON_VALUE(@review_json, '$.total_eur') AS DECIMAL(12,2)), JSON_VALUE(@review_json, '$.decision'), @review_json, @approved_by);
        SELECT CAST(SCOPE_IDENTITY() AS INT) AS draft_id, N'Saved. The ERP import job will take it over.' AS message;
    END
END
