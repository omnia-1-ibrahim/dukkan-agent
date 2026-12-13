# Lab 2c — ADK team vs LangGraph / LangChain

Team: ____  ·  We ran: LangGraph and LangChain (both)  ·  Model: gemini-3.5-flash-lite

## Routing results on the same 8 messages

| | ADK coordinator (`run_routing.py`) | LangChain | LangGraph |
| --- | --- | --- | --- |
| Routed correctly (of 8) | 7 | 6 | 5 (3 failed with errors, see below) |
| Messages it got wrong | T8 (Franco "wrong colour" went to complaints instead of returns) | T6 (rude courier and crushed box: answered from the returns policy) and T7 (charged twice: only offered a ticket in plain text) | T1 (503 high demand), T6 and T7 (400 "Requests ending with a model turn are not supported"): errors, not routing choices |
| Model calls per message (roughly) | 3 to 4 (coordinator, specialist, then one more after each tool call) | 2 to 4 (one agent, a call after each tool) | 3 to 6 (router, then for complaints a planner, then the specialist and one more call after each tool) |

## Five lines

1. **How routing is defined:** ADK: the coordinator has `sub_agents` and picks one by reading their descriptions (with examples in four language styles). LangChain: there is no routing, one agent has all 4 tools and decides alone; the script infers the job from the tools it called. LangGraph: an explicit graph. A `route` node asks the model for a structured decision (`RouteDecision`: orders, returns or complaints) and stores it in state. A conditional edge (`pick_specialist`, a plain function we wrote) sends the message to the matching specialist. Complaints go through a `plan_complaint` node first, then the `complaints` agent.
2. **Where state lives:** ADK: session state (`current_order`, `plan`), kept across messages. LangChain: the message list per `thread_id`; in `--chat` every message got a new thread_id, so the agent forgot the order ID and our "yes". LangGraph: an explicit typed `SupportState` (messages, route, plan), saved by the checkpointer per thread.
3. **How approval works:** ADK: `FunctionTool(..., require_confirmation=True)`, shown in the web UI as "Approval requested", then "Approved". LangChain: `HumanInTheLoopMiddleware` pauses before create_ticket and create_return_request and asks y/n in the terminal. In our chat the pause never appeared, because the agent asked in plain text instead of calling the tool. LangGraph: the two writing tools call `interrupt()`, so the graph pauses with its state saved until we resume it with a decision.
4. **How we debugged it:** ADK web shows each transfer_to_agent and tool call in a trace. For LangChain and LangGraph we only had the printed score table and the `[tools: ...]` note. We hit a 503 (Gemini high demand), a 400 in LangGraph (the planner adds an AI message at the end, and Gemini rejects conversations that end with a model turn), and `temperature` not supported by Gemini through LiteLLM (fixed with `litellm.drop_params = True`).
5. **Which we'd pick for Dukkan, and why:** ADK. In our run it kept `current_order` and the `plan` across messages, and its approval step always appeared before a record was written, whereas LangChain forgot the order ID in `--chat` and skipped the pause. It also routed best (7/8), and the web UI trace made every transfer and tool call easy to debug.