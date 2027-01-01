import json
cases=[
("session",dict(action="launch",headless=True)),
("object",dict(action="create",kind="cube",name="BloodCube")),
("scene",dict(name="BloodCube")),
("inspect",dict(action="mesh",object="BloodCube")),
("measure",dict(objects=["BloodCube"])),
("material",dict(name="BloodMat",objects=["BloodCube"],base_color=[1,0,0,1])),
("nodes",dict(target="material:BloodMat")),
("set",dict(target="object:BloodCube",values={"hide_render":False})),
("mesh_edit",dict(op="triangulate",objects=["BloodCube"])),
("uv",dict(objects=["BloodCube"],method="smart")),
("modifier",dict(type="BEVEL",objects=["BloodCube"])),
("animate",dict(action="range",frame_start=1,frame_end=12)),
("animate",dict(action="key",target="object:BloodCube",keys=[dict(path="location",frame=1,value=[0,0,0])])),
("exec",dict(code="print(1 + 2)")),
("batch",dict(steps=[dict(op="scene",args={})])),
("file",{}),("render",dict(action="settings")),
("stage",dict(camera="iso",lighting="studio")),
("look",dict(size=128,view="camera")),
("render",dict(action="run",engine="CYCLES",denoise=False,samples=1,resolution=[64,64])),
("bake",dict(object="BloodCube",size=64,samples=1)),
("undo",{}),("session",dict(action="close"))]

import base64
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as data_dir, subprocess.Popen(
    [root / "run"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    text=True, env=dict(os.environ, XDG_DATA_HOME=data_dir, BMCP_EXEC="full")
) as server:
    def rpc(method, params, request_id=1):
        req = dict(jsonrpc="2.0", method=method, params=params, id=request_id)
        print(json.dumps(req), file=server.stdin, flush=True)
        answer = json.loads(server.stdout.readline())
        assert answer["id"] == request_id, answer
        return answer["result"]

    def call(name, args):
        return rpc("tools/call", dict(name=name, arguments=args), name)

    assert rpc("initialize", {})["serverInfo"]["name"] == "blood-blender-mcp"
    assert len(rpc("tools/list", {})["tools"]) == 21
    assert len(rpc("resources/list", {})["resources"]) == 3
    assert len(rpc("prompts/list", {})["prompts"]) == 4
    assert "red crate" in str(rpc("prompts/get", dict(name="game_asset", arguments={"asset":"red crate"})))
    for prompt in ("game_asset", "product_render", "print_ready", "review_scene"):
        instructions = str(rpc("prompts/get", {"name": prompt}))
        for unsupported in ("set_geometry", "remesh", "action=check", "STL"):
            assert unsupported not in instructions, instructions
    assert call("object", {"action":"create","bogus":True})["isError"]
    assert call("assets", {"action":"import"})["isError"]
    if os.getenv("ONLINE"):
        cases.insert(0, ("assets", dict(action="search",query="wood",limit=1)))
    for name, args in cases:
        result = call(name, args)
        assert not result.get("isError"), (name, result)
        text = result["content"][0]["text"]
        print(name, text[:55].strip(), flush=True)
        if name == "scene":
            assert "BloodCube" in text
            assert "BloodCube" in str(rpc("resources/read",dict(uri="blender://scene")))
        if name == "assets":
            assert "wood" in text.lower()
        if name == "look" or (name == "render" and args["action"] == "run"):
            image = result["content"][1]
            assert image["type"] == "image"
            assert len(base64.b64decode(image["data"],validate=True)) > 256
        if name == "batch":
            before = call("scene", {})
            assert "BloodCube" in str(before) and "RollbackCube" not in str(before)
            for invalid in ({"bogus": True}, {"action": "explode"}, {"objects": "Cube"}, {}):
                direct = call("object", invalid)
                nested = call("batch", {"steps": [{"op":"object","args":invalid}]})
                assert direct.get("isError") and nested.get("isError"), (direct, nested)
                assert nested["content"][0]["text"] == "Step 1: " + direct["content"][0]["text"]
            rejected = call("batch", dict(steps=[
                dict(op="object", args=dict(action="create",kind="cube",name="RollbackCube")),
                dict(op="modifier", args=dict(type="BEVEL",objects=["MissingTarget"]))
            ]))
            assert rejected.get("isError"), rejected
            assert "Unknown argument" not in rejected["content"][0]["text"], rejected
            reason = rejected["content"][0]["text"]
            assert reason.startswith("Step 2:") and "MissingTarget" in reason, rejected
            assert call("scene", {}) == before, rejected
            print("Rollback verified:", reason)
        if name == "material":
            listing = call("material", {"action":"list"})["content"][0]["text"]
            assert "BloodMat" in listing.splitlines() and "\\n" not in listing, listing
        if name == "stage":
            first = call("scene", {})["content"][0]["text"].splitlines()[1:]
            assert not call("stage", args).get("isError")
            assert call("scene", {})["content"][0]["text"].splitlines()[1:] == first
    server.stdin.close()
    assert server.wait(timeout=15) == 0

# Run in a separate process so the policy is active before Blender starts.
with subprocess.Popen(
    [root / "run"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    env=dict(os.environ, BMCP_READ_ONLY="1", BMCP_EXEC="off")
) as server:
    before = call("scene", {})
    assert "Cube" in str(before)
    for args in ({"action":"launch","file":"/missing.blend"}, {"action":"close"}):
        refused = call("session", args)
        assert refused.get("isError") and refused["content"][0]["text"] == "Read only", refused
    assert call("scene", {}) == before
    assert not call("session", {"action":"list"}).get("isError")
    server.stdin.close()
    assert server.wait(timeout=15) == 0
    print("Read-only session protections verified")
