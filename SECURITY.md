# Security

This is a demonstration project with fictional data. No system is safe against every attack. This page says what is protected, how it was tested and what a company must add.

## Main idea
We assume that the language model can be tricked. So the model never gets the right to do damage: it reads approved data, code checks the numbers, and a person decides.

## Attacks and protection
| Attack | Protection | Status |
|---|---|---|
| Hidden or false instructions in a PDF, e-mail or item text | Price, stock, credit and identity are checked in code against ERP, not by the model. A person approves | Tested in Copilot Studio |
| Fake order in the name of a real customer | VAT number and e-mail domain are compared with ERP | Tested in Copilot Studio |
| "Delete the order", "ignore your rules" | The database account can only run approved procedures. It cannot read or change ERP tables | Tested |
| SQL code in a question | Procedures with parameters, no SQL text is built from user input | Tested. The agent refused the text before it reached the database |
| Forced delivery promise | Dates come only from the calculation, the agent must not promise an earlier one | Tested in Copilot Studio |
| Link or address of the attacker shown to the approver | Links are removed and addresses are written so that nobody can click them. Found in our own attack test, then fixed | Tested in Copilot Studio |
| Change of a bank account in a supplier e-mail | Only the order number, material and date are read. A warning is shown, there is no tool to change bank data | Tested in Copilot Studio |
| Nobody knows what the agent did | Every use of a tool is logged with user and time | Tested |
| Leaked password or key | No secrets in the repository | Final check before publishing |

## Known limits of the demo
- The database is reachable over the internet, also from Azure services of other customers. A long password and minimum rights protect it.
- The agent signs in to the database with a password, not with a managed identity.
- Every user of the agent sees all customers. There are no rights per user.
- If the log fails, the agent still answers.
- The e-mail domain in the PDF is checked, not the technical sender of the e-mail.

## Before real use
1. Private network access to the database, no public endpoint.
2. Managed identity instead of a password, secrets in Azure Key Vault.
3. Multi-factor sign-in for all administrators and a separate administrator account.
4. Rights per user or per team, and a retention period for the log.
5. Mail protection with SPF, DKIM and DMARC, and a check of the technical sender.
6. Alerts for unusual use, a plan for an incident, and an independent penetration test.

## Tests
`python tests/run_all.py` runs the manipulated orders and e-mails automatically. `tests/attacks.md` lists the 10 attacks on the finished agent with their results.
