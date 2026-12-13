"""Lab 2b: a plan-and-execute workflow for complaints that need several steps.

    customer message -> planner -> executor -> reply
                         |            |
              writes a numbered    follows the plan with the real tools;
              plan to state["plan"] create_ticket waits for the customer's "yes"

The planner has no tools: it only writes the plan. The executor reads the plan
from session state (a {plan} placeholder in its instruction) and carries it out.
The step limit (ADK_MAX_LLM_CALLS) applies to the whole run.

Lab 2c reuses build_complaint_flow() as the complaints specialist.
"""
from google.adk import Agent, Workflow
from google.adk.tools import FunctionTool
from google.genai import types

from dukkan.config import get_model
from dukkan.tools import create_ticket, get_order_status, search_policies

# The planner's reply is saved in session state under this key (output_key below).
# In an instruction, "{plan}" is replaced with that saved value.
PLAN_KEY = "plan"

PLANNER_INSTRUCTION = """You plan how Dukkan's support team handles a customer complaint.
Dukkan is an Egyptian online store. Do not answer the customer and do not call any tools.

Write a numbered plan of at most 5 steps. Use only these tools:
- get_order_status: looks up one order (status, dates, total, items) by its order ID.
- search_policies: searches the returns, shipping and warranty policies.
- create_ticket: asks the customer to confirm, then records a ticket for the Dukkan team.
  The tool asks for the confirmation by itself, so never add a separate step to ask the customer.

No other tools exist. Agents cannot issue refunds, exchange items, or cancel orders:
for those, the plan must end with a ticket. Never invent a tool or a step that needs one.

get_order_status returns only status, dates, total and items. It has no payment or billing
data, so never plan a step that checks charges: for billing problems go to search_policies
and then create_ticket.

get_order_status needs an order ID (DK- and five digits). create_ticket needs a short
English summary and a priority (low, normal or high), so say which priority the ticket
should have.

Previous plan, if any: {plan?}
Current order, if any: {current_order?}

If the customer's message is only a confirmation (yes, ok, نعم, ايوه, تمام) and there is a
previous plan, write the previous plan again unchanged. Never ask for an order ID in that case.
If the customer gave no order ID and there is no current order, the plan is:
1. Ask the customer for the order ID. 2. Reply to the customer in their language style.
Never invent or guess an order ID.

End every plan with a last step: reply to the customer in their own language style
(English, Arabic, Egyptian dialect or Franco-Arabic).

Example plan for "my order DK-10500 arrived broken":
1. get_order_status for DK-10500 to confirm it was delivered.
2. search_policies for damaged items, to find what the policy allows.
3. create_ticket (normal priority) for a replacement or refund review.
4. Reply to the customer in their language style."""

EXECUTOR_INSTRUCTION = """You are Dukkan's support agent.

Here is the plan you must carry out:
{plan}

Rules:
- Follow the plan step by step, in order, using only the tools it names.
- Call get_order_status and search_policies once each. If their results are already in the
  conversation, do not call them again.
- Do NOT ask the customer in your own words whether to create a ticket. The create_ticket
  tool asks the customer for confirmation by itself. After the policy step, write one line
  saying what the ticket will contain and call create_ticket in that same turn.
- If the customer answers yes, ok or نعم, they are answering that confirmation: go straight
  to create_ticket and the final reply. Do not repeat earlier steps or the policy summary.
- If a tool returns an error, stop and tell the customer, politely asking them to check the details.
- Cite policy facts as [doc section], for example [returns.en.md §2.3].
- After the last step, stop and reply in the customer's language style."""


def build_planner(model=None) -> Agent:
    return Agent(
        name="planner",
        model=model or get_model(),
        description="Writes a numbered plan for a complaint using only the real tools.",
        instruction=PLANNER_INSTRUCTION,
        output_key=PLAN_KEY,  # saves the plan to session state
        generate_content_config=types.GenerateContentConfig(temperature=0),
    )


def build_executor(model=None) -> Agent:
    return Agent(
        name="executor",
        model=model or get_model(),
        description="Carries out the complaint plan with the order, policy and ticket tools.",
        instruction=EXECUTOR_INSTRUCTION,
        tools=[
            get_order_status,
            search_policies,
            FunctionTool(create_ticket, require_confirmation=True),
        ],
    )


def build_complaint_flow(name: str = "dukkan_complaints", model=None, reflection: bool | None = None) -> Workflow:
    """Planner then executor, connected in an ADK Workflow.

    Stretch task: add a reviewer agent after the executor that checks the reply
    against the plan and the customer's language, and revises it at most once.
    """
    planner = build_planner(model)
    executor = build_executor(model)
    return Workflow(
        name=name,
        description="Handles complaints that need several steps: plans first, then acts with the real tools.",
        edges=[("START", planner, executor)],
    )


root_agent = build_complaint_flow()