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

Example: 50 questions on each of 21 working days are 1,050 questions, or about 2,415 credits and USD 24 a month.

Example: 20 orders on each of 21 working days are 420 orders, or about 13,400 credits and USD 134 a month.

The database, Microsoft 365 licences, support and tax are not included. Prices and licence rules change, so check them with Microsoft before you plan a budget.

## Reading a PDF is the expensive part

The Code steps of Order Intake cost only 0.13 credit each, so almost the whole cost most likely comes from the step that reads the PDF with AI. In the [Invoice Hub](https://github.com/arnienemeth/invoice-hub-copilot-studio-azure) project an Azure Function with Document Intelligence read the document, and one invoice used about 1.4 credits plus the Azure services. With many orders a company should test that way first. It is not built in this project.

Supplier Delay and Morning Overview do not use AI to read or write.

Set a budget alert in Azure Cost Management before you start, and publish a workflow with an e-mail trigger only when you need it.
