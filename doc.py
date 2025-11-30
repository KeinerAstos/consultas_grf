import flet as ft
import threading
from queue import Queue, Empty
import os
import asyncio
from scraper import ejecutar_scraping, BASE_DIR

RESULT_DIR = os.path.join(BASE_DIR, "RESULTADO")
os.makedirs(RESULT_DIR, exist_ok=True)

def main(page: ft.Page):
    page.title = "Scraper GRF - Keiner"
    page.window_width = 900
    page.window_height = 700

    q = Queue()

    # =========================
    #   UI
    # =========================
    tipo_dropdown = ft.Dropdown(
        width=240,
        label="Seleccione tipo",
        value="NACIONALES",
        options=[
            ft.dropdown.Option("NACIONALES"),
            ft.dropdown.Option("BOGOTA")
        ]
    )

    file_path_text = ft.Text(value="", selectable=True)

    def pick_file(e):
        file_picker = ft.FilePicker(on_result=file_picker_result)
        page.overlay.append(file_picker)
        file_picker.pick_files(allow_multiple=False)
        page.update()

    def file_picker_result(ev: ft.FilePickerResultEvent):
        if ev.files:
            file_path_text.value = ev.files[0].path
        page.update()

    usuario_input = ft.TextField(label="Usuario", width=300)
    password_input = ft.TextField(
        label="Contraseña",
        password=True,
        can_reveal_password=True,
        width=300,
    )

    log_view = ft.ListView(expand=True, spacing=5, auto_scroll=True)
    progress = ft.ProgressBar(width=600, height=20)
    status_text = ft.Text("Estado: esperando", size=12)

    worker_thread = None

    def append_log(msg):
        log_view.controls.append(ft.Text(msg))
        page.update()

    # =========================
    #   INICIAR SCRAPER
    # =========================
    def start_scraping(e):
        nonlocal worker_thread

        if worker_thread and worker_thread.is_alive():
            page.snack_bar = ft.SnackBar(ft.Text("Ya hay un proceso en ejecución."))
            page.snack_bar.open = True
            page.update()
            return

        excel_path = file_path_text.value
        if not excel_path or not os.path.exists(excel_path):
            page.snack_bar = ft.SnackBar(ft.Text("Selecciona un archivo Excel válido en INGRESO/."))
            page.snack_bar.open = True
            page.update()
            return

        tipo = tipo_dropdown.value
        usuario = usuario_input.value.strip()
        pwd = password_input.value.strip()

        if not usuario or not pwd:
            page.snack_bar = ft.SnackBar(ft.Text("Ingresa usuario y contraseña."))
            page.snack_bar.open = True
            page.update()
            return

        log_view.controls.clear()
        progress.value = 0
        status_text.value = "Estado: iniciando..."
        page.update()

        def worker():
            ejecutar_scraping(tipo, excel_path, usuario, pwd, q, headless=True)

        worker_thread = threading.Thread(target=worker, daemon=True)
        worker_thread.start()

        status_text.value = "Estado: ejecutando..."
        page.update()

    # =========================
    #   ABRIR CARPETA RESULTADO
    # =========================
    def open_result_folder(e):
        import subprocess
        if os.path.exists(RESULT_DIR):
            subprocess.Popen(f'explorer "{RESULT_DIR}"')
        else:
            page.snack_bar = ft.SnackBar(ft.Text("No existe la carpeta RESULTADO aún."))
            page.snack_bar.open = True
            page.update()

    # =========================
    #   LISTENER ASÍNCRONO
    # =========================
    async def queue_listener():
        while True:
            try:
                msg = q.get_nowait()
                typ = msg.get("type")

                if typ == "info":
                    append_log("[INFO] " + msg.get("message", ""))

                elif typ == "progress":
                    append_log(msg.get("message", ""))
                    p = msg.get("progress")
                    if p is not None:
                        progress.value = p / 100.0

                elif typ == "error":
                    append_log("[ERROR] " + msg.get("message", ""))
                    if "trace" in msg:
                        append_log(msg["trace"])
                    status_text.value = "Estado: error"

                elif typ == "done":
                    append_log("[DONE] " + msg.get("message", ""))
                    fpath = msg.get("filepath")
                    if fpath:
                        append_log("Archivo generado: " + fpath)
                    progress.value = 1.0
                    status_text.value = "Estado: finalizado"

                page.update()

            except Empty:
                pass

            await asyncio.sleep(0.3)

    page.run_task(queue_listener)

    # =========================
    #   LAYOUT
    # =========================

    menu = ft.Column(
        [
            ft.Text("Scraper GRF", weight="bold", size=18),
            ft.Divider(),
            ft.ElevatedButton("Seleccionar archivo Excel", on_click=pick_file),
            ft.Text("Archivo:", size=12),
            file_path_text,
            ft.Divider(),
            ft.Text("Opciones", weight="bold"),
            tipo_dropdown,
            usuario_input,
            password_input,
            ft.Row([
                ft.ElevatedButton("Iniciar Consulta GRF", on_click=start_scraping),
                ft.ElevatedButton("Abrir RESULTADO", on_click=open_result_folder)
            ]),
            ft.Divider(),
            status_text
        ],
        width=280,
        spacing=8,
    )

    content = ft.Column(
        [
            ft.Text("Registro de actividad", weight="bold"),
            progress,
            log_view
        ],
        expand=True,
        spacing=10
    )

    page.add(ft.Row([menu, content], expand=True))
    page.update()

ft.app(target=main)
