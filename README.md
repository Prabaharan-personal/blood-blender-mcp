# Blood Blender MCP 0.2

This standalone implementation has no Rust server, Rust bridge or Cargo dependency. Blood compiles the MCP service and Blender operations into a shared library. The shell launcher starts one headless Blender and uses its embedded Python to load the library through ctypes.PyDLL. Blood calls bpy on the main thread using the CPython C API. The loader keeps the GIL held. The test driver is Python. Poly Haven catalog search uses the installed curl command.

## Run

Use Linux x86-64 with a system Blender linked to libpython3.13.so.1.0. Tested with Debian Blender 4.3.2. A standalone Blender distribution using another Python ABI is incompatible. The file link/libpython3.13.so is a plain-text GNU linker directive. Install [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) and Clang 19. A fresh checkout contains source only. Build the local `server.so` before launching the server.

```sh
git clone https://github.com/Prabaharan-personal/blood-blender-mcp.git
cd blood-blender-mcp
./build
python3 tests/integration.py
./run
```

The last command waits for MCP requests on standard input. If your MCP client starts the server, skip that command.

Add this configuration to your MCP client and replace the path if installed elsewhere.

```json
{"mcpServers":{"blender":{"command":"/path/to/blood-blender-mcp/run"}}}
```

Start with session launch. Create a mesh with object and arguments `{"action":"create","kind":"cube","name":"Block"}`. Inspect with scene. Use absolute file paths. Save your work using file save before ending the session. Session close clears the scene. Closing stdin exits Blender. Blender logs go to stderr.

## Scope and safety

One process serves one background scene. The server implements a subset of each of the 21 original tool families. See [tools.json](./tools.json) for the available parameters. It does not reproduce all of the upstream project's behavior. Major omissions include interactive multi-instance control, TCP sessions, background render jobs, cancellation, advanced geometry and node editing, asset downloads and providers beyond Poly Haven, and the guarded Python interpreter. Stage reuses its own camera and area light across calls. Previews change render settings. Batch rollback uses Blender undo, which cannot reverse external side effects. The revision counter tracks edits made by this server, not external changes.

Use a trusted local MCP client. File operations run with your account permissions. Script execution is disabled unless BMCP_EXEC=full, which allows arbitrary Python. The integration test enables this only for its trusted test inputs. Set `BMCP_READ_ONLY=1` to block mutations, including session close and launch with a file. This convenience filter cannot isolate an untrusted client.

## Tests

Run `python3 tests/integration.py` after building. Add `ONLINE=1` for live Poly Haven search. The suite uses a fresh headless Blender and checks responses including previews, a Cycles still, bake, failed batch rollback and undo.

## Attribution

Based on EL4CTEO/rust-blender-mcp v0.8.0 at bac19e50959db362d1cdb0ff9f4b9b37e8fd2c51, Apache-2.0. Tool definitions, prompt and resource metadata were adapted from upstream. Implementation rewritten in Blood. See LICENSE.
