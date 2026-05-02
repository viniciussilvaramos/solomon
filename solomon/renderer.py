import json
from rich.console import Group
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from agent_framework._types import AgentResponseUpdate, Content

class Renderer:
    def __init__(self):
        self.live = None
        self.current_type = None
        self.current_author = None
        self.current_function_name = None
        self.content = ""

    def _heal_json(self, json_str: str) -> str:
        """
        Attempts to make a partial JSON string valid by closing open quotes,
        brackets, and braces.
        """
        if not json_str:
            return "{}"
        
        stack = []
        is_escaped = False
        in_string = False
        
        for char in json_str:
            if is_escaped:
                is_escaped = False
                continue
            if char == '\\':
                is_escaped = True
                continue
            if char == '"':
                in_string = not in_string
                continue
            if not in_string:
                if char == '{':
                    stack.append('}')
                elif char == '[':
                    stack.append(']')
                elif char == '}':
                    if stack and stack[-1] == '}':
                        stack.pop()
                elif char == ']':
                    if stack and stack[-1] == ']':
                        stack.pop()
        
        healed = json_str
        if in_string:
            healed += '"'
            
        # Remove trailing comma if it exists before closing brackets
        healed = healed.rstrip()
        if healed.endswith(','):
            healed = healed[:-1]
            
        while stack:
            healed += stack.pop()
            
        return healed

    def _format_tool_call(self) -> Text:
        name = self.current_function_name or "unknown_function"
        args_raw = self.content
        text = Text()
        text.append(f"Tool: {name}\n", style="bold cyan")
        
        try:
            # Heal the partial JSON before parsing
            healed_args = self._heal_json(args_raw)
            args_json = json.loads(healed_args)
            if isinstance(args_json, dict):
                text.append("Arguments:\n", style="cyan")
                for k, v in args_json.items():
                    text.append(f"  {k}: ", style="bold white")
                    text.append(f"{v}\n", style="white")
            else:
                text.append(f"Value: {args_json}", style="white")
        except json.JSONDecodeError:
            # Fallback for truly malformed strings
            text.append("Arguments: ", style="cyan")
            text.append(f"{args_raw}...", style="dim white")
            
        return text

    def _get_renderable(self):
        author_title = f"{self.current_author} | " if self.current_author else ""
        
        if self.current_type == 'text_reasoning':
            return Panel(
                Markdown(self.content),
                title=f"{author_title}Reasoning",
                border_style="dim",
                style="dim" 
            )
        elif self.current_type == 'text':
            return Panel(
                Markdown(self.content),
                title=f"{author_title}Response",
                border_style="blue" if self.current_author else "default"
            )
        elif self.current_type == 'function_call':
            return Panel(
                self._format_tool_call(),
                title=f"{author_title}Tool Call",
                border_style="cyan"
            )
        elif self.current_type == 'function_result':
            return Panel(
                Text(self.content, style="bold green"),
                title=f"{author_title}Tool Result",
                border_style="green"
            )
        elif self.current_type == 'usage':
            return Panel(
                Text(self.content, style="dim white"),
                title=f"{author_title}Usage",
                border_style="dim"
            )
        return Text(self.content)

    def _extract_value(self, content: Content) -> str:
        match content.type:
            case 'text_reasoning':
                if content.protected_data is not None:
                    val = content.protected_data
                    try:
                        parsed = json.loads(val)
                        if isinstance(parsed, dict):
                            return str(parsed.get('content', parsed.get('text', parsed)))
                        return str(parsed)
                    except:
                        return str(val)
                return ""
            case 'text':
                return content.text or ""
            case 'function_call':
                return getattr(content, 'arguments', '') or ""
            case 'function_result':
                res = getattr(content, 'result', '')
                if not res and hasattr(content, 'items'):
                    res = "\n".join([item.text for item in content.items if hasattr(item, 'text')])
                return str(res)
            case 'usage':
                usage = getattr(content, 'usage_details', None)
                if isinstance(usage, dict):
                    total = usage.get('total_token_count', 0)
                    inp = usage.get('input_token_count', 0)
                    out = usage.get('output_token_count', 0)
                    cached = usage.get('prompt/cached_tokens', 0)
                    
                    parts = [f"Tokens: {total:,} total ({inp:,} in / {out:,} out)"]
                    if cached:
                        parts.append(f"Cached: {cached:,}")
                    return " | ".join(parts)
                return str(usage) if usage else "No usage data"
            case _:
                return ""

    def render(self, chunk: AgentResponseUpdate):
        if hasattr(chunk, 'author_name') and chunk.author_name != self.current_author:
            self.current_author = chunk.author_name

        for content in chunk.contents:
            if content.type != self.current_type:
                if self.live:
                    self.live.stop()
                
                self.current_type = content.type
                
                if content.type == 'function_call':
                    self.current_function_name = getattr(content, 'name', 'unknown_function')
                    self.content = ""
                else:
                    self.content = ""
                
                self.live = Live(
                    self._get_renderable(), 
                    refresh_per_second=15,
                    auto_refresh=True, 
                    vertical_overflow="visible"
                )
                self.live.start()

            value = self._extract_value(content)
            
            if content.type in ('function_result', 'usage'):
                self.content = value
            else:
                self.content += value
                
            self.live.update(self._get_renderable())

    def stop(self):
        if self.live:
            self.live.stop()
