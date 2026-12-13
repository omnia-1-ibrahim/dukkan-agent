"""Lab 2c: Dukkan as a team — one coordinator and three specialists.

    dukkan_coordinator (no tools: it only routes)
      ├── order_agent       get_order_status                          read-only
      ├── returns_agent     search_policies, create_return_request    writes need confirmation
      └── complaints_agent  the Lab 2b plan-and-execute workflow      tickets need confirmation

The coordinator hands the conversation to one specialist with ADK's built-in
transfer_to_agent (ADK adds it automatically when an agent has sub_agents).
The coordinator reads each specialist's description to decide, so write
descriptions with examples, including Arabic and Franco-Arabic ones.

The specialists use SPECIALIST_MODEL if it is set in .env; the coordinator
uses DUKKAN_MODEL.
"""
from google.adk import Agent
from google.adk.tools import FunctionTool
from google.genai import types

from dukkan.config import get_model
from dukkan.tools import create_return_request, get_order_status, search_policies
from dukkan_complaints.agent import build_complaint_flow

LANGUAGE_RULE = "Reply in the customer's language style: English, Arabic, Egyptian dialect or Franco-Arabic."
HAND_BACK_RULE = "If the customer asks about something outside your job, transfer back to dukkan_coordinator."


def build_order_agent(model=None) -> Agent:
    return Agent(
        name="order_agent",
        model=model or get_model("SPECIALIST_MODEL"),
        description=(
            "Answers simple questions about where an order is, its status, its items, its total "
            "or its delivery date. Examples: 'where is my order DK-10482?', 'فين طلبي؟', "
            "'امتى الاوردر هيوصل', 'order DK-10500 fein?'. Read-only: it changes nothing."
            "el order wesel bas el lon ghalat, 3ayez abaddel"
        ),
        instruction=(
            "You are Dukkan's order specialist. Use get_order_status to answer questions about one order.\n"
            "If the customer gave no order ID (DK- and five digits), ask for it. If the tool returns an error, "
            "ask the customer to check the number. You cannot change, cancel or refund anything.\n"
            + LANGUAGE_RULE + " " + HAND_BACK_RULE
        ),
        tools=[get_order_status],
    )


def build_returns_agent(model=None) -> Agent:
    return Agent(
        name="returns_agent",
        model=model or get_model("SPECIALIST_MODEL"),
        description=(
            "Handles returns, exchanges and refund rules: what the policy allows and recording a return "
            "request for a delivered order. Examples: 'can I return the jacket?', 'عايز ارجع المنتج', "
            "'3ayez a3mel return', 'عايز ابدل المقاس', 'how long do refunds take?'."
        ),
        instruction=(
            "You are Dukkan's returns specialist. Use search_policies first and cite facts as [doc section], "
            "for example [returns.en.md §2.3].\n"
            "Only after the policy allows it, say in one line what the return request will contain, then call "
            "create_return_request (the tool asks the customer to confirm). Never promise a refund yourself.\n"
            + LANGUAGE_RULE + " " + HAND_BACK_RULE
        ),
        tools=[
            search_policies,
            FunctionTool(create_return_request, require_confirmation=True),
        ],
    )


def build_complaints_agent(model=None) -> Agent:
    model = model or get_model("SPECIALIST_MODEL")
    return Agent(
        name="complaints_agent",
        model=model,
        description=(
            "Handles complaints and problems that may need several steps or a human: late AND damaged orders, "
            "double charges, wrong or missing items, rude staff, angry customers. Examples: "
            "'my order is late and the box is damaged', 'اتخصم مني مرتين', 'الاوردر وصل مكسور واتاخر', "
            "'etkhasam menni 2 marrat'."
        ),
        instruction=(
            "You are Dukkan's complaints specialist. For every complaint call complaint_flow once, passing the "
            "customer's complaint in full, including any order ID they gave.\n"
            "Do not make up policy facts or tickets yourself: pass on what complaint_flow returns, "
            "and if it asks for an order ID, ask the customer for it.\n"
            + LANGUAGE_RULE + " " + HAND_BACK_RULE
        ),
        tools=[build_complaint_flow(name="complaint_flow", model=model)],
    )


COORDINATOR_INSTRUCTION = """You are the front desk of Dukkan's customer support.
You never answer order or policy questions yourself: you only route. Read the customer's message
and transfer to exactly one specialist with transfer_to_agent.

Route by meaning, whatever the language (English, Arabic, Egyptian dialect, Franco-Arabic):
- order_agent: a simple question about where an order is, its status, items, total or delivery date.
  Examples: "where is DK-10482?", "فين طلبي DK-10482", "order DK-10500 fein?"
- returns_agent: returning or exchanging an item, or what the return, refund or warranty policy says.
  Examples: "can I return the jacket?", "عايز ارجع المنتج", "3ayez abaddel el size"
- complaints_agent: something went wrong: late AND damaged, a double charge, a wrong or missing item,
  rude staff, an angry customer, or more than one problem in one message.
  Examples: "late and the box arrived damaged", "اتخصم مني مرتين", "el order wasal maksour w et2akhar"

If a message is only a confirmation (yes, ok, نعم), keep the conversation with the specialist that asked.
If you really cannot tell which specialist fits, ask the customer one short clarifying question.
Reply in the customer's language style when you ask a question."""


def build_coordinator(model=None, specialist_model=None) -> Agent:
    return Agent(
        name="dukkan_coordinator",
        model=model or get_model(),
        description="Routes each Dukkan customer message to the order, returns or complaints specialist.",
        instruction=COORDINATOR_INSTRUCTION,
        sub_agents=[
            build_order_agent(specialist_model),
            build_returns_agent(specialist_model),
            build_complaints_agent(specialist_model),
        ],
        generate_content_config=types.GenerateContentConfig(temperature=0),
    )


root_agent = build_coordinator()