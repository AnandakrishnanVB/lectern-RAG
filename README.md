# Lectern

Local RAG search over your own notes and PDFs, with Claude via MCP.

Lectern indexes folders of notes and PDFs on your computer, then lets Claude answer your questions from them. Each answer names the file and page it came from. Your documents stay on your machine; only the passages Claude needs for a question are sent to it.

## Use cases

- **Exam revision:** ask Claude questions about your course notes and past papers.
- **Personal document search:** find the passage you half-remember across a folder of PDFs.
- **Research notes:** ask what your reading says about a topic, with the source for each point.

## How it works

1. **Index:** each file is read, split into chunks of about 170 words, and each chunk is turned into a 384-number vector that captures its meaning. The text and vectors are stored in one SQLite file.
2. **Search:** your question is turned into a vector the same way, and the chunks with the closest vectors are returned.
3. **Answer:** Claude receives those passages through the MCP server, and writes the answer from them.

Lectern is retrieval, not generation. It finds the passages; Claude writes the answer.

## Technology

| Part | Technology |
|---|---|
| Language | Python 3.10+ |
| Database | SQLite, with the sqlite-vector extension for vector search |
| Embeddings | Sentence Transformers, model `all-MiniLM-L6-v2` (384 dimensions, 256-token input limit) |
| PDF reading | pypdf |
| CLI | Typer |
| Claude integration | MCP Python SDK (v2), stdio transport |
| Tests | pytest |

## Requirements

- Python 3.10 or newer
- Git
- Claude Desktop
- Windows is tested. Linux is untested.
- Optional: an NVIDIA GPU with a CUDA-capable driver, for `lectern index --gpu`

## Install

```bash
git clone https://github.com/AnandakrishnanVB/Lectern-RAG.git
cd Lectern-RAG
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS and Linux
```

**Step 1: Install PyTorch.** Lectern uses PyTorch to run the embedding model. On Windows, `pip install torch` installs the CPU-only build, which can't use an NVIDIA GPU. To enable the GPU, install the CUDA build first:

1. Run `nvidia-smi` in a terminal. If it prints a table, note the **CUDA Version** in the top right. If the command isn't found, skip this step and use the CPU build.
2. Go to [pytorch.org](https://pytorch.org), choose **Stable**, **Windows**, **Pip**, **Python**, and the CUDA version at or below the one `nvidia-smi` shows. Copy the install command it gives you.
3. Run that command in the activated virtual environment. For example:
   ```bash
   pip install torch --index-url https://download.pytorch.org/whl/cu132
   ```
   Use the exact command from pytorch.org, since the index URL depends on your CUDA version.

Check the install:

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

`True` means a GPU build that can see your NVIDIA card. `False` means the CPU build, or no usable NVIDIA GPU. Lectern still works either way. Only `lectern index --gpu` requires `True`.

**Step 2: Install Lectern.**

```bash
pip install -e .
```

Use `-e` when developing Lectern. For a normal user, `pip install .` is enough, and the commands keep working if the folder moves.

The model downloads on first use, about 90 MB.

## Quickstart.

```bash
lectern add-folder "C:\path\to\your\notes" --yes
lectern index
lectern search "your question" --top-k 3
```

`add-folder` registers a folder, and `lectern index` with no path re-indexes every registered folder. To index one folder directly without registering it, give its path: `lectern index "C:\path\to\your\notes"`. To index a single file, pass its path: `lectern index "C:\path\to\notes.pdf"`.

With no path and no registered folders, `index` stops with a message and indexes nothing, so it never scans the folder you happen to be in.

The first `index` is slow, because every chunk goes through the model. Later runs skip unchanged files. For faster indexing on an NVIDIA GPU, install the CUDA build of PyTorch first (see Install), then use `lectern index --gpu`. It stops with an error if PyTorch can't see CUDA, rather than quietly running on the CPU.

Every command is also available as `lt`, for example `lt index --gpu`.

## Connect Claude Desktop

Run the setup command from the project folder:

```bash
lectern setup-claude
```

Then quit Claude Desktop completely from the system tray and open it again. Ask a question about your notes, and Claude should call the `search_notes` tool.

**Manual setup**

If the command doesn't find your config file, open Claude Desktop, go to Settings, then Extensions, and choose **Edit config**. Put this in the file, replacing the two paths with your own:

```json
{
  "mcpServers": {
    "lectern": {
      "command": "C:\\path\\to\\Lectern-RAG\\.venv\\Scripts\\lectern.exe",
      "args": ["serve"],
      "env": {
        "LECTERN_DATA_DIR": "C:\\path\\to\\Lectern-RAG\\.lectern"
      }
    }
  }
}
```

The file must hold exactly one JSON object. Double backslashes are required in paths.

## MCP server.

The MCP server lets Claude search and list the documents Lectern has indexed. It is read-only: Claude can find and describe your material, but it cannot add, change, or delete anything.

| Item | Value |
|---|---|
| Server name | `lectern` |
| SDK | MCP Python SDK v2 (`mcp.server.mcpserver.MCPServer`) |
| Transport | stdio, started by Claude Desktop |
| Start command | `lectern serve` |
| Module | `lectern/mcp_server.py` |

Claude Desktop starts the server from its own folder, so the config must set the data folder with `LECTERN_DATA_DIR`. Without it, the tools fail with an error.

**Tools**

`search_notes(question, top_k=5)` finds the passages closest in meaning to a question. It returns a list, closest first, where each item has `path`, `page` (null for text files), `text` (about 170 words), and `score` (higher means closer). Only indexed files are searched. If nothing matches, it returns an empty list.

`list_docs()` lists the indexed files, one per entry, with `path`, `type`, `status`, and `count` (the number of chunks; 0 for failed files). It returns an empty list if the index is empty.

**Not exposed to Claude**

Commands that change the index or the disk (`add-folder`, `index`, `remove`, `reset`) stay in the terminal, where you confirm them yourself. Checks for your own use (`status`, `doctor`, `version`) are not tools.

**Behaviour and safety**

- Each call opens and closes its own connection, so nothing carries over between questions.
- Passages come from your documents, which can contain any text. Claude answers from them and does not act on instructions found inside them.
- The server writes its protocol messages to standard output and any logs to standard error, so output cannot corrupt the connection.

**Testing the MCP server**

With `LECTERN_DATA_DIR` set to the absolute `.lectern` folder:

```bash
python -c "from lectern.mcp_server import search_notes; print(search_notes('photosynthesis', 2))"
python -c "from lectern.mcp_server import list_docs; print(list_docs())"
```

The first should return the page 1 passage from `sample.pdf` first. The second should list `sample.pdf` as `indexed`. Then `lectern serve` should wait silently, which is correct for a stdio server; stop it with Ctrl+C.

**Limitations**

- No folder or subject filter yet, so Claude searches every indexed file.
- No tool to read the chunks around a result.
- The index reflects the last `lectern index` run, not the current state of your files.

## Using it

**Ask Claude.** Ask in plain language, for example:

- "What does my biology notes say about photosynthesis?"
- "Which of my files cover the Cortex-M processors?"
- "What material do I have on embedded C?"

Claude chooses the tools itself, and it names the source of each answer.

**Check in the terminal:**

```bash
lectern list              # what is indexed, with type, status, and chunk count
lectern status            # totals and database size
lectern search "question" --top-k 3   # the passages that match
```

When Claude's answer looks wrong, run `lectern search` with the same question. If the right passage doesn't appear there, re-index that folder.

## Commands

| Command | What it does |
|---|---|
| `lectern add-folder <path>` | Register a folder for indexing. A bare name is created on the Desktop. `--yes` skips the prompt. |
| `lectern index [path] [--gpu]` | Index a folder or a single file, or every registered folder with no path. `--gpu` uses the NVIDIA GPU and needs the CUDA build of PyTorch. Unchanged files are skipped. |
| `lectern search "<question>"` | Print the passages closest to the question. `--top-k` sets how many. |
| `lectern list` | List indexed files with type, status, and chunk count. |
| `lectern status` | Show counts of folders, files, chunks, and vectors, and the database size. |
| `lectern remove <path>` | Remove a file or folder from the index. Files on disk are not touched. |
| `lectern reset` | Clear the whole index after confirmation. `--yes` skips the prompt. |
| `lectern doctor` | Check the Python version, the vector extension, the model, and the database. |
| `lectern serve` | Start the MCP server. Claude Desktop runs this for you. |
| `lectern setup-claude` | Write the Lectern entry into Claude Desktop's config. |
| `lectern version` | Print the version. |

The short name `lt` works for every command above.

Exit codes: 0 for success, 1 for a cancelled prompt or a not-found result, 2 for bad usage such as a missing folder without `--yes`, and 3 for a setup problem.

## Troubleshooting

- **Claude doesn't show the tool.** Check that the config file is valid JSON with one top-level object, restart Claude fully from the system tray, and read the MCP logs in the Claude data folder.
- **Claude's answers are empty or off-topic.** Run `lectern status`. If the file count is zero, register your folder with `add-folder` and run `lectern index`. If it's correct, check the question with `lectern search`.
- **The first index is slow.** The model loads and embeds each chunk, so a large folder takes minutes. This is expected; it doesn't mean the command is stuck.
- **`--gpu` stops with "PyTorch can't see CUDA".** The CPU-only build of PyTorch is installed. Follow Step 1 in the Install section, then check with the `torch.cuda.is_available()` command.
- **A file shows `failed`.** It has no text layer, usually a scanned or handwritten PDF. Run `lectern list` to see the status. OCR isn't supported yet.
- **`lectern` or `lt` is not recognised.** Activate the virtual environment with `.venv\Scripts\activate`, or run the install step again.
- **`lectern` or `lt` gives `No module named 'lectern'`.** The package isn't installed in the active virtual environment. Run `pip install -e .` again. If pip reports a `~ectern-rag` folder in `site-packages`, delete it and reinstall.
- **`pip install` fails with `WinError 32` on `lectern.exe`.** Something is still running Lectern, usually Claude Desktop's MCP server. Quit Claude Desktop from the system tray, then try the install again.

## Privacy

- Documents, extracted text, and vectors are stored only in the `.lectern` folder inside the project.
- The embedding model runs locally. Nothing is sent to a third party for indexing or search.
- Claude receives only the passages a search returns, and only when you ask a question that uses them.

## Limitations

- Text files (`.txt`, `.md`) and PDFs with a text layer. Scanned and handwritten PDFs are recorded as `failed`.
- Search covers all indexed files. A filter by folder or subject in Claude is not yet available.
- Windows is tested. Linux support is untested.
- The index is rebuilt by running `lectern index` again, not updated automatically when files change.
- The embedding model reads at most 256 tokens per chunk. Chunks of about 170 words stay within that limit for ordinary prose; dense technical text with long terms may use more tokens and get cut off.

## Licence

Copyright (c) 2026 Anandakrishnan VB. All rights reserved.

The source code is published so you can read it and run it on your own machine. You may not copy, modify, or redistribute it, in whole or in part, without written permission from the author.
