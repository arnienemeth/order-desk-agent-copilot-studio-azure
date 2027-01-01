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
