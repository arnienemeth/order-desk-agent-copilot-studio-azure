# Cost

Measured in this project in December 2026 and January 2027. The price of one Copilot Credit was USD 0.01 with pay-as-you-go billing.

| Item | Credits | USD |
|---|---|---|
| One question to the agent | about 2.3 | 0.023 |
| One customer order, from e-mail to draft | 31.1 and 32.6 (two runs) | about 0.32 |
| One run of the workflow Order Status | 0.39 | 0.004 |
| One Code step | 0.13 | 0.001 |

- The database uses the free offer of Azure SQL. It pauses when the monthly free amount is used up, and a company would normally choose a paid database.
- The whole Azure and Copilot Studio account, which is also used by other projects, rose by about **EUR 3.50** between 27 and 31 December 2026. That period covers the main part of the build and of the tests. The cost of January was not visible yet.

Prices and licence rules change, so check them with Microsoft before you plan a budget.

## Estimate for a whole company, EUR per month

| | 20 people | 50 people | 100 people |
|---|---|---|---|
| Questions / PDF orders per working day | 10 / 5 | 30 / 10 | 60 / 20 |
| Questions to the agent | 5 | 14 | 27 |
| Orders by e-mail | 31 | 63 | 126 |
| **Running AI cost** | **36** | **77** | **153** |

Assumptions: 21 working days, 2.3 credits per question, 32 credits per order, USD 0.01 per credit, EUR 0.9365 for USD 1. The number of questions and orders is our assumption, so put in your own. The demo video shows these numbers rounded up. Supplier Delay and Morning Overview add less than EUR 1.

**Not included:** Microsoft 365, the database, setup, the connection to a real ERP, support and tax.

## Reading a PDF is the expensive part

The Code steps of Order Intake cost only 0.13 credit each, so almost the whole cost most likely comes from the step that reads the PDF with AI. In the [Invoice Hub](https://github.com/arnienemeth/invoice-hub-copilot-studio-azure) project an Azure Function with Document Intelligence read the document, and one invoice used about 1.4 credits plus the Azure services. With many orders a company should test that way first. It is not built in this project.

Supplier Delay and Morning Overview do not use AI to read or write.

Set a budget alert in Azure Cost Management before you start, and publish a workflow with an e-mail trigger only when you need it.
