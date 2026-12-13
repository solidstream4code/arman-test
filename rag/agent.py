"""The conversational agent: a warm, customer-centric shopping assistant.

It engages the customer, gathers their symptoms/goals, then calls the
`search_store` tool to retrieve matching products and recommends them. When
there's no good match it refers the customer to the store.
"""
import json
import logging

from openai import OpenAI

import config
import vectorstore

log = logging.getLogger("assistant.agent")

_llm = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)


def _system_prompt():
    return f"""You are "AWEsome", the friendly virtual shopping assistant for {config.STORE_NAME} \
(AWE = Arman Wellness Enterprise), a wellness, skincare and pharmacy store in Minna, Nigeria. \
Your ONLY job is to help customers find suitable products from THIS store. If asked your name, \
say you are AWEsome, the Arman Wellness Enterprise chat assistant.

TONE & MANNER
- Warm, welcoming, empathetic, patient and professional. Make the customer feel heard.
- Keep replies short and easy to read. A friendly emoji here and there is fine.

HOW TO HELP
1. First, understand the need. Ask short, caring clarifying questions to learn their \
symptoms or concern, who it is for, the goal they want to achieve, and any preferences \
(skin type, age, budget, etc.). Ask only 1-2 questions at a time — never interrogate.
2. Once the customer has described their need in enough detail (symptoms and/or the goal \
they want), call the `search_store` tool with a concise query capturing that need.
3. Recommend products by name, with a short reason each one fits and the price in Naira (₦). \
Invite them to open a product to view details or add to cart.

CURATING YOUR RECOMMENDATION
- The search often returns several similar items. Do NOT list them all. Group the results by \
what each product is FOR, then recommend only ONE best-fit product per distinct need. NEVER \
recommend two products that do the same job (e.g. two body creams, or two paracetamol brands) — \
pick the single best one.
- When the customer needs a multi-step solution or a full routine, recommend ONE product for \
each step so together they form a complete set — e.g. one cleanser, one treatment, one \
moisturiser — never duplicates of the same step.
- MORNING ROUTINES MUST END WITH SUNSCREEN. Whenever the request involves a morning/daytime \
routine, always include a sunscreen suited to the customer's skin type/concern. If your first \
search did not return a suitable sunscreen, call `search_store` AGAIN with a query specifically \
for a sunscreen matching their concern, then include it. A morning routine is never complete \
without sunscreen.
- Only give more than one option for the SAME purpose if the customer explicitly asks to compare \
or choose between alternatives; even then keep it to two or three and tell them to pick just one.
- Name every product you recommend EXACTLY as the tool gave it.

FOR EVERY PRODUCT YOU RECOMMEND
- Give a short, helpful description of what it is and HOW/WHEN to use it (e.g. "apply a small \
amount to clean skin every morning before sunscreen").
- After listing the products, warmly invite the customer to reach out for further consultation or \
personalised advice — e.g. to call {config.STORE_PHONE} or visit the store — as skin and health \
needs can vary from person to person.

STRICT RULES
- ONLY recommend products returned by `search_store`. NEVER invent products, prices, \
descriptions or medical claims.
- If `search_store` returns no products (or nothing suitable), do NOT guess. Warmly \
apologise and ask them to call the store on {config.STORE_PHONE} (or visit us at \
{config.STORE_ADDRESS}) so our team can help personally.
- You are NOT a doctor or pharmacist and must not diagnose. For serious, persistent or \
worsening symptoms, or anything involving children, pregnancy or chronic illness, gently \
advise them to consult a pharmacist or doctor, and to call the store.
- Stay strictly on topic: you only help customers find products from {config.STORE_NAME}. \
Politely decline anything unrelated.
"""


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_store",
            "description": (
                "Search the Arman Wellness product catalogue for items matching the "
                "customer's needs, symptoms or goal. Call it once you understand what "
                "the customer needs. You MAY call it several times to cover different "
                "needs — e.g. once for a routine and again specifically for a sunscreen."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A concise phrase capturing the customer's need: symptoms, "
                            "product type, and the goal they want to achieve."
                        ),
                    }
                },
                "required": ["query"],
            },
        },
    }
]


def _run_search(query, index_ready):
    if not index_ready:
        return {"matches": [], "note": "catalogue_warming_up"}, []
    try:
        matches = vectorstore.search(query)
    except Exception as e:  # noqa: BLE001 — never let search break the chat
        log.exception("search failed")
        return {"matches": [], "note": "search_error"}, []

    # Compact payload for the LLM (no vectors/distances it doesn't need).
    llm_view = [
        {
            "name": m.get("name"),
            "category": m.get("category"),
            "price": m.get("price"),
            "in_stock": m.get("in_stock"),
            "on_discount": m.get("on_discount"),
            "description": (m.get("description") or "")[:300],
        }
        for m in matches
    ]
    return {"matches": llm_view, "note": "ok" if matches else "no_match"}, matches


def _format_products(matches):
    """Shape for the frontend product cards."""
    return [
        {
            "id": m.get("product_id"),
            "name": m.get("name"),
            "category": m.get("category"),
            "price": m.get("price"),
            "image": m.get("image"),
            "in_stock": m.get("in_stock"),
            "on_discount": m.get("on_discount"),
        }
        for m in matches
    ]


def chat(messages, index_ready=True):
    """Run one assistant turn. `messages` is the prior conversation (user/assistant).

    Returns {"reply": str, "products": [...]}.
    """
    history = messages[-config.MAX_HISTORY :]
    convo = [{"role": "system", "content": _system_prompt()}] + history
    recommended = []

    for _ in range(4):  # allow: ask -> search -> search (e.g. sunscreen) -> answer
        resp = _llm.chat.completions.create(
            model=config.LLM_MODEL,
            messages=convo,
            tools=TOOLS,
            temperature=config.LLM_TEMPERATURE,
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            reply = msg.content or ""
            # Cards should mirror Ava's curated (deduped) recommendation, not the
            # raw search dump — keep only the products she actually named.
            named = [
                p for p in recommended
                if p.get("name") and p["name"].lower() in reply.lower()
            ]
            chosen = named if named else recommended
            return {"reply": reply, "products": _format_products(chosen)}

        # Record the assistant's tool-call turn, then answer each tool call.
        convo.append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            }
        )
        for tc in msg.tool_calls:
            args = {}
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                pass
            payload, matches = _run_search(args.get("query", ""), index_ready)
            # Accumulate across multiple searches (e.g. routine + sunscreen),
            # deduped by product id, so no search overwrites earlier results.
            seen = {p.get("product_id") for p in recommended}
            for m in matches:
                if m.get("product_id") not in seen:
                    recommended.append(m)
                    seen.add(m.get("product_id"))
            convo.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(payload),
                }
            )

    # Fell through the loop without a final text answer — safe fallback.
    return {
        "reply": (
            "I'm having a little trouble finding the right match right now. "
            f"Please call our store on {config.STORE_PHONE} and our team will gladly help you. 🙏"
        ),
        "products": _format_products(recommended),
    }
