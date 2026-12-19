import typer
from lectern import __version__

app = typer.Typer(help="Lectern: search your own notes and PDFs.", no_args_is_help=True)


@app.command()
def version() -> None:
    """Print the Lectern version."""
    print(f"lectern {__version__}")