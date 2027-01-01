# Setup guide

You need an Azure subscription, Copilot Studio (pay-as-you-go is enough) and Microsoft 365 with Outlook, Teams and SharePoint. The SQL Server connector is a premium connector. Set a **budget alert in Azure Cost Management first**.

## 1. Check the logic on your computer

```bash
pip install -r requirements.txt
python tests/run_all.py
```

## 2. Database

1. Create an Azure SQL database. The free offer is enough. Choose that it pauses when the free amount is used up.
2. Open the Query editor and run the scripts `01` to `04` from [database](../database) in this order.
3. In `05_agent_user.sql` replace `CHANGE_ME` with your own long password and run it. Do not save the password in the file.
4. Run `06_check.sql` and compare the results with the expected values.

## 3. Documents

Upload the files from `documents/company_documents` to a SharePoint library.

## 4. Workflows

Create them by [workflows/README.md](../workflows/README.md). In the connection use the user `order_desk_agent`, **never the administrator**.

## 5. Agent

1. Create an agent and paste [agent/instructions.md](../agent/instructions.md).
2. Add Order Status and Factory Planner as tools, and the SharePoint library as knowledge.
3. Add Order Desk Audit Hook, so that every use of a tool is logged.
4. Publish it to Teams.

## 6. Test

1. Ask the questions in [tests/questions.md](../tests/questions.md).
2. Send orders from `documents/customer_orders` to your own mailbox with the subject `Purchase order ...`.
3. Run the attacks in [tests/attacks.md](../tests/attacks.md), only against your own copy.
4. Turn off Order Intake, Supplier Delay and Morning Overview when you do not use them.

Read [SECURITY.md](../SECURITY.md) before you connect any real data.
