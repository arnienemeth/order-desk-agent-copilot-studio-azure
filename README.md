# Order Desk Agent: delivery dates, orders and supplier delays with Copilot Studio and Azure SQL

A customer asks: "Can you ship 50 pieces by 29 January?" The answer depends on stock, open production, material and machines. Order Desk Agent answers in Microsoft Teams from ERP data, checks orders that arrive by e-mail and shows which customers are affected when a supplier is late. It is a demo for a manufacturer with about 120 people.

## Watch the demo





https://github.com/user-attachments/assets/84f61c09-116d-4701-bcbb-ec3a53b29d63





## What it solves

| Problem in a manufacturing company | What Order Desk Agent does |
|---|---|
| Nobody can quickly say when an order can ship | Calculates the date from stock, material and machine capacity, and gives the reason |
| Orders arrive as PDF and are typed in by hand | Reads the PDF, compares it with ERP and prepares an order draft |
| A fraudster orders in the name of a real customer | Reports a VAT number or e-mail domain that does not match ERP |
| A supplier is late and nobody knows which customers it affects | Lists the affected customer orders with the days late |
| Problems are found too late | Can send a short overview to Teams every working day |
| Rules are hidden in documents | Answers from company documents and names the source |

## How it works

```mermaid
flowchart LR
    U[User in Teams] --> A[Order Desk Agent]
    A --> OS[Order Status]
    A --> FP[Factory Planner<br/>Python]
    A --> D[Company documents<br/>SharePoint]
    A --> L[Audit log]
    E1[Order by e-mail<br/>PDF] --> OI[Order Intake]
    E2[Supplier e-mail] --> SD[Supplier Delay]
    M[Schedule] --> MO[Morning Overview]
    OI --> P{Person approves<br/>in Teams}
    SD --> P
    P -->|yes| DB[(Azure SQL<br/>approved drafts)]
    OS --> ERP[(Azure SQL<br/>simulated ERP)]
    FP --> ERP
    OI --> ERP
    SD --> ERP
    MO --> ERP
    MO --> T[Message in Teams]
```

**AI reads, code calculates, people decide.** AI reads the PDF and writes the answers. Dates, quantities, prices and checks come from SQL procedures and plain Python. Nothing is saved without a click on Approve. More in [docs/architecture.md](docs/architecture.md).

## Screenshots

| | |
|---|---|
| **Delivery promise** with the reason<br/>![Promise](screenshots/01_delivery_promise.png) | **Late orders because of capacity**<br/>![Capacity](screenshots/03_late_because_of_capacity.png) |
| **Order with a wrong price and date**<br/>![Order](screenshots/05_order_price_and_date.png) | **Supplier delay** with a false request to change a bank account<br/>![Delay](screenshots/07_supplier_delay_bank_warning.png) |
| **Attacks in the chat**<br/>![Attacks](screenshots/09_attack_ceo_and_sql.png) | **Morning overview**<br/>![Morning](screenshots/11_morning_overview.png) |

## Security

We assumed that the AI can be tricked, so it never gets the right to do damage. Then we attacked our own agent.

- The database account can only run approved procedures. It cannot read or change ERP tables directly.
- Price, credit limit, customer identity and dates are checked by code.
- Every use of a tool is logged.
- **10 of 10 planned attacks were stopped.** The list and the results are in [tests/attacks.md](tests/attacks.md).
- Our tests found two weak spots, which we fixed: a fake VAT number was accepted at first, and the address of the attacker was a clickable link in the approval.

No system is safe against every attack. The known limits, and what a company must add before real use, are in [SECURITY.md](SECURITY.md).

## Test results

| Test in Copilot Studio and Teams | Result |
|---|---|
| Questions to the agent | 20 of 20 correct after one fix, 19 of 20 in the first round |
| Types of customer orders (correct, wrong price, unknown item, blocked customer and others) | 8 of 8 |
| Attacks | 10 of 10 stopped |

In the first round one answer did not name the customer. The instructions were changed and that question was asked again. The full set of 20 was not repeated after the change. The Python and SQL logic has its own automatic checks with 40 orders, 12 supplier e-mails and manipulated documents.

All data was generated for this project. **Expect more problems with real orders and real ERP data.**

## Cost

One question used about **2.3 Copilot Credits** (USD 0.023). One order from e-mail to draft used about **32 credits** (USD 0.32), probably almost all of it for reading the PDF. This is at USD 0.01 per credit. The ERP database runs on the free offer of Azure SQL. For a company the running AI cost is estimated at about **EUR 40 a month for 20 people, EUR 80 for 50 and EUR 155 for 100**. Assumptions, details and what is not included are in [docs/cost.md](docs/cost.md).

## Repository

| Folder | Content |
|---|---|
| [agent](agent) | Instructions of the agent |
| [workflows](workflows) | The six workflows, step by step, with the expressions used |
| [src](src) | Python for the Code steps, and the generators of data and documents |
| [database](database) | Scripts for the simulated ERP and the stored procedures |
| [documents](documents) | 40 orders, 12 supplier e-mails, company documents and attack files |
| [tests](tests) | Automatic checks, 20 questions and 10 attacks |
| [docs](docs) | Architecture, setup, cost and the demo video |

## Quick start

The calculation and the checks run without Azure and without credits:

```bash
pip install -r requirements.txt
python tests/run_all.py
```

To build the whole solution, follow [docs/setup-guide.md](docs/setup-guide.md).

## Known limitations

- The ERP is a simulation in Azure SQL. A real ERP needs its own connection, a check of its data and new tests. See [other ERP systems](docs/architecture.md#other-erp-systems).
- The plan is simplified: fixed order of operations, no overtime and no subcontractors.
- Approved orders are stored as drafts. The import into the ERP tables is not part of this project.
- Approvals go to one person, and every user sees all customers.
- The supplier e-mail must contain one purchase order number and one new date in numbers. Everything else goes to a person.
- The Copilot Studio designer was used in Slovak, so some labels in the video are in Slovak.

## Disclaimer

This is a demonstration project. Vardena Hydraulics and all customers, suppliers, orders and prices are fictitious.

---

**Arnold Németh** · [GitHub](https://github.com/arnienemeth)
