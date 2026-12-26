"""Un agente ACP de mentira para vias.py: habla el protocolo por la entrada y la salida, y apunta lo que recibió en $ACP_LOG."""
import json, os, sys, threading, time
LOG = os.environ.get("ACP_LOG"); pend = {}; cancel = threading.Event()
def di(o): sys.stdout.write(json.dumps({"jsonrpc": "2.0", **o}) + "\n"); sys.stdout.flush()
def apunta(o): LOG and open(LOG, "a").write(json.dumps(o) + "\n")
def trozo(t): di({"method": "session/update", "params": {"sessionId": "s1", "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": t}}}})
def turno(i, p):
    txt = " ".join(b.get("text", "") for b in p["prompt"]); cancel.clear()
    apunta({"prompt": [b["type"] for b in p["prompt"]], "sistema": "<instructions>" in txt, "mime": [b.get("mimeType") for b in p["prompt"] if b["type"] == "image"]})
    di({"method": "session/update", "params": {"sessionId": "s1", "update": {"sessionUpdate": "agent_thought_chunk", "content": {"type": "text", "text": "NO DEBE VERSE"}}}})
    if "permiso" in txt:
        ev = threading.Event(); pend[99] = ev; di({"method": "session/update", "params": {"sessionId": "s1", "update": {"sessionUpdate": "tool_call", "toolCallId": "t1", "title": "rm -rf", "kind": "execute"}}})
        di({"id": 99, "method": "session/request_permission", "params": {"sessionId": "s1", "toolCall": {"toolCallId": "t1"}, "options": [{"optionId": "si", "name": "Allow", "kind": "allow_once"}, {"optionId": "no", "name": "Reject", "kind": "reject_once"}]}})
        ev.wait(5); trozo(f"di permiso={pend.pop('r99', None)}\n")
    elif "lento" in txt:
        trozo("c 1 1\n"); cancel.wait(20); return di({"id": i, "result": {"stopReason": "cancelled" if cancel.is_set() else "end_turn"}})
    else:
        trozo("c 10 "); trozo("20\nfin "); trozo("ok\n")
    di({"method": "session/update", "params": {"sessionId": "s1", "update": {"sessionUpdate": "usage_update", "used": 4321, "size": 100000}}})
    di({"id": i, "result": {"stopReason": "end_turn"}})
for l in sys.stdin:
    d = json.loads(l); m, i, p = d.get("method"), d.get("id"), d.get("params") or {}
    if m is None and i in pend: pend["r%s" % i] = d["result"]["outcome"].get("optionId", "cancelled"); pend.pop(i).set()
    elif m == "initialize": apunta({"init": p}); di({"id": i, "result": {"protocolVersion": 1, "agentCapabilities": {"promptCapabilities": {"image": not os.environ.get("SIN_IMG")}}, "authMethods": []}})
    elif m == "session/new":
        if os.environ.get("SIN_SESION"): di({"id": i, "error": {"code": -32000, "message": "auth_required"}})
        else: apunta({"new": p}); di({"id": i, "result": {"sessionId": "s1", "configOptions": [{"id": "modelo", "category": "model", "options": [{"value": "x", "name": "X"}]}]}})
    elif m == "session/set_config_option": apunta({"config": p}); di({"id": i, "result": {"configOptions": []}})
    elif m == "session/prompt": threading.Thread(target=turno, args=(i, p), daemon=True).start()
    elif m == "session/cancel": cancel.set()
