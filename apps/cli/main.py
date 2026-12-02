from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Annotated, Optional

import httpx
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="aim",
    help="AIM - AI Intelligent Memory CLI",
    add_completion=False,
)
console = Console()

CONFIG_DIR = Path.home() / ".aim" / "cli"
CONFIG_FILE = CONFIG_DIR / "config.json"


def load_config() -> dict:
    """Load CLI configuration from file."""
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            return {}
    return {}


def save_config(config: dict) -> None:
    """Save CLI configuration to file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2))


# Global state
class CLIState:
    def __init__(self):
        config = load_config()
        self.base_url: str = config.get("base_url", "http://localhost:8000")
        self.project_id: Optional[str] = config.get("project_id")
        self.credential: Optional[str] = config.get("credential")
        self.agent_id: Optional[str] = config.get("agent_id")

    def save(self) -> None:
        save_config({
            "base_url": self.base_url,
            "project_id": self.project_id,
            "credential": self.credential,
            "agent_id": self.agent_id,
        })


state = CLIState()


def get_client() -> httpx.Client:
    return httpx.Client(base_url=state.base_url, timeout=30.0)


def require_project() -> str:
    if not state.project_id:
        console.print("[red]Error: No project selected. Use 'aim project select <project_id>' or set AIM_PROJECT_ID[/red]")
        raise typer.Exit(1)
    return state.project_id


def require_auth() -> tuple[str, str]:
    if not state.credential or not state.agent_id:
        console.print("[red]Error: Not authenticated. Use 'aim auth login'[/red]")
        raise typer.Exit(1)
    return state.credential, state.agent_id


def auth_headers() -> dict[str, str]:
    credential, agent_id = require_auth()
    return {
        "Authorization": f"Bearer {credential}",
        "X-AIM-Agent": agent_id,
    }


# Project commands
project_app = typer.Typer(name="project", help="Project management")
app.add_typer(project_app)


@project_app.command("create")
def project_create(
    name: Annotated[str, typer.Argument(help="Project name")],
    description: Annotated[Optional[str], typer.Option(help="Project description")] = None,
):
    """Create a new project."""
    with get_client() as client:
        resp = client.post("/api/v1/projects", json={"name": name, "description": description})
        if resp.status_code == 201:
            project = resp.json()
            console.print(f"[green]Created project:[/green] {project['project_id']}")
            console.print(f"  Name: {project['name']}")
            console.print(f"  Description: {project['description']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@project_app.command("list")
def project_list(
    status: Annotated[Optional[str], typer.Option(help="Filter by status")] = None,
    limit: Annotated[int, typer.Option(help="Max results")] = 50,
):
    """List projects."""
    with get_client() as client:
        params = {"limit": limit}
        if status:
            params["status"] = status
        resp = client.get("/api/v1/projects", params=params)
        if resp.status_code == 200:
            data = resp.json()
            projects = data["data"]
            table = Table(title="Projects")
            table.add_column("ID", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Status", style="yellow")
            table.add_column("Description")
            table.add_column("Created")
            for p in projects:
                table.add_row(p["project_id"], p["name"], p["status"], p["description"] or "", p["created_at"])
            console.print(table)
            console.print(f"Total: {data['meta']['total']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@project_app.command("show")
def project_show(
    project_id: Annotated[Optional[str], typer.Argument(help="Project ID")] = None,
):
    """Show project details."""
    pid = project_id or require_project()
    with get_client() as client:
        resp = client.get(f"/api/v1/projects/{pid}")
        if resp.status_code == 200:
            project = resp.json()
            console.print(f"[bold]Project:[/bold] {project['project_id']}")
            console.print(f"  Name: {project['name']}")
            console.print(f"  Description: {project['description']}")
            console.print(f"  Status: {project['status']}")
            console.print(f"  Config: {json.dumps(project['config'], indent=2)}")
            console.print(f"  Created: {project['created_at']}")
            console.print(f"  Updated: {project['updated_at']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@project_app.command("select")
def project_select(
    project_id: Annotated[str, typer.Argument(help="Project ID")],
):
    """Select active project."""
    state.project_id = project_id
    state.save()
    console.print(f"[green]Selected project:[/green] {project_id}")


@project_app.command("archive")
def project_archive(
    project_id: Annotated[Optional[str], typer.Argument(help="Project ID")] = None,
):
    """Archive a project."""
    pid = project_id or require_project()
    with get_client() as client:
        resp = client.post(f"/api/v1/projects/{pid}/archive")
        if resp.status_code == 200:
            console.print(f"[green]Archived project:[/green] {pid}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


# Agent commands
agent_app = typer.Typer(name="agent", help="Agent management")
app.add_typer(agent_app)


@agent_app.command("register")
def agent_register(
    name: Annotated[str, typer.Argument(help="Agent name")],
    description: Annotated[Optional[str], typer.Option(help="Agent description")] = None,
    role: Annotated[Optional[str], typer.Option(help="Agent role")] = None,
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
):
    """Register a new agent."""
    pid = project_id or require_project()
    with get_client() as client:
        resp = client.post(
            f"/api/v1/projects/{pid}/agents",
            json={"name": name, "description": description, "role": role},
        )
        if resp.status_code == 201:
            agent = resp.json()
            console.print(f"[green]Registered agent:[/green] {agent['agent_id']}")
            console.print(f"  Name: {agent['name']}")
            console.print(f"  Role: {agent['role']}")
            console.print(f"  Credential: [yellow]{agent['credential']}[/yellow]")
            console.print("[dim]Save this credential - it won't be shown again![/dim]")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@agent_app.command("list")
def agent_list(
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
    status: Annotated[Optional[str], typer.Option(help="Filter by status")] = None,
    limit: Annotated[int, typer.Option(help="Max results")] = 50,
):
    """List agents."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        params = {"limit": limit}
        if status:
            params["status"] = status
        resp = client.get(f"/api/v1/projects/{pid}/agents", headers=headers, params=params)
        if resp.status_code == 200:
            data = resp.json()
            agents = data["data"]
            table = Table(title="Agents")
            table.add_column("ID", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Role", style="yellow")
            table.add_column("Status")
            table.add_column("Created")
            for a in agents:
                table.add_row(a["agent_id"], a["name"], a["role"] or "", a["status"], a["created_at"])
            console.print(table)
            console.print(f"Total: {data['meta']['total']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@agent_app.command("show")
def agent_show(
    agent_id: Annotated[str, typer.Argument(help="Agent ID")],
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
):
    """Show agent details."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        resp = client.get(f"/api/v1/projects/{pid}/agents/{agent_id}", headers=headers)
        if resp.status_code == 200:
            agent = resp.json()
            console.print(f"[bold]Agent:[/bold] {agent['agent_id']}")
            console.print(f"  Name: {agent['name']}")
            console.print(f"  Description: {agent['description']}")
            console.print(f"  Role: {agent['role']}")
            console.print(f"  Status: {agent['status']}")
            console.print(f"  Credential Type: {agent['credential_type']}")
            console.print(f"  Created: {agent['created_at']}")
            console.print(f"  Last Active: {agent['last_active_at']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@agent_app.command("rotate-credential")
def agent_rotate_credential(
    agent_id: Annotated[str, typer.Argument(help="Agent ID")],
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
):
    """Rotate agent credential."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        resp = client.post(f"/api/v1/projects/{pid}/agents/{agent_id}/rotate-credential", headers=headers)
        if resp.status_code == 200:
            result = resp.json()
            console.print(f"[green]Rotated credential for agent:[/green] {agent_id}")
            console.print(f"  New credential: [yellow]{result['credential']}[/yellow]")
            console.print("[dim]Save this credential - it won't be shown again![/dim]")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@agent_app.command("login")
def agent_login(
    project_id: Annotated[str, typer.Argument(help="Project ID")],
    credential: Annotated[str, typer.Argument(help="API credential")],
):
    """Authenticate and set active agent."""
    # Verify credential by calling an endpoint
    with get_client() as client:
        headers = {"Authorization": f"Bearer {credential}", "X-AIM-Agent": "temp"}
        resp = client.get(f"/api/v1/projects/{project_id}/agents", headers=headers)
        if resp.status_code == 200:
            # Find which agent this credential belongs to
            agents = resp.json()["data"]
            for agent in agents:
                # We can't easily verify without trying each, so just use the first
                # In practice, the server would return the agent ID on auth
                state.project_id = project_id
                state.credential = credential
                state.agent_id = agent["agent_id"]
                state.save()
                console.print(f"[green]Logged in as:[/green] {agent['name']} ({agent['agent_id']})")
                return
            console.print("[red]Error: Could not determine agent[/red]")
            raise typer.Exit(1)
        else:
            console.print(f"[red]Error: Invalid credential[/red]")
            raise typer.Exit(1)


# Memory commands
memory_app = typer.Typer(name="memory", help="Memory management")
app.add_typer(memory_app)


@memory_app.command("add")
def memory_add(
    title: Annotated[str, typer.Argument(help="Memory title")],
    content: Annotated[str, typer.Argument(help="Memory content")],
    memory_type: Annotated[str, typer.Option(help="Memory type")] = "semantic",
    visibility: Annotated[str, typer.Option(help="Visibility")] = "agent_private",
    tags: Annotated[Optional[str], typer.Option(help="Comma-separated tags")] = None,
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
):
    """Add a new memory."""
    pid = project_id or require_project()
    headers = auth_headers()
    
    # Get private partition
    with get_client() as client:
        resp = client.get(f"/api/v1/projects/{pid}/partitions", headers=headers)
        if resp.status_code != 200:
            console.print(f"[red]Error getting partitions:[/red] {resp.json()}")
            raise typer.Exit(1)
        
        partitions = resp.json()["data"]
        agent_id = headers["X-AIM-Agent"]
        private_partition = next(
            (p for p in partitions if p["partition_type"] == "agent_private" and str(p["owner_agent_id"]) == agent_id),
            None
        )
        if not private_partition:
            console.print("[red]Error: No private partition found[/red]")
            raise typer.Exit(1)
        
        tag_list = [t.strip() for t in tags.split(",")] if tags else []
        
        resp = client.post(
            f"/api/v1/projects/{pid}/memories",
            headers=headers,
            json={
                "partition_id": private_partition["partition_id"],
                "memory_type": memory_type,
                "visibility": visibility,
                "title": title,
                "content": content,
                "tags": tag_list,
                "metadata": {},
            },
        )
        if resp.status_code == 201:
            memory = resp.json()
            console.print(f"[green]Created memory:[/green] {memory['memory_id']}")
            console.print(f"  Title: {memory['title']}")
            console.print(f"  Type: {memory['memory_type']}")
            console.print(f"  Visibility: {memory['visibility']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@memory_app.command("get")
def memory_get(
    memory_id: Annotated[str, typer.Argument(help="Memory ID")],
    version: Annotated[Optional[str], typer.Option(help="Version (default: latest)")] = None,
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
):
    """Get a memory."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        params = {}
        if version:
            params["version"] = version
        resp = client.get(f"/api/v1/projects/{pid}/memories/{memory_id}", headers=headers, params=params)
        if resp.status_code == 200:
            memory = resp.json()
            console.print(f"[bold]Memory:[/bold] {memory['memory_id']}")
            console.print(f"  Title: {memory['title']}")
            console.print(f"  Type: {memory['memory_type']}")
            console.print(f"  Visibility: {memory['visibility']}")
            console.print(f"  Version: {memory['current_version']}")
            console.print(f"  Content:\n{memory['version']['content']}")
            if memory['version'].get('change_reason'):
                console.print(f"  Change: {memory['version']['change_reason']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@memory_app.command("search")
def memory_search(
    query: Annotated[str, typer.Argument(help="Search query")],
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
    limit: Annotated[int, typer.Option(help="Max results")] = 10,
    memory_type: Annotated[Optional[str], typer.Option(help="Filter by type")] = None,
):
    """Search memories."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        resp = client.post(
            f"/api/v1/projects/{pid}/search",
            headers=headers,
            json={"project_id": pid, "query": query, "limit": limit, "memory_types": [memory_type] if memory_type else None},
        )
        if resp.status_code == 200:
            data = resp.json()
            results = data["data"]
            table = Table(title=f"Search Results for '{query}'")
            table.add_column("ID", style="cyan")
            table.add_column("Title", style="green")
            table.add_column("Type", style="yellow")
            table.add_column("Snippet")
            table.add_column("Version")
            for r in results:
                table.add_row(r["memory_id"], r["title"], r["memory_type"], r["snippet"][:80], str(r["version"]))
            console.print(table)
            console.print(f"Total: {data['meta']['total']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@memory_app.command("publish")
def memory_publish(
    memory_id: Annotated[str, typer.Argument(help="Memory ID")],
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
):
    """Publish a private memory to shared partition."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        # Get shared partition
        resp = client.get(f"/api/v1/projects/{pid}/partitions", headers=headers)
        partitions = resp.json()["data"]
        shared_partition = next((p for p in partitions if p["partition_type"] == "project_shared"), None)
        if not shared_partition:
            console.print("[red]Error: No shared partition found[/red]")
            raise typer.Exit(1)
        
        resp = client.post(
            f"/api/v1/projects/{pid}/memories/{memory_id}/publish",
            headers=headers,
            json={"target_partition_id": shared_partition["partition_id"]},
        )
        if resp.status_code == 200:
            memory = resp.json()
            console.print(f"[green]Published memory:[/green] {memory['memory_id']}")
            console.print(f"  Title: {memory['title']}")
            console.print(f"  Partition: {memory['partition_id']}")
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


@memory_app.command("history")
def memory_history(
    memory_id: Annotated[str, typer.Argument(help="Memory ID")],
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
    limit: Annotated[int, typer.Option(help="Max results")] = 20,
):
    """Show memory version history."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        resp = client.get(f"/api/v1/projects/{pid}/memories/{memory_id}/history", headers=headers, params={"limit": limit})
        if resp.status_code == 200:
            data = resp.json()
            versions = data["data"]
            table = Table(title=f"History for {memory_id}")
            table.add_column("Version", style="cyan")
            table.add_column("Change Reason", style="green")
            table.add_column("Created By")
            table.add_column("Created At")
            for v in versions:
                table.add_row(str(v["version_number"]), v["change_reason"] or "", v["created_by"], v["created_at"])
            console.print(table)
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


# Partition commands
partition_app = typer.Typer(name="partition", help="Partition management")
app.add_typer(partition_app)


@partition_app.command("list")
def partition_list(
    project_id: Annotated[Optional[str], typer.Option(help="Project ID")] = None,
    type: Annotated[Optional[str], typer.Option(help="Filter by type")] = None,
):
    """List partitions."""
    pid = project_id or require_project()
    headers = auth_headers()
    with get_client() as client:
        params = {}
        if type:
            params["type"] = type
        resp = client.get(f"/api/v1/projects/{pid}/partitions", headers=headers, params=params)
        if resp.status_code == 200:
            data = resp.json()
            partitions = data["data"]
            table = Table(title="Partitions")
            table.add_column("ID", style="cyan")
            table.add_column("Type", style="green")
            table.add_column("Visibility", style="yellow")
            table.add_column("Owner")
            table.add_column("Name")
            for p in partitions:
                table.add_row(p["partition_id"], p["partition_type"], p["visibility"], p["owner_agent_id"] or "N/A", p["name"] or "")
            console.print(table)
        else:
            console.print(f"[red]Error:[/red] {resp.json()}")
            raise typer.Exit(1)


# Config commands
config_app = typer.Typer(name="config", help="Configuration")
app.add_typer(config_app)


@config_app.command("show")
def config_show():
    """Show current configuration."""
    console.print(f"Base URL: {state.base_url}")
    console.print(f"Project ID: {state.project_id or 'Not set'}")
    console.print(f"Agent ID: {state.agent_id or 'Not set'}")
    console.print(f"Credential: {'Set' if state.credential else 'Not set'}")


@config_app.command("set-url")
def config_set_url(url: Annotated[str, typer.Argument(help="Base URL")]):
    """Set base URL."""
    state.base_url = url
    console.print(f"[green]Set base URL:[/green] {url}")


@config_app.command("set-project")
def config_set_project(project_id: Annotated[str, typer.Argument(help="Project ID")]):
    """Set active project."""
    state.project_id = project_id
    console.print(f"[green]Set project:[/green] {project_id}")


# Main entry point
@app.callback()
def main(
    url: Annotated[Optional[str], typer.Option("--url", "-u", help="Base URL")] = None,
    project: Annotated[Optional[str], typer.Option("--project", "-p", help="Project ID")] = None,
):
    """AIM - AI Intelligent Memory CLI"""
    if url:
        state.base_url = url
    if project:
        state.project_id = project


if __name__ == "__main__":
    app()