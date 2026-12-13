# Lab 2b notes — plan-and-execute complaints

Team: ____  ·  Model: ____

For each complaint, copy the plan from session state (ADK web: the **State** tab, key `plan`) and note what the executor did (the **Trace** / **Events** tab).

| # | Complaint | Plan (short) | Did the executor follow it? | Ticket only after "yes"? |
| --- | --- | --- | --- | --- |
| 1 | DK-10517 is late and the box arrived damaged | get_order_status → search_policies → create_ticket (normal) → reply | Yes. All 4 steps in order; cited [shipping.en.md §4] and [returns.en.md §2.3]. | Yes. "Approval requested", then "Approved", then ticket T-9FF07F24. |
| 2 | طلبت مقاس غلط في DK-10490 وعايز أبدله | get_order_status → search_policies (size exchange) → create_ticket (normal) → reply in Egyptian dialect | Yes. Cited [returns.en.md §4] and replied in Egyptian dialect. | Yes. "Approval requested", then "Approved", then ticket T-D0D9BB63. |
| 3 | I was charged twice for DK-10533 | search_policies → create_ticket (normal, financial review) → reply | Yes. 3 steps, no invented billing check. | Yes. "Approval requested", then "Approved", then ticket T-DD792F29. |

## The bad plan we fixed (step 5)

- What was wrong (an invented tool? a skipped check? too many steps?):
  - A skipped step and a wrong plan on every confirmation. When we answered "yes" or "ok", the planner ran again with only that word, saw no order ID, and replaced the good plan with "ask the customer for the order ID". So `create_ticket` never ran. In one run it even planned for an invented order ID (DK-12345).
  - After that, the executor restarted from step 1 on every message and asked "would you like a ticket?" in plain text, so the tool's own confirmation never appeared.
  - In complaint 3, the first plan had a step "check the billing status", but `get_order_status` returns no payment or billing data (an impossible check).
- What we changed in the planner's instruction:
  - Gave the planner the previous plan and the current order (`{plan?}` and `{current_order?}`), and told it to repeat the previous plan unchanged when the message is only a confirmation.
  - Told it never to ask for an order ID when there is a previous plan, and never to invent or guess an order ID.
  - Said that `get_order_status` returns only status, dates, total and items, so no plan may check charges or payments.
  - Removed "after the customer confirms" from the ticket step, because `create_ticket` asks for the confirmation by itself.
  - (Executor) Call each lookup once, never ask about the ticket in plain text, and call `create_ticket` in the same turn.
- The plan after the change:
  1. search_policies for billing and double charge issues to check Dukkan's procedure.
  2. create_ticket (normal priority) to report the double charge on order DK-10533 for financial review.
  3. Reply to the customer in their language style.