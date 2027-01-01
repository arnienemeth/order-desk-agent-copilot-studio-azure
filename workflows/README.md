# Workflows

Names of steps are important, the expressions use them. Every Code step uses Python, **structured output** and this open schema:

```json
{"type":"object","properties":{}}
```

Every SQL step is **Execute stored procedure (V2)** with the connection of the user `order_desk_agent`. An "expression" below is entered with the expression editor, without `@`.

## 1. Order Status (tool of the agent)

Input `search`. Step `Get order status` runs `agent.usp_order_status`. Output:

```
string(body('Get_order_status')?['ResultSets'])
```

## 2. Factory Planner (tool of the agent)

Inputs, all text: `action`, `item_no`, `quantity`, `due_date`, `po_no`, `material`, `new_date`. The agent writes `-` in fields it does not use.

1. `Get planning data`: procedure `agent.usp_planning_snapshot`, `items` = item_no and po_no, separated by a comma.
2. `Calculate`: Code step with [planner.py](../src/planner.py). Inputs: the seven fields and `snapshot`:

```
body('Get_planning_data')?['ResultSets']?['Table1']?[0]?['snapshot']
```

Output:

```
string(body('Calculate')?['output'])
```

## 3. Order Desk Audit Hook

Runs after every use of a tool and calls `agent.usp_write_log` with the user, the tool and a short detail.

## 4. Order Intake

| Step | Settings |
|---|---|
| Trigger | Outlook, when a new e-mail arrives, with attachments, subject filter `Purchase order` |
| `Read order` | Extract step, fields below |
| `Prepare order` | Code, [prepare_order.py](../src/prepare_order.py), inputs: the fields and `lines` |
| `Check order in ERP` | `agent.usp_check_customer_order` |
| `Get order planning data` | `agent.usp_planning_snapshot` |
| `review_order` | Code, [planner.py](../src/planner.py) |
| `Approval text` | Code, [approval_text.py](../src/approval_text.py) |
| `Approve order` | Approvals, start and wait, first to respond |
| Condition | outcome equals `Approve` |
| `Save order draft` | `agent.usp_save_order_draft`, only after approval |
| Draft an e-mail | Outlook, a draft to your own mailbox, nothing is sent |

Document for `Read order`:

```
json(concat('{"$content-type":"application/pdf","$content":"', first(triggerOutputs()?['body/attachments'])?['contentBytes'], '"}'))
```

Fields: `customer_name`, `customer_vat`, `customer_email`, `customer_order_no`, `order_date`, `requested_date` (dates as YYYY-MM-DD) and a list of lines with `item_no`, `description`, `quantity`, `unit_price`.

| Field | Expression |
|---|---|
| `order_json` in `Check order in ERP` and `review_order` | `string(body('Prepare_order')?['output'])` |
| `items` in `Get order planning data` | `body('Check_order_in_ERP')?['ResultSets']?['Table1']?[0]?['items']` |
| `action` in `review_order` | text `review_order` |
| `snapshot` in `review_order` | `body('Get_order_planning_data')?['ResultSets']?['Table1']?[0]?['snapshot']` |
| `facts` in `review_order` | `body('Check_order_in_ERP')?['ResultSets']?['Table1']?[0]?['facts']` |
| `review` in `Approval text`, `review_json` in `Save order draft` | `string(body('review_order')?['output'])` |
| Title and details of the approval | `body('Approval_text')?['output']?['title']`, `...?['details']` |
| Left side of the condition | `body('Approve_order')?['outcome']` |
| `approved_by` | `first(body('Approve_order')?['responses'])?['responder']?['userPrincipalName']` |
| Subject and body of the draft | `body('Approval_text')?['output']?['reply_subject']`, `...?['reply_html']` |

## 5. Supplier Delay

| Step | Settings |
|---|---|
| Trigger | Outlook, when a new e-mail arrives, subject filter `Delay of delivery` |
| `Read delay` | Code, [read_delay.py](../src/read_delay.py), inputs `subject`, `body`, `sender` = `triggerOutputs()?['body/subject']`, `['body/body']`, `['body/from']` |
| `Get delay data` | `agent.usp_planning_snapshot`, `items` = `body('Read_delay')?['output']?['po_no']` |
| `Delay impact` | Code, [planner.py](../src/planner.py), `action` = `supplier_email`, `mail` = `string(body('Read_delay')?['output'])`, `snapshot` = `body('Get_delay_data')?['ResultSets']?['Table1']?[0]?['snapshot']` |
| `Approve delay` | Approvals, `title` and `details` from `body('Delay_impact')?['output']` |
| Condition | `body('Approve_delay')?['outcome']` equals `Approve` |
| `Save supplier delay` | `agent.usp_save_supplier_delay`, fields `po_no`, `material`, `new_date`, `reason` from `body('Delay_impact')?['output']`, `approved_by` as in Order Intake |

## 6. Morning Overview

| Step | Settings |
|---|---|
| Trigger | Schedule, Monday to Friday, 7:30 |
| `Get morning data` | `agent.usp_planning_snapshot`, `items` = `-` |
| `Morning text` | Code, [planner.py](../src/planner.py), `action` = `morning`, `snapshot` = `body('Get_morning_data')?['ResultSets']?['Table1']?[0]?['snapshot']` |
| `Send overview` | Teams, post a message in a chat, text `body('Morning_text')?['output']?['message']` |

The demo date is fixed, so the message is the same every day. Keep this workflow turned off after the test.
