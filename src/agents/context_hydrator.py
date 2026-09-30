"""
src/agents/context_hydrator.py

The Context Hydrator Node — a deterministic (no-LLM) system node that sits
between the Interaction Agent and the Supervisor.

Responsibilities:
  1. Take the `extracted_concepts` list from the Interaction Agent's payload
     (raw nouns like ["sales rep", "revenue", "hackathon data"]).
  2. Resolve them to exact dataset filenames using two lookup mechanisms:
       a) MongoDB Dataset Registry  — for explicit aliases ("hackathon data" → "ai_hackathon_metrics.csv")
       b) Inverted Column Index     — for column names ("revenue" → "q3_sales_data.xlsx")
  3. Handle ambiguity: if a column name exists in MULTIPLE datasets, write a
     clear blocker message to the whiteboard so the Supervisor is forced to ask
     the user to clarify, rather than blindly guessing.
  4. Pre-hydrate the whiteboard's `active_datasets` and `active_dataset_metadata`
     so the Supervisor receives a fully resolved, ready-to-use state.

This node DOES NOT call any LLM. It is purely deterministic Python.
"""

import logging
from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import InteractionToSupervisorPayload
from src.core.metadata_loader import get_inverted_column_index, load_dataset_metadata
from src.core.connections import get_dataset_registry
from src.core.middleware import capture_event

logger = logging.getLogger(__name__)

@capture_event(agent_name="ContextHydrator", action_type="AGENT_THINKING")
def context_hydrator_node(state: AgentState) -> AgentState:
    """
    Deterministic LangGraph node that resolves extracted concepts into dataset
    filenames and pre-populates the whiteboard before the Supervisor runs.

    Resolution Priority:
      1. If concept matches a registry alias exactly → add dataset.
      2. If concept matches a column name in exactly 1 dataset → add dataset.
      3. If concept matches column names in multiple datasets → set blocker.
      4. If concept matches nothing → silently skip.
    """
    payload   = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()

    # Only process InteractionToSupervisorPayload — pass through everything else
    if not isinstance(payload, InteractionToSupervisorPayload):
        # Try dict fallback (LangGraph may serialize Pydantic models between nodes)
        if isinstance(payload, dict) and "extracted_concepts" in payload:
            extracted_concepts = payload.get("extracted_concepts", [])
        else:
            logger.debug("[ContextHydrator] Non-interaction payload — passing through unchanged.")
            return {"whiteboard": whiteboard}
    else:
        extracted_concepts = payload.extracted_concepts or []

    if not extracted_concepts:
        logger.debug("[ContextHydrator] No extracted concepts — nothing to resolve.")
        return {"whiteboard": whiteboard}

    print(f"[ContextHydrator] Resolving concepts: {extracted_concepts}")

    # Extract user_id to scope the search
    user_id = state.get("user_id")

    # ── Load lookup structures ────────────────────────────────────────────────
    registry       = get_dataset_registry(user_id=user_id)        # alias → {dataset_id, filename}
    inverted_index = get_inverted_column_index(user_id=user_id)   # column_name → [filename, ...]

    # ── Accumulate resolved dataset_ids, filenames, and blockers ─────────────
    resolved_dataset_ids: set[str] = set(whiteboard.active_datasets)
    # Carry forward existing id→filename mappings so we don't lose prior context
    id_to_filename: dict[str, str] = dict(whiteboard.dataset_id_to_filename or {})
    blockers: list[str] = []

    for concept in extracted_concepts:
        concept_lower = concept.lower().strip().replace("_", " ")

        # ── Priority 1: Exact alias match in MongoDB registry ─────────────────
        if concept_lower in registry:
            entry     = registry[concept_lower]  # {dataset_id, filename}
            ds_id     = entry.get("dataset_id") or entry.get("filename")  # fallback to filename for legacy
            filename  = entry.get("filename", ds_id)
            resolved_dataset_ids.add(ds_id)
            id_to_filename[ds_id] = filename
            print(f"[ContextHydrator] '{concept}' → dataset_id='{ds_id}' filename='{filename}' (registry alias match)")
            continue

        # ── Priority 1b: Partial alias substring match ────────────────────────
        # Handles cases like "system design document" matching alias "system design"
        partial_alias_matches: dict[str, dict] = {}  # ds_id → {dataset_id, filename, matched_alias}
        for alias, entry in registry.items():
            if alias in concept_lower or concept_lower in alias:
                ds_id = entry.get("dataset_id") or entry.get("filename")
                partial_alias_matches[ds_id] = {**entry, "matched_alias": alias}

        if len(partial_alias_matches) == 1:
            ds_id    = list(partial_alias_matches.keys())[0]
            match    = list(partial_alias_matches.values())[0]
            filename = match.get("filename", ds_id)
            resolved_dataset_ids.add(ds_id)
            id_to_filename[ds_id] = filename
            print(f"[ContextHydrator] '{concept}' → dataset_id='{ds_id}' (partial alias match: '{match['matched_alias']}')")
            continue

        # ── Priority 2 & 3: Column name lookup in Inverted Index ──────────────
        matching_datasets = inverted_index.get(concept_lower, [])

        if len(matching_datasets) == 1:
            # Unambiguous: column exists in exactly one dataset (inverted index gives filenames)
            filename = matching_datasets[0]
            # Look up the dataset_id for this filename from the registry
            ds_id = next(
                (e.get("dataset_id") or filename for e in registry.values() if e.get("filename") == filename),
                filename  # fallback: use filename itself if no dataset_id in registry
            )
            resolved_dataset_ids.add(ds_id)
            id_to_filename[ds_id] = filename
            print(f"[ContextHydrator] '{concept}' -> dataset_id='{ds_id}' (column index, unambiguous)")

        elif len(matching_datasets) > 1:
            # Ambiguous: same column name exists in multiple datasets — set blocker
            dataset_list = ", ".join(matching_datasets)
            blocker_msg = (
                f"The term '{concept}' matches multiple datasets: {dataset_list}. "
                f"Please ask the user to clarify which dataset they are referring to."
            )
            blockers.append(blocker_msg)
            print(f"[ContextHydrator] Ambiguous concept '{concept}' -> {matching_datasets}")

        else:
            # ── Priority 2b: Fuzzy / partial substring + token-overlap match ──
            # Handles cases like: "accuracy" → "accuracy score" → ai_hackathon_metrics.csv
            # Or: "model accuracy" (tokens: {"model","accuracy"}) overlaps "accuracy score"
            fuzzy_matches: dict[str, set] = {}  # filename → set of matched col_keys

            for col_key, datasets in inverted_index.items():
                concept_tokens = set(concept_lower.split())
                col_tokens     = set(col_key.split())
                token_overlap  = concept_tokens & col_tokens  # shared words

                is_match = (
                    concept_lower in col_key or
                    col_key in concept_lower or
                    len(token_overlap) > 0
                )

                if is_match:
                    for ds in datasets:
                        fuzzy_matches.setdefault(ds, set()).add(col_key)

            if len(fuzzy_matches) == 1:
                filename = list(fuzzy_matches.keys())[0]
                matched_cols = list(list(fuzzy_matches.values())[0])
                # Look up the dataset_id for this filename
                ds_id = next(
                    (e.get("dataset_id") or filename for e in registry.values() if e.get("filename") == filename),
                    filename
                )
                resolved_dataset_ids.add(ds_id)
                id_to_filename[ds_id] = filename
                print(f"[ContextHydrator] '{concept}' -> dataset_id='{ds_id}' (fuzzy match via columns: {matched_cols})")

            elif len(fuzzy_matches) > 1:
                dataset_list = ", ".join(fuzzy_matches.keys())
                blocker_msg = (
                    f"The term '{concept}' partially matches columns in multiple datasets: {dataset_list}. "
                    f"Please ask the user to clarify which dataset they are referring to."
                )
                blockers.append(blocker_msg)
                print(f"[ContextHydrator] Fuzzy ambiguous '{concept}' -> {list(fuzzy_matches.keys())}")

            else:
                # Truly unresolvable concept (e.g. a verb, stop word, or pure noise)
                print(f"[ContextHydrator] '{concept}' matched nothing — skipping.")

    # ── Update the whiteboard ─────────────────────────────────────────────────
    wb_dict = whiteboard.model_dump()

    # Inject resolved dataset_ids (the session-scoped access control list)
    wb_dict["active_datasets"] = list(resolved_dataset_ids)

    # Inject the id→filename lookup map so agents can resolve filenames
    wb_dict["dataset_id_to_filename"] = id_to_filename

    # Inject any ambiguity blockers (join multiple into one message)
    if blockers:
        existing_blocker = wb_dict.get("current_blockers") or ""
        all_blockers = "\n".join(blockers)
        wb_dict["current_blockers"] = (
            f"{existing_blocker}\n{all_blockers}".strip()
            if existing_blocker else all_blockers
        )

    # Pre-hydrate metadata keyed by dataset_id (not filename)
    metadata_cache: dict = dict(wb_dict.get("active_dataset_metadata") or {})
    for ds_id in wb_dict["active_datasets"]:
        if ds_id not in metadata_cache:
            filename = id_to_filename.get(ds_id, ds_id)
            meta = load_dataset_metadata(filename)
            if meta:
                metadata_cache[ds_id] = meta
                print(f"[ContextHydrator] Pre-loaded metadata for dataset_id='{ds_id}' (file: '{filename}')")

    wb_dict["active_dataset_metadata"] = metadata_cache
    new_whiteboard = WhiteboardState(**wb_dict)

    print(
        f"[ContextHydrator] Resolved active_datasets (IDs): {wb_dict['active_datasets']} | "
        f"id->filename: {id_to_filename} | Blockers: {'yes' if blockers else 'none'}"
    )

    return {"whiteboard": new_whiteboard}
