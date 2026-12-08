import importlib.util
import json
import os
import pathlib
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent
HOOK_EVENT = "PostToolUse"
QUESTION_TOOL = "AskUserQuestion"
AGENT_TOOLS = ("Agent", "Task")
READ_BACK_LABELS = ("Approve", "Change something")
APPROVE = READ_BACK_LABELS[0]
OWN_AGENTS = ("interphase:scout", "interphase:spec-reviewer")
RENDERED = "spec.rendered"
READ_BACK_EVENT = "readback.asked"
DISPATCH_EVENT = "agent.dispatched"
SESSION_MATCH = "session"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RECORD = load_script("metrics_record")


def text_value(value):
    return value if isinstance(value, str) and value else None


def option_labels(question):
    options = question.get("options")
    if not isinstance(options, list):
        return None
    return tuple(option.get("label") if isinstance(option, dict) else None for option in options)


def read_back_question(tool_input):
    questions = tool_input.get("questions") if isinstance(tool_input, dict) else None
    if not isinstance(questions, list):
        return None
    return next(
        (
            question["question"]
            for question in questions
            if isinstance(question, dict)
            and isinstance(question.get("question"), str)
            and option_labels(question) == READ_BACK_LABELS
        ),
        None,
    )


def approval(tool_response, question):
    answers = tool_response.get("answers") if isinstance(tool_response, dict) else None
    if not isinstance(answers, dict) or question not in answers:
        return None
    return answers[question] == APPROVE


def rendered(environ, repository, run):
    return any(line.get("event") == RENDERED for line in RECORD.run_events(environ, repository, run))


def read_back_event(environ, repository, run, payload):
    question = read_back_question(payload.get("tool_input"))
    if question is None or rendered(environ, repository, run):
        return None
    return READ_BACK_EVENT, {"approved": approval(payload.get("tool_response"), question), "matched": SESSION_MATCH}


def dispatch_event(payload):
    tool_input = payload.get("tool_input")
    agent = tool_input.get("subagent_type") if isinstance(tool_input, dict) else None
    if not isinstance(agent, str) or agent not in OWN_AGENTS:
        return None
    response = payload.get("tool_response")
    agent_id = response.get("agentId") if isinstance(response, dict) else None
    return DISPATCH_EVENT, {
        "agent": agent,
        "agent_id": agent_id if isinstance(agent_id, str) else None,
        "matched": SESSION_MATCH,
    }


def described_event(environ, repository, run, payload):
    tool = payload.get("tool_name")
    if tool == QUESTION_TOOL:
        return read_back_event(environ, repository, run, payload)
    if tool in AGENT_TOOLS:
        return dispatch_event(payload)
    return None


def handle(payload, environ=None):
    chosen = os.environ if environ is None else environ
    if payload.get("hook_event_name") != HOOK_EVENT or payload.get("tool_name") not in (QUESTION_TOOL,) + AGENT_TOOLS:
        return
    cwd = text_value(payload.get("cwd"))
    session = text_value(payload.get("session_id"))
    if cwd is None or session is None:
        return
    tree = RECORD.work_tree(cwd)
    repository = RECORD.repository_name(cwd)
    if tree is None or repository is None:
        return
    found = RECORD.open_run(chosen, repository, session)
    if found is None:
        return
    slug, run = found
    described = described_event(chosen, repository, run, payload)
    if described is None:
        return
    event, fields = described
    RECORD.record(chosen, tree, slug, run, event, fields)


def main():
    try:
        payload = json.loads(sys.stdin.read())
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0
    try:
        handle(payload)
    except Exception as error:
        sys.stderr.write("metrics not written: the hook failed with " + type(error).__name__ + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
