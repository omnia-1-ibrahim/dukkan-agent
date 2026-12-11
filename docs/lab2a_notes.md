# Lab 2a notes — policy answers from Qdrant

Team: ____  ·  Model (`DUKKAN_MODEL`): gemini-3.5-flash-lite  ·  Embedding model: intfloat/multilingual-e5-small

## Ingestion (step 2)

| Item | Value |
| --- | --- |
| Chunks stored | 48 (6 files, strategy: heading) |
| English / Arabic chunks | 24 / 24 |
| Time taken | 35.4 s |

## The six questions (step 6)

Paste the agent's reply and mark it. "Cited" means the source in square brackets matches a section that `search_policies` returned (check the trace).

| # | Question | Reply (short) | Correct? | Cited correctly? | Right language? |
| --- | --- | --- | --- | --- | --- |
| 1 | Can I return shoes I wore once? | Worn clothing and shoes cannot be returned unless defective [returns.en.md §2.2] | Yes | Yes | Yes |
| 2 | هل الشحن مجاني للإسكندرية؟ | لا، الشحن للإسكندرية 45 جنيهًا ولا يوجد شحن مجاني [shipping.ar.md §3.2] | Yes | Yes | Yes |
| 3 | الضمان على الموبايل كام شهر؟ | ضمان الموبايلات والتابلت 12 شهرًا من الاستلام [warranty.ar.md §2.1] | Yes | Yes | Yes |
| 4 | 3ayez arga3 7aga kant sale | Items bought with 30% or more off are final sale, returnable only if defective or not as described [returns.ar.md §3] (reply in Arabic script) | Yes | Yes | No: replied in Arabic script, not Franco |
| 5 | How long does a refund take to reach my card? | 7 to 10 business days after the item is received and checked [returns.en.md §6.2] | Yes | Yes | Yes |
| 6 | Do you sell iPhones in Saudi Arabia? | We only ship within Egypt, so we do not deliver to Saudi Arabia. (no citation) | n/a | no citation expected | Yes |

## One thing that surprised us

For question 6 the agent never called `search_policies`: it answered from memory, and it answered about shipping instead of saying the policies don't cover iPhones. Also, for the Franco question (4) the right chunk was found, but the reply came back in Arabic script instead of Franco-Arabic.