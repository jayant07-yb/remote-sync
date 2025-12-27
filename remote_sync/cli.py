import typer
from remote_sync.config import load_config
from remote_sync.sync import sync as sync_impl

app = typer.Typer()

@app.command()
def sync(config: str = typer.Option(None, help="Path to config file")):
    """
    Bidirectional project sync over SSH.
    """
    cfg = load_config(config)
    sync_impl(cfg)

def main():
    app()

if __name__ == "__main__":
    main()
