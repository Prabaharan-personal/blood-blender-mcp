# Blood Blender MCP

Control a headless Blender scene from a local [Model Context Protocol](https://modelcontextprotocol.io/) client. Create geometry, assign materials, insert keyframes, render a PNG, and save the result in one session.

[Download v0.2.0](https://github.com/Prabaharan-personal/blood-blender-mcp/releases/tag/v0.2.0) · [Tool schemas](tools.json) · [Integration examples](tests/integration.py) · [Apache 2.0](LICENSE)

> **Compatibility** — Linux x86-64 with Blender linked to system CPython 3.13. Tested on Debian with Blender 4.3.2 and `libpython3.13.so.1.0`. Check the Python version embedded in Blender, even if your system Python is 3.13.

## Install

Check your Blender installation first.

```sh
blender -b --factory-startup --python-expr 'import sys; print(sys.version)'
ldd "$(command -v blender)" | grep libpython3.13
```

### Linux release

Download [blood-blender-mcp-0.2.0-linux-x86_64.tar.gz](https://raw.githubusercontent.com/Prabaharan-personal/blood-blender-mcp/50ac7f1828d504b0e510333d7ad2c6b1d966b765/blood-blender-mcp-0.2.0-linux-x86_64.tar.gz) and [SHA256SUMS](https://raw.githubusercontent.com/Prabaharan-personal/blood-blender-mcp/50ac7f1828d504b0e510333d7ad2c6b1d966b765/SHA256SUMS). In the download directory, run

```sh
sha256sum -c SHA256SUMS
tar -xzf blood-blender-mcp-0.2.0-linux-x86_64.tar.gz
cd blood-blender-mcp-0.2.0
realpath ./run
```

The release bundle includes the compiled library. Keep the extracted files together. GitHub’s automatic source archives require the build step below.

### Build from source

Install [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) and Clang 19. The build script runs type checks, lint and unit tests before compiling `server.so`.

```sh
git clone https://github.com/Prabaharan-personal/blood-blender-mcp.git
cd blood-blender-mcp
./build
realpath ./run
```

## Connect an MCP client

Use the absolute path printed by `realpath` in your client’s stdio configuration.

```json
{
  "mcpServers": {
    "blender": {
      "command": "/path/to/blood-blender-mcp/run"
    }
  }
}
```

The client starts Blender. If you launch `./run` manually, it waits for newline-delimited JSON-RPC on stdin. Replies go to stdout and Blender logs go to stderr.

## Try a first scene

Call these tools in order on the same connection. Choose writable absolute paths for the two output files.

| Tool | Arguments |
| --- | --- |
| `session` | `{"action":"launch","headless":true}` |
| `object` | `{"action":"create","kind":"sphere","name":"Orb","location":[0,0,2]}` |
| `material` | `{"name":"Blue","objects":["Orb"],"base_color":[0.05,0.25,0.9,1]}` |
| `stage` | `{"camera":"iso","lighting":"studio"}` |
| `render` | `{"action":"run","resolution":[512,512],"samples":8,"output":"/tmp/orb.png"}` |
| `file` | `{"action":"save","path":"/tmp/orb.blend"}` |

**Save before closing.** Session close clears the scene. Closing stdin exits Blender.

## Supported tools

The server exposes 21 tool families. See [tools.json](tools.json) for accepted arguments and [prompts.json](prompts.json) and [resources.json](resources.json) for discovery metadata.

| Workflow | Tools |
| --- | --- |
| Sessions and files | `session`, `file`, `scene` |
| Geometry and inspection | `object`, `mesh_edit`, `modifier`, `inspect`, `measure`, `set` |
| Shading and textures | `material`, `nodes`, `uv`, `bake`, `assets` |
| Animation and images | `animate`, `stage`, `look`, `render` |
| Automation and history | `batch`, `undo`, `exec` |

Each connection controls one background scene. Stage reuses its camera and area light. Previews change render settings. Batch validates steps before execution and uses Blender undo for rollback. Undo cannot reverse external side effects.

This port supports a subset of the upstream operations. It omits interactive and remote sessions, background render jobs, cancellation, advanced geometry and node editing, asset imports and guarded Python execution. Asset search uses Poly Haven and requires curl and network access.

## Permissions

Use a trusted MCP client and a low-privilege account. File operations run with your account permissions.

| Environment variable | Effect |
| --- | --- |
| `BLENDER_PATH` | Select a compatible Blender executable. Defaults to `blender` on PATH. |
| `BMCP_READ_ONLY=1` | Blocks mutations, including opening a session file and closing a session. This filter cannot isolate untrusted clients. |
| `BMCP_EXEC=full` | Allows arbitrary Python execution. Leave unset to keep scripts disabled. |

## Verify the installation

```sh
python3 tests/integration.py
ONLINE=1 python3 tests/integration.py
```

The first command checks discovery, scene edits, validation, rollback, rendering, baking, undo and read-only protections. The second adds live Poly Haven search. The suite enables script execution for its own trusted test inputs.

## Implementation and attribution

Blood implements the MCP server and scene operations. The launcher loads the Blood shared library through Blender’s embedded Python using `ctypes.PyDLL`. Blood calls `bpy` through the CPython C API on Blender’s main thread. The [linker script](link/libpython3.13.so) is plain text. No Rust toolchain or Rust bridge is required.

Adapted from [EL4CTEO/rust-blender-mcp v0.8.0](https://github.com/EL4CTEO/rust-blender-mcp/tree/bac19e50959db362d1cdb0ff9f4b9b37e8fd2c51). Tool definitions, prompts and resource metadata derive from upstream. See [LICENSE](LICENSE).
