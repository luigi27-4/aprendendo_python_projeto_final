import asyncio
import os
import sys
from pathlib import Path
from urllib.error import URLError

import flet as ft

from core import (
    Agent,
    ExternalModel,
    Files,
    History,
    LocalModel,
    windows_local_model,
    windows_local_models,
)
from mobile_engine import DEFAULT_MODEL, MobileEngine

PROVIDERS = {
    "openai": ("OpenAI", "https://api.openai.com/v1"),
    "gemini": (
        "Google Gemini",
        "https://generativelanguage.googleapis.com/v1beta/openai",
    ),
    "anthropic": ("Anthropic Claude", "https://api.anthropic.com/v1"),
    "ollama-cloud": ("Ollama Cloud", "https://ollama.com/v1"),
    "custom": ("Outro (compatível com OpenAI)", ""),
}

THEMES = {
    "matrix": (
        "Matrix",
        ft.ThemeMode.DARK,
        "#07100B",
        "#4AF68A",
        "#CAF9D7",
        "monospace",
    ),
    "midnight": (
        "Meia-noite",
        ft.ThemeMode.DARK,
        "#0D1323",
        "#99B7FF",
        "#E4ECFF",
        None,
    ),
    "light": (
        "Claro",
        ft.ThemeMode.LIGHT,
        "#F5F7FC",
        "#334F9D",
        "#1A2342",
        None,
    ),
}


async def main(page: ft.Page):
    page.title = "MyOllama Mobile"
    page.padding = 16
    root = Path(
        os.environ.get(
            "FLET_APP_STORAGE_DATA",
            Path(__file__).resolve().parent.parent / ".local-data",
        )
    )
    root.mkdir(parents=True, exist_ok=True)
    files, history = (
        Files(root / "workspace"),
        History(root / "history.sqlite3"),
    )
    saved_theme = history.preference("theme", "matrix")
    saved_activity = history.preference("activity", "conversation")
    saved_model = history.preference("local_model", "")
    theme = ft.Dropdown(
        label="Tema",
        width=160,
        value=saved_theme if saved_theme in THEMES else "matrix",
        options=[
            ft.DropdownOption(key=key, text=value[0])
            for key, value in THEMES.items()
        ],
    )
    activity = ft.Dropdown(
        label="Modo",
        width=160,
        value=saved_activity
        if saved_activity in ("conversation", "work")
        else "conversation",
        options=[
            ft.DropdownOption(key="conversation", text="Conversa"),
            ft.DropdownOption(key="work", text="Work"),
        ],
    )

    def apply_theme():
        _, theme_mode, background, accent, foreground, font = THEMES[
            theme.value
        ]
        palette = ft.Theme(
            color_scheme_seed=accent,
            color_scheme=ft.ColorScheme(on_surface=foreground),
            font_family=font,
        )
        page.theme_mode = theme_mode
        page.bgcolor = background
        if theme_mode == ft.ThemeMode.DARK:
            page.dark_theme = palette
        else:
            page.theme = palette

    def theme_changed(e):
        apply_theme()
        history.set_preference("theme", theme.value)
        page.update()

    theme.on_select = theme_changed
    apply_theme()

    async def disconnect(e):
        history.db.close()

    page.on_disconnect = disconnect
    pending = None
    busy = False
    windows = sys.platform == "win32"
    android = (
        sys.platform == "android" or os.getenv("FLET_PLATFORM") == "android"
    )
    mobile = MobileEngine(root) if android else None
    server = "Ollama" if windows else "servidor local"
    status = ft.Text("", selectable=True, size=13)

    def chosen_model():
        selected = local_selection.value
        return selected if selected != "auto" else None

    def setup_required():
        return bool(
            mobile
            and mode.value == "local"
            and not mobile.ready(chosen_model() or DEFAULT_MODEL)
        )

    def refresh_setup():
        onboarding.visible = setup_required()
        send_button.disabled = busy or onboarding.visible

    mode = ft.Dropdown(
        label="Conexão de IA",
        value="local",
        options=[
            ft.DropdownOption(key="local", text="MyOllama local"),
            ft.DropdownOption(key="ollama", text="API Ollama no dispositivo"),
            ft.DropdownOption(key="external", text="API externa"),
        ],
    )
    port = ft.TextField(label="Porta do Ollama", value="11434", width=120)
    model_name = ft.TextField(
        label="Modelo Ollama", value="qwen3:4b", width=170
    )
    local_selection = ft.Dropdown(
        label="Modelo local",
        width=190,
        value=saved_model or "auto",
        options=[ft.DropdownOption(key="auto", text="Automático")],
    )
    if saved_model:
        local_selection.options.append(
            ft.DropdownOption(key=saved_model, text=saved_model)
        )

    def local_selection_changed(e):
        history.set_preference(
            "local_model",
            "" if local_selection.value == "auto" else local_selection.value,
        )
        refresh_setup()
        page.update()

    async def discover_models(e):
        if busy:
            return
        refresh_models.disabled = True
        status.value = "Buscando modelos instalados…"
        page.update()
        try:
            list_models = (
                mobile.list_models
                if mobile
                else (
                    windows_local_models
                    if windows
                    else LocalModel(8080).llama_models
                )
            )
            names = await asyncio.to_thread(list_models)
            local_selection.options = [
                ft.DropdownOption(key="auto", text="Automático")
            ] + [ft.DropdownOption(key=name, text=name) for name in names]
            if local_selection.value not in names:
                local_selection.value = "auto"
                local_selection_changed(None)
            status.value = f"{len(names)} modelo(s) local(is) disponível(is)."
        except Exception as error:
            status.value = connection_error(error, "local")
        finally:
            refresh_models.disabled = False
            page.update()

    def add_model(name):
        if name not in [option.key for option in local_selection.options]:
            local_selection.options.append(
                ft.DropdownOption(key=name, text=name)
            )
        local_selection.value = name
        local_selection_changed(None)

    async def install_model(import_file=False):
        nonlocal busy
        if busy or not mobile:
            return
        busy = True
        send_button.disabled = check_button.disabled = True
        setup_button.disabled = import_button.disabled = True
        mode.disabled = local_settings.disabled = True
        progress = 0.0

        def update_progress(value):
            nonlocal progress
            progress = value

        try:
            if import_file:
                results = await ft.FilePicker().pick_files(
                    dialog_title="Escolher modelo GGUF",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["gguf"],
                )
                if not results:
                    return
                selected = results[0]
                if not selected.path:
                    raise ValueError(
                        "Salve o GGUF em Downloads e tente importar novamente."
                    )
                job = asyncio.to_thread(
                    mobile.import_model, selected.path, update_progress
                )
            else:
                job = asyncio.to_thread(mobile.download, update_progress)
            task = asyncio.create_task(job)
            while not task.done():
                status.value = (
                    f"{'Importando' if import_file else 'Baixando'} modelo… "
                    f"{progress:.0%}"
                )
                page.update()
                await asyncio.sleep(0.3)
            add_model(await task)
            status.value = "Modelo pronto. Escreva sua primeira mensagem."
        except URLError:
            status.value = (
                "O download falhou. Confira a conexão e tente novamente."
            )
        except (ValueError, OSError) as error:
            status.value = str(error)
        except Exception:
            status.value = (
                "Não foi possível preparar o modelo. Tente novamente."
            )
        finally:
            busy = False
            check_button.disabled = setup_button.disabled = (
                import_button.disabled
            ) = False
            mode.disabled = local_settings.disabled = False
            refresh_setup()
            page.update()

    async def download_default(e):
        await install_model()

    async def import_gguf(e):
        await install_model(import_file=True)

    setup_button = ft.Button("Baixar modelo rápido", on_click=download_default)
    import_button = ft.Button(
        "Importar GGUF", on_click=import_gguf, visible=android
    )
    onboarding = ft.Column(
        [
            ft.Text("Seu primeiro chat offline", weight=ft.FontWeight.BOLD),
            ft.Text("Baixe o modelo rápido (491 MB) e converse offline."),
            setup_button,
        ],
        visible=False,
    )

    refresh_models = ft.Button("Listar modelos", on_click=discover_models)
    local_selection.on_select = local_selection_changed
    local_settings = ft.Row([local_selection, refresh_models], wrap=True)
    provider = ft.Dropdown(
        label="Provedor",
        value="openai",
        options=[
            ft.DropdownOption(key=key, text=entry[0])
            for key, entry in PROVIDERS.items()
        ],
    )
    api_url = ft.TextField(
        label="URL base HTTPS", value=PROVIDERS["openai"][1], read_only=True
    )
    api_model = ft.TextField(label="Nome do modelo na API")
    api_key = ft.TextField(
        label="Chave de API", password=True, can_reveal_password=True
    )
    ollama_settings = ft.Row([port, model_name], wrap=True, visible=False)
    external_settings = ft.Column(
        [
            provider,
            api_url,
            api_model,
            api_key,
            ft.Text(
                "As mensagens deste chat são enviadas ao provedor "
                "e podem gerar cobrança. A chave fica só nesta sessão."
            ),
        ],
        visible=False,
    )
    external_history = []

    def model_factory():
        if mode.value == "external":
            model = ExternalModel(
                api_url.value.strip(),
                api_model.value.strip(),
                api_key.value.strip(),
                provider.value,
            )
            return lambda: model
        if mode.value == "ollama":
            model = LocalModel(port.value, model_name.value.strip())
            return lambda: model
        selected = chosen_model()
        if mobile:
            return lambda: mobile.connect(selected)
        return (
            (lambda: windows_local_model(selected))
            if windows
            else lambda: LocalModel(8080, llama_model=selected or "local")
        )

    def connection_error(error, selected_mode):
        if isinstance(error, URLError) and isinstance(
            error.reason, ConnectionRefusedError
        ):
            if mobile and selected_mode == "local":
                return (
                    "O motor local parou. Tente enviar a mensagem novamente."
                )
            destination = "Ollama" if selected_mode == "ollama" else server
            return (
                f"Sem conexão local. Inicie o {destination} e tente novamente."
            )
        return (
            str(error)
            if isinstance(error, ValueError)
            else "Falha na conexão ou na resposta do modelo."
        )

    chat = ft.ListView(height=310, spacing=14, auto_scroll=True)
    prompt = ft.TextField(
        label="Peça algo ao agente",
        multiline=True,
        min_lines=1,
        max_lines=4,
        expand=True,
    )
    filename = ft.TextField(
        label="Arquivo na pasta privada", value="notas.txt"
    )
    editor = ft.TextField(
        label="Conteúdo UTF-8 (até 64 KB)",
        multiline=True,
        min_lines=4,
        max_lines=8,
    )
    listing = ft.Text("", selectable=True)
    proposal = ft.Text("", selectable=True)
    preview = ft.TextField(
        label="Conteúdo proposto (somente leitura)",
        multiline=True,
        read_only=True,
        min_lines=3,
        max_lines=8,
        visible=False,
    )
    approve = ft.Button("Aprovar gravação", visible=False)
    reject = ft.Button("Recusar", visible=False)

    def refresh_chat():
        messages = (
            external_history[-40:]
            if mode.value == "external"
            else history.recent()
        )
        chat.controls = [
            ft.Column([
                ft.Text(
                    {
                        "user": "Você",
                        "assistant": "Agente",
                        "system": "Registro",
                    }[m["role"]],
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(m["content"], selectable=True),
            ])
            for m in messages
        ]
        if not messages:
            chat.controls.append(
                ft.Text(
                    "Como posso ajudar?",
                    size=22,
                    weight=ft.FontWeight.W_500,
                )
            )

    def external_changed(e):
        external_history.clear()
        refresh_chat()
        page.update()

    def provider_changed(e):
        api_url.value = PROVIDERS[provider.value][1]
        api_url.read_only = provider.value != "custom"
        api_key.value = api_model.value = ""
        external_changed(e)

    def mode_changed(e):
        external = mode.value == "external"
        local_settings.visible = mode.value == "local"
        ollama_settings.visible = mode.value == "ollama"
        external_settings.visible = external
        refresh_setup()
        if not external:
            api_key.value = ""
            external_history.clear()
        show_pending(None)
        status.value = (
            "Preencha os dados da API."
            if external
            else "IA local selecionada."
        )
        refresh_chat()
        page.update()

    def activity_changed(e):
        work = activity.value == "work"
        history.set_preference("activity", activity.value)
        file_panel.visible = work
        prompt.label = (
            "Peça ao agente para trabalhar com arquivos"
            if work
            else "Escreva uma mensagem"
        )
        show_pending(None)
        status.value = "Work selecionado." if work else "Conversa selecionada."
        page.update()

    def refresh_files():
        listing.value = "\n".join(files.list()) or "Nenhum arquivo criado."

    def show_pending(value):
        nonlocal pending
        pending = value
        proposal.value = (
            (
                "Revise a gravação em "
                + value["path"]
                + (
                    " (substituir arquivo existente)"
                    if value["expected"] is not None
                    else " (novo arquivo)"
                )
            )
            if value
            else ""
        )
        preview.value = value["content"] if value else ""
        preview.visible = approve.visible = reject.visible = value is not None

    async def send(e):
        nonlocal busy
        text = (prompt.value or "").strip()
        if busy or not text:
            return
        if setup_required():
            status.value = "Prepare um modelo para começar a conversar."
            page.update()
            return
        if pending:
            status.value = (
                "Aprove ou recuse a proposta pendente antes de continuar."
            )
            page.update()
            return
        if len(text) > 3000:
            status.value = "Use até 3.000 caracteres por mensagem."
            page.update()
            return
        try:
            factory = model_factory()
        except ValueError as error:
            status.value = str(error)
            page.update()
            return
        busy = True
        selected_mode = mode.value
        external = selected_mode == "external"
        mode.disabled = activity.disabled = local_settings.disabled = (
            external_settings.disabled
        ) = ollama_settings.disabled = True
        allow_files = activity.value == "work" and not external
        send_button.disabled = check_button.disabled = (
            clear_button.disabled
        ) = save_button.disabled = True
        prompt.value = ""
        if external:
            external_history.append({"role": "user", "content": text})
        else:
            history.add("user", text)
        messages = external_history[-40:] if external else history.recent()
        refresh_chat()
        status.value = (
            "Aguardando resposta da API…"
            if external
            else "Iniciando ou consultando o modelo local…"
        )
        page.update()
        try:
            reply, value = await asyncio.to_thread(
                lambda: Agent(files, factory(), allow_files=allow_files).run(
                    messages
                )
            )
            if external:
                external_history.append({
                    "role": "assistant",
                    "content": reply,
                })
            else:
                history.add("assistant", reply)
            show_pending(value)
            status.value = (
                "Revise a proposta abaixo." if value else "Resposta recebida."
            )
        except Exception as error:
            status.value = connection_error(error, selected_mode)
        finally:
            busy = False
            mode.disabled = activity.disabled = local_settings.disabled = (
                external_settings.disabled
            ) = ollama_settings.disabled = False
            send_button.disabled = check_button.disabled = (
                clear_button.disabled
            ) = save_button.disabled = False
            refresh_setup()
            refresh_chat()
            page.update()

    async def check(e):
        nonlocal busy
        if busy:
            return
        busy = True
        selected_mode = mode.value
        mode.disabled = activity.disabled = local_settings.disabled = (
            external_settings.disabled
        ) = ollama_settings.disabled = True
        send_button.disabled = check_button.disabled = True
        status.value = "Testando a conexão…"
        page.update()
        try:
            factory = model_factory()
            await asyncio.to_thread(lambda: factory().health())
            status.value = (
                "API externa respondeu ao teste."
                if selected_mode == "external"
                else "Modelo local disponível."
            )
        except Exception as error:
            status.value = connection_error(error, selected_mode)
        finally:
            busy = False
            mode.disabled = activity.disabled = local_settings.disabled = (
                external_settings.disabled
            ) = ollama_settings.disabled = False
            send_button.disabled = check_button.disabled = False
            refresh_setup()
            page.update()

    def open_file(e):
        try:
            editor.value = files.read(filename.value)
            status.value = "Arquivo aberto."
        except (OSError, ValueError) as error:
            status.value = str(error)
        page.update()

    def propose_save(e):
        if busy or pending:
            status.value = "Aguarde a IA e resolva a proposta pendente."
        else:
            try:
                path = filename.value
                files.path(path)
                if len((editor.value or "").encode()) > 64_000:
                    raise ValueError("Limite de 64 KB por arquivo")
                show_pending({
                    "path": path,
                    "content": editor.value or "",
                    "expected": files.digest(path),
                })
                status.value = "Revise e aprove abaixo para salvar."
            except (OSError, ValueError) as error:
                status.value = str(error)
        page.update()

    def commit(e):
        if pending:
            try:
                files.write(
                    pending["path"], pending["content"], pending["expected"]
                )
                history.add(
                    "system",
                    f"Usuário aprovou a gravação de {pending['path']}.",
                )
                status.value = "Arquivo salvo."
                show_pending(None)
                refresh_files()
                refresh_chat()
            except (OSError, ValueError) as error:
                status.value = str(error)
        page.update()

    def cancel(e):
        if pending:
            history.add(
                "system", f"Usuário recusou a gravação de {pending['path']}."
            )
        show_pending(None)
        status.value = "Proposta recusada. Nenhum arquivo foi alterado."
        refresh_chat()
        page.update()

    def clear(e):
        if busy:
            return
        if mode.value == "external":
            external_history.clear()
        else:
            history.clear()
        show_pending(None)
        refresh_chat()
        status.value = "Histórico apagado; arquivos preservados."
        page.update()

    send_button = ft.Button("Enviar", on_click=send)
    check_button = ft.Button("Testar conexão", on_click=check)
    clear_button = ft.Button("Apagar histórico", on_click=clear)
    save_button = ft.Button("Revisar gravação", on_click=propose_save)
    approve.on_click = commit
    reject.on_click = cancel
    mode.on_select = mode_changed
    activity.on_select = activity_changed
    provider.on_select = provider_changed
    api_url.on_change = api_model.on_change = api_key.on_change = (
        external_changed
    )
    refresh_chat()
    refresh_files()
    refresh_setup()
    file_panel = ft.ExpansionTile(
        title=ft.Text("Arquivos privados"),
        visible=activity.value == "work",
        controls=[
            listing,
            filename,
            ft.Button("Abrir arquivo", on_click=open_file),
            editor,
            save_button,
            ft.Text(
                "Para criar um arquivo, digite o nome e conteúdo "
                "e revise a gravação."
            ),
        ],
    )
    prompt.label = (
        "Peça ao agente para trabalhar com arquivos"
        if activity.value == "work"
        else "Escreva uma mensagem"
    )
    page.add(
        ft.SafeArea(
            ft.ListView(
                controls=[
                    ft.Text("MyOllama", size=28, weight=ft.FontWeight.BOLD),
                    onboarding,
                    status,
                    chat,
                    ft.Row([prompt, send_button]),
                    file_panel,
                    proposal,
                    preview,
                    ft.Row([approve, reject], wrap=True),
                    ft.ExpansionTile(
                        title=ft.Text("Configurações avançadas"),
                        controls=[
                            ft.Row([activity, theme], wrap=True),
                            mode,
                            local_settings,
                            import_button,
                            ollama_settings,
                            external_settings,
                            check_button,
                            clear_button,
                        ],
                    ),
                ],
                expand=True,
                spacing=12,
            ),
            expand=True,
        )
    )


if __name__ == "__main__":
    ft.run(main)
