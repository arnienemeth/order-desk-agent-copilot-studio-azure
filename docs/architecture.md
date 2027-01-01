# Architecture

## Layers

| Layer | Task | Why |
|---|---|---|
| Azure SQL, schema `erp` | Data of the simulated ERP | The agent only reads it, through procedures |
| Schema `agent` | Six stored procedures | The only thing the database account may run |
| Schema `intake` | Approved drafts and the log | ERP can take them over after its own checks |
| Python in the Code step | Dates, missing material, order checks | Calculated by code, not by a language model |
| SharePoint | Company documents | Terms, agreements and procedures, with the source in the answer |
| Copilot Studio, Outlook, Teams | Chat, e-mails, approvals | People stay in the tools they know |

## Procedures

| Procedure | Use | Writes |
|---|---|---|
| `agent.usp_order_status` | Finds orders | no |
| `agent.usp_planning_snapshot` | Stock, open production, material and capacity as one JSON | no |
| `agent.usp_check_customer_order` | Facts about the customer, prices and duplicates | no |
| `agent.usp_save_order_draft` | Saves an approved order draft | `intake` only |
| `agent.usp_save_supplier_delay` | Saves an approved new date | `intake` only |
| `agent.usp_write_log` | Writes the log | `intake` only |

## How the date is calculated

1. Open production is planned by the promised date. A new request goes into the free capacity behind it.
2. Material comes from stock, then from open purchase orders, then from a new purchase with the delivery time of the supplier.
3. Production starts the working day after the material arrives. Shipping is the next working day after production.
4. Weekends and holidays from ERP are not counted. The plan looks 500 working days ahead. Later dates are shown as "after".

The date in the demo ERP is fixed at 4 January 2027 (`erp.Settings`, `DemoDate`), so that test results stay the same.

## Where AI is used, and where not

| Step | AI |
|---|---|
| Understands the question and writes the answer | yes |
| Reads a customer order in PDF | yes |
| Reads a supplier e-mail | no, code looks for the order number, material and date |
| Calculates dates and finds problems | no |
| Writes the approval text and the reply to the customer | no |
| Decides | no, a person does |

## Other ERP systems

The agent does not know the ERP tables. It knows six procedures and one JSON format. With another ERP, these would have to be replaced by procedures, an API or a reporting copy of the data that return the same format. This project was **tested only with Azure SQL**. The on-premises data gateway, SAP, Oracle and other systems were not tested here.
