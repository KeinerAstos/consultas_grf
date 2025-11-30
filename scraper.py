# scraper.py
import os
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
import traceback
from queue import Queue

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def ejecutar_scraping(tipo, excel_path, username, password, queue: Queue, headless=True):
    """
    Ejecuta el scraping y comunica estado mediante 'queue' (queue.put(dict))
    Mensajes en la queue: dict con keys: type, message, progress (opcional), done (opcional), filepath (opcional)
    tipo: "NACIONALES" o "BOGOTA"
    excel_path: ruta absoluta al excel seleccionado
    username/password: credenciales para el sitio
    queue: instancia de queue.Queue para enviar mensajes al UI
    headless: True/False
    """
    try:
        queue.put({"type": "info", "message": "Preparando entorno..."})
        chrome_options = webdriver.ChromeOptions()
        if headless:
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")

        # Iniciar driver
        queue.put({"type": "info", "message": "Iniciando navegador (Chrome)... Esto puede tardar unos segundos."})
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
        wait = WebDriverWait(driver, 30)

        # Navegar a la página
        driver.get("https://grf.claro.com.co:8202/GIT-web/")
        queue.put({"type": "info", "message": "Página abierta. Realizando login..."})

        # Login
        try:
            driver.find_element(By.NAME, "j_idt41").clear()
            driver.find_element(By.NAME, "j_idt41").send_keys(username)
            driver.find_element(By.NAME, "j_idt43").clear()
            driver.find_element(By.NAME, "j_idt43").send_keys(password)
            btn_login = wait.until(EC.element_to_be_clickable((By.NAME, "j_idt47")))
            btn_login.click()
            queue.put({"type": "info", "message": "Login enviado. Navegando al módulo de inventario..."})
        except Exception as e:
            queue.put({"type": "error", "message": f"Error en login: {str(e)}"})
            driver.quit()
            return

        # Navegación al módulo (igual que tu script)
        try:
            menu_icon = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "i.fa.fa-th-large")))
            menu_icon.click()
            inventarios_link = wait.until(EC.element_to_be_clickable((By.ID, "irVistaInventarioMenu")))
            inventarios_link.click()
            btn_consul = wait.until(EC.element_to_be_clickable((By.ID, "irVistaConsultaInventario")))
            btn_consul.click()
            queue.put({"type": "info", "message": "Ubicado en Consultar Inventario."})
        except Exception as e:
            queue.put({"type": "error", "message": f"Error navegando a inventario: {str(e)}"})
            driver.quit()
            return

        # Cargar excel
        queue.put({"type": "info", "message": f"Cargando Excel: {excel_path}"})
        doc_envios = pd.read_excel(excel_path, sheet_name='Hoja1')
        if tipo.upper() == "NACIONALES":
            lista_seriales = (
                doc_envios["NºSerieFab"]
                .astype(str)
                .str.replace(r"[\s-]+", "", regex=True)
                .tolist()
            )
            lista_sap = doc_envios["Material"].tolist()
            lista_desc = doc_envios["Texto breve de material"].tolist()
            lista_ciudad = doc_envios["Destino"].tolist()
        else:
            lista_seriales = (
                doc_envios["Serial"]
                .astype(str)
                .str.replace(r"[\s-]+", "", regex=True)
                .tolist()
            )
            lista_sap = doc_envios["Codigo material"].tolist()
            lista_desc = doc_envios["Descripción SAP"].tolist()
            lista_ciudad = doc_envios["Departamento"].tolist()

        resultados = []
        total = len(lista_seriales)
        queue.put({"type": "info", "message": f"Total seriales a procesar: {total}", "progress": 0})

        for idx, serial_number in enumerate(lista_seriales):
            current_index = idx + 1
            queue.put({"type": "progress", "message": f"Procesando {current_index}/{total}: {serial_number}", "progress": int(current_index*100/total)})
            if not serial_number or serial_number.strip() == "":
                resultados.append({
                    "SERIAL_BUSCADO": "VACÍO",
                    "SAP": lista_sap[idx] if idx < len(lista_sap) else "",
                    "DESCRIPCIÓN": lista_desc[idx] if idx < len(lista_desc) else "",
                    "CIUDAD": lista_ciudad[idx] if idx < len(lista_ciudad) else "",
                    "ESTADO": "VACÍO",
                    "BODEGA_GRF": "N/A"
                })
                continue

            success = False
            for intento in range(2):
                try:
                    campo_serial = wait.until(EC.presence_of_element_located((By.ID, "idSerialBuscar")))
                    campo_serial.clear()
                    campo_serial.send_keys(serial_number)
                    buscar_link = wait.until(EC.element_to_be_clickable((By.ID, "btnInventarioBuscar")))
                    buscar_link.click()

                    WebDriverWait(driver, 30).until(
                        EC.any_of(
                            EC.presence_of_element_located((By.XPATH, "//td[contains(text(),'No hay resultados en la Base de Datos')]")),
                            EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaInventarioTecnicoSerial')]"))
                        )
                    )

                    # Si no hay resultados
                    try:
                        driver.find_element(By.XPATH, "//td[contains(text(),'No hay resultados en la Base de Datos')]")
                        resultados.append({
                            "SERIAL_BUSCADO": serial_number,
                            "SAP": lista_sap[idx] if idx < len(lista_sap) else "",
                            "DESCRIPCIÓN": lista_desc[idx] if idx < len(lista_desc) else "",
                            "CIUDAD": lista_ciudad[idx] if idx < len(lista_ciudad) else "",
                            "ESTADO": "NO_ENCONTRADO",
                            "BODEGA_GRF": "N/A"
                        })
                        success = True
                    except:
                        try:
                            fecha_actualizacion = wait.until(
                                EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaFechaActualiza')]"))
                            ).get_attribute("textContent").strip()

                            serial_found = wait.until(
                                EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaInventarioTecnicoSerial')]"))
                            ).get_attribute("textContent").strip()

                            bodega_found = wait.until(
                                EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaInventarioBodega')]"))
                            ).get_attribute("textContent").strip()

                            resultados.append({
                                "SERIAL_BUSCADO": serial_number,
                                "SAP": lista_sap[idx] if idx < len(lista_sap) else "",
                                "DESCRIPCIÓN": lista_desc[idx] if idx < len(lista_desc) else "",
                                "CIUDAD": lista_ciudad[idx] if idx < len(lista_ciudad) else "",
                                "ESTADO": "OK",
                                "BODEGA_GRF": bodega_found
                            })
                            success = True
                        except (TimeoutException, StaleElementReferenceException):
                            resultados.append({
                                "SERIAL_BUSCADO": serial_number,
                                "SAP": lista_sap[idx] if idx < len(lista_sap) else "",
                                "DESCRIPCIÓN": lista_desc[idx] if idx < len(lista_desc) else "",
                                "CIUDAD": lista_ciudad[idx] if idx < len(lista_ciudad) else "",
                                "ESTADO": "ERROR_DATOS",
                                "BODEGA_GRF": "N/A"
                            })
                            success = True

                    break  # salir intento
                except (StaleElementReferenceException, TimeoutException) as e:
                    if intento == 0:
                        time.sleep(2)
                        continue
                    else:
                        resultados.append({
                            "SERIAL_BUSCADO": serial_number,
                            "SAP": lista_sap[idx] if idx < len(lista_sap) else "",
                            "DESCRIPCIÓN": lista_desc[idx] if idx < len(lista_desc) else "",
                            "CIUDAD": lista_ciudad[idx] if idx < len(lista_ciudad) else "",
                            "ESTADO": "ERROR",
                            "BODEGA_GRF": "N/A"
                        })
                        success = True
                        break

            # pequeña pausa para evitar bloquear el servidor en algunos casos
            time.sleep(0.2)

        # cerrar driver
        driver.quit()

        # Guardar resultados
        resultado_dir = os.path.join(BASE_DIR, "RESULTADO")
        os.makedirs(resultado_dir, exist_ok=True)
        output_path = os.path.join(resultado_dir, "resultado.xlsx")
        df_resultados = pd.DataFrame(resultados)
        df_resultados.to_excel(output_path, index=False)

        queue.put({"type": "done", "message": "Proceso completado.", "filepath": output_path, "progress": 100})

    except Exception as e:
        tb = traceback.format_exc()
        queue.put({"type": "error", "message": f"Excepción: {str(e)}", "trace": tb})
