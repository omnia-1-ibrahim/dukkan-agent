"""Lab 2a: search the policy chunks in Qdrant.

search_policies is an ADK tool: the agent calls it with the customer's
question and language, and answers only from what it returns.
"""
from __future__ import annotations

from qdrant_client import models

from dukkan import config
from dukkan.rag.embeddings import get_embedder
from dukkan.rag.store import get_client

# The Lab 1b extractor labels a message's language as english, arabic,
# egyptian, franco or mixed. The policy files exist in "en" and "ar".
LANGUAGE_TO_DOC = {
    "en": "en", "english": "en",
    "ar": "ar", "arabic": "ar", "egyptian": "ar",
    # Franco-Arabic and mixed messages: search both languages.
    "franco": None, "mixed": None,
}


def doc_language(language: str) -> str | None:
    """'egyptian' -> 'ar', 'english' -> 'en', 'franco' -> None (search both)."""
    return LANGUAGE_TO_DOC.get((language or "").strip().lower())


def search_policies(query: str, language: str) -> dict:
    """Search Dukkan's returns, shipping and warranty policies.

    Use this for every question about returns, refunds, exchanges, shipping
    fees, delivery times or warranty. Answer only from the results.

    query: the customer's question, in their own words.
    language: the customer's language: english, arabic, egyptian, franco or mixed.

    Returns up to 5 results, each with the policy text, the file ("doc") and
    the section, for example doc "returns.en.md" and section "§2.1". Cite every
    answer as [doc section], e.g. [returns.en.md §2.1]. If "results" is empty,
    the policies don't cover the question: say so, and offer a ticket.
    """
    # TODO (Lab 2a, step 3). Write the search, in five short steps:
    #
    # 1. Turn the customer's language into the policy language with
    #    doc_language(language): "en", "ar", or None for franco/mixed (search both).
    # 2. If there is a language, build a Qdrant filter on the "language" field:
    #       models.Filter(must=[models.FieldCondition(
    #           key="language", match=models.MatchValue(value=lang))])
    # 3. Embed the query and search the collection:
    #       hits = get_client().query_points(
    #           collection_name=config.QDRANT_COLLECTION,
    #           query=get_embedder().embed_query(query),
    #           query_filter=...,             # your filter, or None
    #           limit=config.RAG_TOP_K,
    #           with_payload=True,
    #       ).points
    #    Wrap this in try/except and return {"error": "..."} if it fails
    #    (errors as data, as in Session 1).
    # 4. If there are no hits, or the best hit's score is below
    #    config.RAG_SCORE_THRESHOLD, return
    #       {"results": [], "note": "no relevant policy found"}
    # 5. Otherwise return {"results": [...]} with, for each hit above the
    #    threshold: its text, doc, section (all in h.payload) and its score.
        # 1. Customer language -> policy language ("en", "ar", or None = search both)
    lang = doc_language(language)

    # 2. Filter on the "language" field, only when we know the language
    query_filter = None
    if lang is not None:
        query_filter = models.Filter(
            must=[models.FieldCondition(key="language", match=models.MatchValue(value=lang))]
        )

    # 3. Embed the question and search Qdrant. Errors are returned as data.
    try:
        hits = get_client().query_points(
            collection_name=config.QDRANT_COLLECTION,
            query=get_embedder().embed_query(query),
            query_filter=query_filter,
            limit=config.RAG_TOP_K,
            with_payload=True,
        ).points
    except Exception as exc:
        return {"error": f"policy search failed: {type(exc).__name__}"}

    # 4. Keep only the hits whose score is above the threshold
    good = [h for h in hits if h.score >= config.RAG_SCORE_THRESHOLD]
    if not good:
        return {"results": [], "note": "no relevant policy found"}

    # 5. Return text, doc, section and score for each good hit
    return {
        "results": [
            {
                "text": h.payload["text"],
                "doc": h.payload["doc"],
                "section": h.payload["section"],
                "score": round(h.score, 3),
            }
            for h in good
        ]
    }
    raise NotImplementedError("Lab 2a step 3: write search_policies")
