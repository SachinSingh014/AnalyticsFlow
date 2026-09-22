"""
src/agents/code_executor.py

The Code Executor Agent — the analytical computation engine of the system.

Responsibilities:
  1. Receive a structured analytical task from the Supervisor
     (SupervisorToCodeExecutorPayload).
  2. Generate executable Python/Pandas code via an LLM.
  3. Sanitize the generated code (strip markdown fences / prose).
  4. Execute the code in a fully isolated subprocess (30s timeout).
  5. Self-correct up to 2 times if execution fails.
  6. Return a typed CodeExecutorToSupervisorPayload with the result.

Safety model:
  - All generated scripts are written to scratch/ and run via subprocess.
  - The main LangGraph process is never touched by generated code.
  - sys.executable guarantees the correct virtual-environment interpreter.
"""

import re
import sys
import uuid
import logging
import subprocess
from pathlib import Path

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from src.schemas.state_models import AgentState, WhiteboardState
from src.schemas.envelopes import (
    SupervisorToCodeExecutorPayload,
    CodeExecutorToSupervisorPayload,
)
from src.core.middleware import capture_event

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Project-root resolution (works regardless of CWD at launch time)
# ─────────────────────────────────────────────────────────────────────────────
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DATA_DIR     = _PROJECT_ROOT / "data_ingestion" / "data"
_SCRATCH_DIR  = _PROJECT_ROOT / "scratch"
_CHARTS_DIR   = _PROJECT_ROOT / "logs" / "charts"

# ─────────────────────────────────────────────────────────────────────────────
# Code Generation System Prompt
# ─────────────────────────────────────────────────────────────────────────────
CODE_GENERATION_PROMPT = """You are a Python data analyst. Your ONLY output must be a complete, executable Python script. No explanations. No markdown. No prose.

## Strict Rules
1. Output raw Python code only — not wrapped in ```python blocks.
2. Import only: standard library, pandas, numpy, matplotlib.
3. Load datasets using their full absolute path (provided below).
4. Clean data before analysis (handle NaN, strip whitespace from string cols).
5. Print results clearly to stdout using print(). Never dump more than 10 rows.
   - For scalar results:  print(f"Average salary: {{value:.2f}}")
   - For grouped results: print a formatted string or a small aggregated table.
6. Keep output concise — the Supervisor reads your stdout to build its answer.
7. If a chart is requested, save it as a .png to: {charts_dir}
   Then print exactly one line: CHART_PATH: <absolute_path_to_chart>
8. Do NOT use plt.show() — the environment is headless.

## Task
Goal        : {goal}
Datasets    : {datasets}
Columns     : {columns}
Filters     : {filters}
Data dir    : {data_dir}
Charts dir  : {charts_dir}
"""

CORRECTION_PROMPT = """The previous Python script failed with this error:

{stderr}

Original script:
{script}

Fix the error and return ONLY the corrected executable Python script.
No explanations, no markdown fences, no prose. Raw Python only."""


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _sanitize_code(raw: str) -> str:
    """Strip markdown fences, language tags, and conversational prose."""
    # Remove ```python ... ``` or ``` ... ``` wrappers
    match = re.search(r"```(?:python)?\s*(.*?)```", raw, re.DOTALL)
    if match:
        return match.group(1).strip()

    # If no fences found, strip lines that don't look like Python
    # (heuristic: remove leading lines that start with conversational words)
    lines = raw.strip().splitlines()
    start = 0
    conversational_starters = ("here", "sure", "of course", "certainly", "below", "the following")
    for i, line in enumerate(lines):
        stripped = line.strip().lower()
        if any(stripped.startswith(w) for w in conversational_starters):
            start = i + 1
        else:
            break
    return "\n".join(lines[start:]).strip()


def _detect_chart_paths(stdout: str) -> list[str]:
    """Parse any CHART_PATH: <path> lines from stdout."""
    paths = []
    for line in stdout.splitlines():
        if line.strip().startswith("CHART_PATH:"):
            path_str = line.split("CHART_PATH:", 1)[1].strip()
            paths.append(path_str)
    return paths


def _build_llm():
    return ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0.0,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Code Executor Node
# ─────────────────────────────────────────────────────────────────────────────

@capture_event(agent_name="CodeExecutor", action_type="TOOL_CALL")
def code_executor_node(state: AgentState) -> AgentState:
    """
    LangGraph node for the Code Executor Agent.

    Three-phase internal loop:
      Phase 1 (Generate): LLM produces a Python script for the analytical task.
      Phase 2 (Execute):  Script is run in a sandboxed subprocess (30s timeout).
      Phase 3 (Correct):  On failure, stderr is fed back for self-correction
                          (max 2 retries).
    """
    payload   = state.get("payload")
    whiteboard: WhiteboardState = state.get("whiteboard") or WhiteboardState()
    trace_id  = state.get("trace_id", uuid.uuid4().hex)
    session_id = state.get("session_id", "sess")

    # ── Resolve input payload ─────────────────────────────────────────────────
    if isinstance(payload, SupervisorToCodeExecutorPayload):
        goal     = payload.analytical_goal
        datasets = payload.dataset_references or []
        columns  = payload.required_columns or []
        filters  = payload.filters or {}
    else:
        goal     = whiteboard.current_goal or "Perform exploratory data analysis."
        datasets = whiteboard.active_datasets or []
        columns  = []
        filters  = {}

    # ── Ensure directories exist ───────────────────────────────────────────────
    _SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    _CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    # Build the absolute dataset path mapping for the prompt
    dataset_paths = []
    for ds in datasets:
        full_path = _DATA_DIR / ds
        dataset_paths.append(str(full_path))

    script_path = _SCRATCH_DIR / f"temp_exec_{session_id}_{trace_id[:6]}.py"

    llm = _build_llm()

    # ── Phase 1: Generate initial code ────────────────────────────────────────
    generation_prompt = CODE_GENERATION_PROMPT.format(
        goal      = goal,
        datasets  = dataset_paths if dataset_paths else f"Search in {_DATA_DIR}",
        columns   = columns if columns else "Infer from dataset headers",
        filters   = filters if filters else "None",
        data_dir  = str(_DATA_DIR),
        charts_dir= str(_CHARTS_DIR),
    )

    messages = [
        SystemMessage(content=generation_prompt),
        HumanMessage(content="Write the Python script now."),
    ]

    ai_response = llm.invoke(messages)
    current_script = _sanitize_code(ai_response.content)

    # ── Phase 2 + 3: Execute with self-correction loop ────────────────────────
    MAX_RETRIES = 2
    final_stdout = ""
    final_error  = ""
    success      = False

    for attempt in range(MAX_RETRIES + 1):
        # Write script to scratch file
        script_path.write_text(current_script, encoding="utf-8")
        logger.info(f"CodeExecutor: Running attempt {attempt + 1} — {script_path.name}")

        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                final_stdout = result.stdout.strip()
                success = True
                logger.info(f"CodeExecutor: Execution succeeded on attempt {attempt + 1}.")
                break
            else:
                final_error = result.stderr.strip()
                logger.warning(f"CodeExecutor: Attempt {attempt + 1} failed.\n{final_error}")

        except subprocess.TimeoutExpired:
            final_error = f"Script timed out after 30 seconds (attempt {attempt + 1})."
            logger.warning(f"CodeExecutor: {final_error}")

        # If we still have retries, ask the LLM to fix the code
        if attempt < MAX_RETRIES:
            correction_messages = [
                SystemMessage(content=generation_prompt),
                HumanMessage(content=CORRECTION_PROMPT.format(
                    stderr=final_error,
                    script=current_script,
                )),
            ]
            fix_response   = llm.invoke(correction_messages)
            current_script = _sanitize_code(fix_response.content)
            logger.info(f"CodeExecutor: Correction generated for attempt {attempt + 2}.")

    # ── Build output payload ───────────────────────────────────────────────────
    chart_paths = _detect_chart_paths(final_stdout) if success else []

    output_payload = CodeExecutorToSupervisorPayload(
        analytical_goal = goal,
        status          = "success" if success else "failure",
        result_summary  = final_stdout if success else f"Execution failed after {MAX_RETRIES} retries.",
        chart_paths     = chart_paths,
        error_details   = final_error if not success else None,
    )

    # ── Update whiteboard ──────────────────────────────────────────────────────
    wb_dict = whiteboard.model_dump()
    existing_facts = wb_dict.get("established_facts") or []

    if success:
        existing_facts.append(
            f"[Code Executor] Result for '{goal}': {final_stdout}"
        )
        if chart_paths:
            existing_facts.append(
                f"[Code Executor] Chart(s) saved: {', '.join(chart_paths)}"
            )
        wb_dict["current_blockers"] = None
    else:
        wb_dict["current_blockers"] = (
            f"Code execution failed after {MAX_RETRIES} retries: {final_error[:300]}"
        )

    wb_dict["established_facts"] = existing_facts
    wb_dict["status"] = "planning"

    return {
        "whiteboard":  WhiteboardState(**wb_dict),
        "payload":     output_payload,
        "action_type": "supervisor_loop",
    }
