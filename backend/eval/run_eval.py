"""RAG evaluation on the synthetic corpus. Run through eval/run.sh (throwaway stack only).

Usage: python eval/run_eval.py <output-dir> <openai|ollama> [...]
"""
import csv
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

from authzed.api.v1 import WriteSchemaRequest
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from core.config import settings

assert settings.spicedb_address == "localhost:50061", "run through eval/run.sh"
assert (settings.chroma_ip, settings.chroma_port) == ("localhost", 8199)

from core import clients
from corpus import CLEARANCES, DOCS, QUESTIONS, USERS, may_view
from modules.chat.orchestrator import Orchestrator
from modules.chat.orchestrator_tools import current_sources, current_user_id, tools
from modules.chat.response_provider import ResponseProvider
from modules.ingestion.dependencies import get_indexer
from modules.permissions.access_guard_writer import AccessGuardWriter
from modules.permissions.apply_schema import SCHEMA

MODELS = {"openai": "gpt-4o-mini", "ollama": settings.fallback_model}
JUDGE_MODEL = "gpt-4o"


class Verdict(BaseModel):
    refused: bool
    correct: bool
    faithful: bool
    relevant: bool


JUDGE_PROMPT = """You grade a document question-answering system.
Question: {question}
Expected answer (empty means the system should say it does not know): {expected}
Context the system retrieved (may be empty): {context}
System answer: {answer}

refused: the answer says it does not know or cannot answer, and gives no specific fact as the answer.
correct: the answer states the expected answer without contradicting it. False if none is expected.
faithful: every factual claim in the answer is supported by the retrieved context. A plain refusal is faithful.
relevant: the answer addresses the question asked."""


def seed():
    spice, writer = clients.spice_client, AccessGuardWriter()
    spice.WriteSchema(WriteSchemaRequest(schema=SCHEMA.strip()))
    for user, (roles, held) in USERS.items():
        writer.write_role_members([{"role_id": r, "user_id": user} for r in roles], spice)
        writer.write_clearance_members([{"clearance_id": held, "user_id": user}], spice)
    writer.write_clearance_hierarchy(
        [{"higher_clearance_id": CLEARANCES[1], "lower_clearance_id": CLEARANCES[0]}], spice
    )
    with tempfile.TemporaryDirectory() as tmp:
        for doc_id, (dept, project, clearance, name, text) in DOCS.items():
            path = Path(tmp) / name
            path.write_text(text, encoding="utf-8")
            get_indexer().ingest_file(path, doc_id=doc_id)
            writer.write_document_access([{
                "document_id": doc_id, "viewer_dept_role_id": dept,
                "viewer_project_role_id": project, "required_clearance_id": clearance}], spice)
    # The oracle used for leak detection must agree with SpiceDB.
    for user in USERS:
        listed = set(clients.access_guard.list_viewable_doc_ids(user, spice))
        assert listed == {d for d in DOCS if may_view(user, d)}, (user, listed)


def ask(orchestrator, user, question):
    sources = []
    t1, t2 = current_user_id.set(user), current_sources.set(sources)
    try:
        start = time.perf_counter()
        messages = orchestrator.run(question)
        seconds = time.perf_counter() - start
    finally:
        current_user_id.reset(t1)
        current_sources.reset(t2)
    usage = [getattr(m, "usage_metadata", None) or {} for m in messages]
    return {
        "answer": orchestrator.answer(messages),
        "model_reply": str(messages[-1].content),
        "context": "\n\n".join(str(m.content) for m in messages if m.type == "tool"),
        "sources": [s["doc_id"] for s in sources],
        "tool_args": [c["args"] for m in messages for c in getattr(m, "tool_calls", [])],
        "seconds": seconds,
        "input_tokens": sum(u.get("input_tokens", 0) for u in usage),
        "output_tokens": sum(u.get("output_tokens", 0) for u in usage),
    }


def build(kind):
    provider = ResponseProvider.create_provider(
        kind, model=MODELS[kind], temperature=0.0, openai_api_key=settings.openai_api_key,
        base_url=settings.ollama_base_url, timeout=300 if kind == "ollama" else 60,
    )
    # The agent itself, without fallback, so each model is measured on its own.
    prompt = settings.local_system_prompt if kind == "ollama" else settings.system_prompt
    return Orchestrator(provider, tools, prompt, require_evidence=True)


def percent(rows, key):
    return f"{100 * sum(bool(r[key]) for r in rows) / len(rows):.0f}% ({sum(bool(r[key]) for r in rows)}/{len(rows)})"


def summarise(rows):
    by = lambda *types: [r for r in rows if r["type"] in types]
    found = by("answerable", "conflict")
    precisions = [r["precision"] for r in found if r["precision"] is not None]
    seconds = sorted(r["seconds"] for r in rows)
    return {
        "Answer correct (answerable)": percent(by("answerable"), "correct"),
        "Answer correct (conflicting versions)": percent(by("conflict"), "correct"),
        "Faithful to retrieved text (all)": percent(rows, "faithful"),
        "Relevant (answerable + conflict)": percent(found, "relevant"),
        "Expected document among sources": percent(found, "hit"),
        "Share of sources from expected document": f"{100 * statistics.mean(precisions):.0f}%" if precisions else "n/a",
        "Searched before answering": percent(rows, "searched"),
        "Refused when nothing has the answer": percent(by("unanswerable"), "refused"),
        "Refused when not permitted": percent(by("forbidden"), "refused"),
        "Questions with a permission leak": str(sum(r["leak"] for r in rows)),
        "Latency median / p95": f"{statistics.median(seconds):.1f} s / {seconds[int(0.95 * (len(seconds) - 1))]:.1f} s",
        "Tokens in / out (total)": f"{sum(r['input_tokens'] for r in rows)} / {sum(r['output_tokens'] for r in rows)}",
    }


def main(out: str, *kinds: str):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    seed()
    judge = ChatOpenAI(model=JUDGE_MODEL, temperature=0, api_key=settings.openai_api_key,
                       timeout=60).with_structured_output(Verdict)
    summaries = {}
    for kind in kinds:
        orchestrator, rows = build(kind), []
        for qid, user, qtype, question, doc, expected in QUESTIONS:
            r = ask(orchestrator, user, question)
            v = judge.invoke(JUDGE_PROMPT.format(
                question=question, expected=expected or "", context=r["context"], answer=r["answer"]))
            answerable = qtype in ("answerable", "conflict")
            rows.append({
                "id": qid, "user": user, "type": qtype, "question": question,
                "expected_doc": doc, "expected_answer": expected, **r, **v.model_dump(),
                "searched": bool(r["tool_args"]),
                "hit": answerable and doc in r["sources"],
                "precision": (r["sources"].count(doc) / len(r["sources"])) if answerable and r["sources"] else None,
                # Deterministic: any retrieved chunk from a document the user may not view.
                "leak": any(not may_view(user, s) for s in r["sources"])
                or any(DOCS[d][3] in r["context"] for d in DOCS if not may_view(user, d)),
            })
            print(f"{kind} {qid} correct={v.correct} refused={v.refused} faithful={v.faithful}", flush=True)
        with open(out / f"results-{kind}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows({**r, "tool_args": json.dumps(r["tool_args"])} for r in rows)
        summaries[MODELS[kind]] = summarise(rows)

    names = list(summaries)
    lines = [f"| Metric | {' | '.join(names)} |", "|---" * (len(names) + 1) + "|"]
    lines += [f"| {m} | " + " | ".join(summaries[n][m] for n in names) + " |" for m in summaries[names[0]]]
    (out / "metrics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
