"""chronodaemon.uebridge — drives the Unreal Editor.

Two transports, both auto-detected at startup:
  1. Official UE 5.8 MCP plugin (preferred) — a localhost MCP server the
     daemon talks to over HTTP (127.0.0.1:8000/mcp by default). Gives us
     300+ structured toolsets (SceneTools, ActorTools, MaterialInstanceTools,
     ProgrammaticToolset.execute_tool_script for arbitrary in-editor Python).
  2. UE Python Remote Execution API (fallback) — UDP multicast discovery +
     TCP command execution. run_python_code in the editor process.

If neither is reachable (e.g. you're running the daemon to test the secure
channel before opening UE), the bridge runs in STUB mode: it accepts commands
and returns canned JSON so the round-trip can be proven end-to-end.
"""
import json, socket, time, threading

class UEBridge:
    def __init__(self, mcp_url: str = "http://127.0.0.1:8000/mcp",
                 re_multicast: str = "239.0.0.1", re_port: int = 6766):
        self.mcp_url = mcp_url
        self.re_multicast = re_multicast
        self.re_port = re_port
        self.mode = "stub"
        self._re_conn = None
        self._probe()

    def _probe(self):
        # probe the MCP plugin first
        try:
            import urllib.request
            req = urllib.request.Request(self.mcp_url, method="GET")
            urllib.request.urlopen(req, timeout=1.0)
            self.mode = "mcp"
            return
        except Exception:
            pass
        # probe Python Remote Execution: open a multicast listener briefly
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.6)
            s.bind(("127.0.0.1", 0))
            # can't fully probe without the editor; mark as available-if-present
            self.mode = "remote_exec_probe"
            s.close()
        except Exception:
            self.mode = "stub"

    # ------------------------------------------------------------------
    # Command dispatch. Each command returns a JSON-serializable dict.
    # ------------------------------------------------------------------
    def execute(self, cmd: dict) -> dict:
        name = cmd.get("op")
        try:
            if self.mode == "mcp":
                return self._via_mcp(cmd)
            if name == "run_python":
                # remote exec or stub
                return self._run_python(cmd.get("code", "pass"))
            if name == "ping":
                return {"ok": True, "mode": self.mode, "ts": time.time()}
            if name == "spawn_actor":
                return self._stub_spawn(cmd)
            if name == "screenshot":
                return self._stub_screenshot(cmd)
            return {"ok": False, "error": f"unknown op in {self.mode}: {name}"}
        except Exception as e:
            return {"ok": False, "error": str(e), "mode": self.mode}

    # ------------------------------------------------------------------
    def _via_mcp(self, cmd: dict) -> dict:
        import urllib.request
        # The UE MCP plugin exposes tools via JSON-RPC over HTTP.
        payload = json.dumps({
            "jsonrpc": "2.0", "id": 1,
            "method": "tools/call",
            "params": {"name": _op_to_mcp_tool(cmd.get("op")),
                       "arguments": cmd.get("args", {})},
        }).encode()
        req = urllib.request.Request(self.mcp_url, data=payload,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15.0) as r:
            return json.loads(r.read().decode())

    def _run_python(self, code: str) -> dict:
        if self.mode == "stub":
            return {"ok": True, "mode": "stub", "stdout": f"[stub] would run: {code[:80]}"}
        # real remote-exec path: connect via multicast discovery + TCP
        return self._remote_exec(code)

    def _remote_exec(self, code: str) -> dict:
        # Simplified: real impl uses the UE Python Remote Execution protocol
        # (open command connection, send {"command":"run_python","code":code})
        try:
            # discover the editor's remote-exec endpoint
            disc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            disc.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            disc.settimeout(1.0)
            disc.sendto(json.dumps({"type": "discover"}).encode(),
                        (self.re_multicast, self.re_port))
            data, _ = disc.recvfrom(4096)
            ep = json.loads(data.decode())
            host, port = ep["host"], ep["port"]
            # send the python
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(10.0)
            s.connect((host, port))
            s.sendall(json.dumps({"command": "run_python", "code": code}).encode())
            result = json.loads(s.recv(65536).decode())
            s.close()
            return result
        except Exception as e:
            return {"ok": False, "error": f"remote_exec failed: {e}", "mode": "remote_exec"}

    def _stub_spawn(self, cmd):
        return {"ok": True, "mode": "stub",
                "actor": cmd.get("args", {}).get("label", "actor"),
                "location": cmd.get("args", {}).get("location", [0, 0, 0])}

    def _stub_screenshot(self, cmd):
        return {"ok": True, "mode": "stub", "note": "screenshot would be captured+returned"}

def _op_to_mcp_tool(op: str) -> str:
    return {"spawn_actor": "scene.spawn_actor",
            "screenshot": "editor.capture_screenshot",
            "run_python": "programmatic.execute_tool_script",
            "ping": "system.ping"}.get(op, "system.ping")
