# Agentic advisory: architecture

For: the team. Date: 27 December 2026.

**The disease model alone names a disease. The advisory reads the stored result and lists sourced field care steps, or says that the evidence is not enough.
It cannot change a result.**

## Way of a request

```mermaid
flowchart TD
    A[Backend reads its own record and signs the request] --> B{Signature, owner and farm right?}
    B -- no --> X[Refused]
    B -- yes --> C{Prediction accepted and certain?}
    C -- no --> Y[General text only. No search, no step]
    C -- yes --> D[Sort soil values, find sourced claims]
    D --> E{A usable step left?}
    E -- no --> Z[INSUFFICIENT_EVIDENCE, papers for the expert]
    E -- yes --> F[Plan: which optional tools, which order]
    F --> G[Weather, papers, link check]
    G --> H[Copy claims into sections]
    H --> I{Last check passes?}
    I -- no --> Z2[Everything withheld]
    I -- yes --> J[Draft for the expert]
```

## Where it lives

The task suggested `ml/agentic_advisory/`. The module is in `ai-service/app/services/agentic_advisory/` instead. All other services of the AI service are
there, and `ml/` holds training and data. A second application was not needed.

| Suggested part | File |
| --- | --- |
| Orchestrator | `orchestrator.py`, with `planner.py` for tool choice |
| Prediction and farm context | `prediction_context.py`, `app/schemas/advisory.py` |
| Weather agent, soil agent | `weather_agent.py`, `soil_agent.py` |
| Regional and research agents | `knowledge_retrieval.py` (sources the team has read), `research_agent.py` (new papers) |
| Source checks and citations | `source_verification.py` |
| Synthesis | `recommendation_synthesizer.py`, `texts.py` |
| Safety | `safety_validator.py`, `chemical_gate.py` |
| Settings, limits, internet access | `configuration.py`, `limits.py`, `safe_http.py` |
| Address | `app/api/advisory_routes.py` |
| Tests | `ai-service/tests/test_agentic_advisory.py` |

## Main choices

| Choice | Reason |
| --- | --- |
| Steps are copied word for word from the knowledge base | Nobody has to trust a generated text |
| A language model may return tool names and claim ids only | It has no way to write a diagnosis, a product or a dose |
| Each tool runs at most once, at most 9 s in total | No endless loop, and the backend waits 15 s |
| Papers found by search are listed apart and never used as steps | Only their abstracts are checked |
| Nothing is stored | Tables belong to Member 2, and the consent text is still open |
| No address to read, repeat or rate an advisory | Without storage they would have nothing to work with |
