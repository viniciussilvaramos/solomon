import warnings
import argparse
import asyncio
import os
import sys
from pathlib import Path

from agent_framework import FileHistoryProvider
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style
from rich.console import Console

from solomon.clients import create_local_client
from solomon.prompt import get_system_prompt
from solomon.renderer import Renderer
from solomon.tools.system import SystemTools, get_coding_tools
from solomon.tools.web import get_web_tools, verify_playwright_installation
from solomon.tools.navigation import get_navigation_tools
from solomon.config import Config
from solomon.infrastructure import get_strategy_from_config, get_tokenizer

console = Console()
warnings.filterwarnings("ignore", message=r"\[FILE_HISTORY\].*", category=FutureWarning)


async def main():
    # Initialize the config system (directories, etc.)
    Config.initialize()

    # Pre-flight check for web tool dependencies
    await verify_playwright_installation()

    # Set up argument parsing
    parser = argparse.ArgumentParser(description="Solomon Elite Architect CLI")

    # Configuration commands
    parser.add_argument("--set-url", type=str, help="Set and save the llama-server URL")
    parser.add_argument("--set-model", type=str, help="Set and save the model name")

    # Compaction Configuration commands
    parser.add_argument("--set-compaction-enabled", type=str, choices=["on", "off"],
                        help="Enable or disable the compaction framework")
    parser.add_argument("--set-compaction-strategy", type=str,
                        help="Set compaction strategy (budget, truncation, sliding_window, tool_selective)")
    parser.add_argument("--set-compaction-budget", type=int, help="Set token budget for compaction")
    parser.add_argument("--set-compaction-tools", type=int, help="Set number of last tools to keep")
    parser.add_argument("--set-compaction-groups", type=int, help="Set number of last groups to keep")

    # Summarization Configuration (Internal to the compaction framework)
    parser.add_argument("--set-summarization", type=str, choices=["on", "off"],
                        help="Enable or disable summarization within the compaction framework")

    # Runtime arguments
    parser.add_argument(
        "-s", "--source-dir",
        type=str,
        default=os.getcwd(),
        help="The root directory of the project to analyze (default: current directory)"
    )
    parser.add_argument(
        "-u", "--llama-url",
        type=str,
        help="Override the llama-server URL for this session"
    )
    parser.add_argument(
        "-m", "--model",
        type=str,
        help="Override the model name for this session"
    )
    parser.add_argument(
        "-f", "--file",
        type=str,
        help="Read the contents of a file and send it as the first message to the LLM"
    )

    args = parser.parse_args()

    # Handle configuration updates via CLI
    updated = False
    if args.set_url:
        Config.set("llama_url", args.set_url)
        updated = True
        console.print(f"[green]URL updated to:[/green] {args.set_url}")
    if args.set_model:
        Config.set("model", args.set_model)
        updated = True
        console.print(f"[green]Model updated to:[/green] {args.set_model}")

    if args.set_compaction_enabled:
        enabled = args.set_compaction_enabled == "on"
        Config.set("compaction_enabled", enabled)
        updated = True
        console.print(f"[green]Compaction framework updated to:[/green] {args.set_compaction_enabled}")

    if args.set_compaction_strategy:
        Config.set("compaction_strategy", args.set_compaction_strategy)
        updated = True
        console.print(f"[green]Compaction strategy updated to:[/green] {args.set_compaction_strategy}")
    if args.set_compaction_budget:
        Config.set("compaction_token_budget", args.set_compaction_budget)
        updated = True
        console.print(f"[green]Compaction budget updated to:[/green] {args.set_compaction_budget}")
    if args.set_compaction_tools:
        Config.set("compaction_keep_last_tools", args.set_compaction_tools)
        updated = True
        console.print(f"[green]Keep last tools updated to:[/green] {args.set_compaction_tools}")
    if args.set_compaction_groups:
        Config.set("compaction_keep_last_groups", args.set_compaction_groups)
        updated = True
        console.print(f"[green]Keep last groups updated to:[/green] {args.set_compaction_groups}")

    if args.set_summarization:
        enabled = args.set_summarization == "on"
        Config.set("summarization_enabled", enabled)
        updated = True
        console.print(f"[green]Summarization updated to:[/green] {args.set_summarization}")

    if updated:
        return  # Exit after updating config

    # Determine final values (Arg > Config > Default)
    final_url = args.llama_url or Config.get("llama_url", "http://localhost:8080")
    final_model = args.model or Config.get("model", "local-model")
    source_dir = os.path.abspath(args.source_dir)

    # Read initial message from file if -f is provided
    initial_message = None
    if args.file:
        file_path = Path(args.file)
        if not file_path.exists():
            console.print(f"[bold red]Error:[/bold red] File not found: {args.file}")
            sys.exit(1)
        try:
            initial_message = file_path.read_text(encoding="utf-8")
            if not initial_message.strip():
                console.print("[yellow]Warning:[/yellow] File is empty. No initial message will be sent.[/yellow]")
            else:
                console.print(f"[cyan]Initial message loaded from:[/cyan] {args.file}")
        except Exception as e:
            console.print(f"[bold red]Error reading file:[/bold red] {e}")
            sys.exit(1)

    # Setup Agent Framework history provider using the centralized Config
    history_provider = FileHistoryProvider(Config.get_sessions_dir())

    style = Style.from_dict({
        "label": "#FFD700 bold",  # Gold
        "": "#32CD32 bold",  # Lime Green
    })

    session_prompt = PromptSession(
        vi_mode=True,
        style=style,
        history=FileHistory(str(Config.get_history_path())),
    )

    console.print(f"[bold green]Welcome to Solomon CLI![/bold green]")
    console.print(f"[yellow]Workspace root:[/yellow] {source_dir}")
    console.print(f"[yellow]LLM Endpoint:[/yellow] {final_url}")
    console.print(f"[yellow]Model:[/yellow] {final_model}")
    console.print("Type 'exit' or 'quit' to stop.")

    # Initialize Single Agent
    client = create_local_client(base_url=final_url, model_name=final_model)
    
    # Initialize system tools with the source directory
    sys_tools = SystemTools(source_dir)
    
    agent = client.as_agent(
        instructions=get_system_prompt(source_dir),
        tools=get_coding_tools(sys_tools) + get_web_tools() + get_navigation_tools(),
        context_providers=[history_provider],
        compaction_strategy=get_strategy_from_config(client),
        tokenizer=get_tokenizer()
    )
    agent_session = agent.create_session()

    # Send initial message from file if provided
    if initial_message is not None:
        renderer = Renderer()
        try:
            async for chunk in agent.run(initial_message, stream=True, session=agent_session):
                renderer.render(chunk)
        except (KeyboardInterrupt, asyncio.CancelledError):
            console.print("\n[yellow]Streaming interrupted by user. Returning to prompt...[/yellow]")
        finally:
            renderer.stop()

    while True:
        try:
            console.print()
            message = [("class:label", ">>> ")]

            user_input = await session_prompt.prompt_async(message=message)
            console.print()

            if user_input.lower() in ["exit", "quit"]:
                break

            if not user_input.strip():
                continue

            # Standard Single-Agent
            renderer = Renderer()
            try:
                async for chunk in agent.run(user_input, stream=True, session=agent_session):
                    renderer.render(chunk)
            except (KeyboardInterrupt, asyncio.CancelledError):
                console.print("\n[yellow]Streaming interrupted by user. Returning to prompt...[/yellow]")
            finally:
                renderer.stop()

        except (KeyboardInterrupt, asyncio.CancelledError):
            break
        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] {e}")


def run():
    """Synchronous wrapper for the async main function."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == '__main__':
    run()