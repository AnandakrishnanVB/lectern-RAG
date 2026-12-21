#cli.py
import sys
from pathlib import Path
import typer
from lectern import __version__
from lectern.config import default_folder_location
from lectern.db import connect
from lectern.search import search,list_documents,status
from lectern.ingest import add_folder,index_folder,remove_folder,remove_file,reset,list_folders,ingest_file

app = typer.Typer(help="Lectern: search your own notes and PDFs.", no_args_is_help=True)

@app.command()
def version() -> None:
    """Print the Lectern version."""
    typer.echo(f"lectern {__version__}")

@app.command("add-folder")
def add_folder_cmd(
    folder: str,
    yes: bool = typer.Option(False, "--yes", "-y", help="Create the folder without asking."),
) -> None:
    """Register a folder for indexing. A bare name is created on the Desktop."""
    bare = "/" not in folder and "\\" not in folder and not folder.startswith(".")
    if bare:
        desktop = default_folder_location()
        if not desktop.exists():
            typer.echo(f"Desktop not found at {desktop}. Run: lectern config set default_folder_location <path>", err=True)
            raise typer.Exit(code=3)
        target = desktop / folder
    else:
        target = Path(folder)
    target = target.resolve()

    if not target.exists():
        if not yes:
            if not sys.stdin.isatty():
                typer.echo(f"Folder not found: {target}. Use --yes to create it.", err=True)
                raise typer.Exit(code=2)
            if not typer.confirm(f"Folder not found. Create it at {target}?", default=False):
                typer.echo("Cancelled.")
                raise typer.Exit(code=1)
        target.mkdir(parents=True)

    conn = connect()
    tag = add_folder(conn, target)
    conn.close()
    typer.echo(f"Added {target} (tag: {tag})")


@app.command("index")
def index_cmd(
    folder: str | None = typer.Argument(None, help="Folder or file to index. Omit to index all registered folders."),
    gpu: bool = typer.Option(False, "--gpu", help="Use the NVIDIA GPU for embedding (needs the CUDA build of PyTorch)."),
) -> None:
    """Index a folder or a single file, or every registered folder when no path is given."""
    device = "cpu"
    if gpu:
        import torch
        if not torch.cuda.is_available():
            typer.echo("GPU requested, but PyTorch can't see CUDA. Check the install, then try again.", err=True)
            raise typer.Exit(code=3)
        device = "cuda"

    conn = connect()

    if folder is not None:
        target = Path(folder).resolve()
        if not target.exists():
            conn.close()
            typer.echo(f"Not found: {target}", err=True)
            raise typer.Exit(code=2)
        if target.is_file():
            if target.suffix not in (".md", ".txt", ".pdf"):
                conn.close()
                typer.echo(f"Unsupported file type: {target.suffix}", err=True)
                raise typer.Exit(code=2)
            result = ingest_file(conn, target, None, device=device)
            conn.close()
            typer.echo(f"  {target.name}: {result}")
            typer.echo(f"device: {device}")
            return
        targets = [target]
    else:
        targets = list_folders(conn)
        if not targets:
            conn.close()
            typer.echo("No folders registered. Use: lectern add-folder <path>")
            raise typer.Exit(code=1)

    total = {"indexed": 0, "skipped": 0, "failed": 0}
    for target in targets:
        if not target.exists():
            typer.echo(f"Skipping missing folder: {target}", err=True)
            continue
        counts = index_folder(
            conn,
            target,
            on_file=lambda p: typer.echo(f"  indexing {p.name}..."),
            device=device,
        )
        for key in total:
            total[key] += counts[key]
    conn.close()
    typer.echo(f"device: {device}")
    typer.echo(f"indexed: {total['indexed']}, skipped: {total['skipped']}, failed: {total['failed']}")

    
@app.command("search")
def search_cmd(
    question: str,
    top_k: int = typer.Option(5, "--top-k", help="How many results to show."),) -> None:
    """Search your indexed notes and print the closest passages."""

    conn = connect()
    results = search(conn,question,top_k)
    conn.close()
    if not results:
        typer.echo("No matches")
        return
    for r in results:
        typer.echo(f"{r['score']:.3f}  {r['path']}  page {r['page']}")
        typer.echo(f"    {r['text'][:200]}")

@app.command("list")
def list_cmd() -> None:
    """List every file in the index, with its type, status, and chunk count."""
    conn = connect()
    results = list_documents(conn)
    conn.close()
    if not results:
        typer.echo("Index is empty")
        return
    typer.echo(f"{'TYPE':<4} {'STATUS':<8} {'CHUNKS':>6}  PATH")
    for r in results:
        typer.echo(f"{r['type']:<4} {r['status']:<8} {r['count']:>4}  {r['path']}")

@app.command("status")
def status_cmd() -> None:
    """Show how many folders, files, chunks, and vectors are indexed, and the database size."""
    conn = connect()
    s = status(conn)
    conn.close()
    typer.echo(f"Folders:  {s['folders']}")
    typer.echo(f"Files:    {s['files']}")
    typer.echo(f"Chunks:   {s['chunks']}")
    typer.echo(f"Vectors:  {s['vectors']}")
    typer.echo(f"DB size:  {s['db_bytes']} bytes({s['db_bytes'] / 1024:.1f} KB)")

@app.command("remove")
def remove_cmd(
    path: str,) -> None:
    """Remove a file or folder from the index. Files on disk are not touched."""
    conn = connect()
    target = Path(path).resolve()

    if target.is_file():
        removed = remove_file(conn, target)
        kind = "file"
    else:
        removed = remove_folder(conn, target)
        kind = "folder"
    conn.close()

    if not removed:
        typer.echo("Not in the index.")
        raise typer.Exit(code=1)
    typer.echo(f"{kind} removed: {target}")


@app.command("reset")
def reset_cmd(
    yes: bool = typer.Option(False, "--yes", "-y", help="Clear the index without asking."),) -> None:
    """Clear the whole index. Files on disk are not touched."""
    if not yes:
        if not sys.stdin.isatty():
            typer.echo("Use --yes to clear the index without a terminal.", err=True)
            raise typer.Exit(code=2)
        if not typer.confirm("Delete the whole index? Files on disk are not touched.", default=False):
            typer.echo("Cancelled.")
            raise typer.Exit(code=1)

    conn = connect()
    reset(conn)
    conn.close()
    typer.echo("Index cleared.")


@app.command("doctor")
def doctor_cmd() -> None:
    """Check the setup: Python version, the vector extension, the embedding model, and the database. Exits with code 3 if a check fails."""
    import sys

    from lectern.embed import _get_model

    def check_python():
        if sys.version_info < (3, 10):
            raise RuntimeError(f"Python {sys.version_info.major}.{sys.version_info.minor} is older than 3.10")

    def check_extension():
        conn = connect()
        conn.close()

    def check_model():
        _get_model()

    def check_database():
        conn = connect()
        conn.execute("SELECT COUNT(*) FROM files").fetchone()
        conn.close()

    checks = [
        ("Python version", check_python),
        ("Vector extension", check_extension),
        ("Embedding model", check_model),
        ("Database", check_database),
    ]

    failed = False
    for name, check in checks:
        try:
            check()
            typer.echo(f"{name}: ok")
        except Exception as exc:
            failed = True
            typer.echo(f"{name}: FAIL, {exc}")

    if failed:
        raise typer.Exit(code=3)



@app.command("serve")
def serve_cmd() -> None:
    """Start the MCP server so Claude can search your indexed notes."""
    from lectern.mcp_server import run

    run()

@app.command("setup-claude")
def setup_claude_cmd() -> None:
    """Add the Lectern server to Claude Desktop's config file, keeping any other servers."""
    import json
    import os
    import sys

    appdata = os.environ.get("APPDATA")
    if not appdata:
        typer.echo("APPDATA is not set. This command supports Windows only for now.", err=True)
        raise typer.Exit(code=3)

    config_file = Path(appdata) / "Claude" / "claude_desktop_config.json"
    exe = Path(sys.executable).parent / "lectern.exe"
    if not exe.exists():
        typer.echo(f"lectern.exe not found at {exe}. Run: pip install -e .", err=True)
        raise typer.Exit(code=3)

    data_dir = (Path.cwd() / ".lectern").resolve()

    config = {}
    if config_file.exists():
        try:
            config = json.loads(config_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            typer.echo(f"Cannot read {config_file}: {exc}. Fix or remove it, then run again.", err=True)
            raise typer.Exit(code=2)

    config.setdefault("mcpServers", {})
    config["mcpServers"]["lectern"] = {
        "command": str(exe),
        "args": ["serve"],
        "env": {"LECTERN_DATA_DIR": str(data_dir)},
    }

    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(json.dumps(config, indent=2), encoding="utf-8")
    typer.echo(f"Added lectern to {config_file}")
    typer.echo("Restart Claude Desktop to load it.")