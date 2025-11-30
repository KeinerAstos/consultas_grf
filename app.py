# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.service import Service
# from webdriver_manager.chrome import ChromeDriverManager
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
# import pandas as pd
# import time
# import os

# print("Abriendo página...")
# from selenium.webdriver.chrome.options import Options

# chrome_options = Options()
# chrome_options.add_argument("--headless")  # Sin interfaz gráfica
# chrome_options.add_argument("--no-sandbox")
# chrome_options.add_argument("--disable-dev-shm-usage")
# chrome_options.add_argument("--disable-gpu")
# chrome_options.add_argument("--window-size=1920,1080")

# driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

# driver.get("https://grf.claro.com.co:8202/GIT-web/")

# # Login y navegación inicial
# print("Ingresando usuario...")
# driver.find_element(By.NAME, "j_idt41").send_keys("46250702")
# print("Ingresando contraseña...")
# driver.find_element(By.NAME, "j_idt43").send_keys("Marzo026**")

# wait = WebDriverWait(driver, 30)

# print("Dando click en login...")
# btn_login = wait.until(EC.element_to_be_clickable((By.NAME, "j_idt47")))
# btn_login.click()

# print("Dando click en inventario...")
# menu_icon = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "i.fa.fa-th-large")))
# menu_icon.click()

# print("Dando click en inventario...")
# inventarios_link = wait.until(EC.element_to_be_clickable((By.ID, "irVistaInventarioMenu")))
# inventarios_link.click()

# print("Dando click en consultar inventario...")
# btn_consul = wait.until(EC.element_to_be_clickable((By.ID, "irVistaConsultaInventario")))
# btn_consul.click()

# # Leer seriales desde Excel
# df = pd.read_excel("INGRESO/hoja.xlsx")
# lista_seriales = df["SERIAL"].dropna().astype(str).tolist()

# # Guardar resultados
# resultados = []

# for serial_number in lista_seriales:
#     print("\n--- Procesando serial:", serial_number)

#     for intento in range(2):  # Máximo 2 intentos
#         try:
#             # Campo de búsqueda
#             campo_serial = wait.until(EC.presence_of_element_located((By.ID, "idSerialBuscar")))
#             campo_serial.clear()
#             campo_serial.send_keys(serial_number)

#             # Click en buscar
#             buscar_link = wait.until(EC.element_to_be_clickable((By.ID, "btnInventarioBuscar")))
#             buscar_link.click()

#             # Esperar a que cargue tabla o mensaje
#             WebDriverWait(driver, 30).until(
#                 EC.any_of(
#                     EC.presence_of_element_located((By.XPATH, "//td[contains(text(),'No hay resultados en la Base de Datos')]")),
#                     EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaInventarioTecnicoSerial')]"))
#                 )
#             )

#             # Verificar si aparece "No hay resultados"
#             try:
#                 driver.find_element(By.XPATH, "//td[contains(text(),'No hay resultados en la Base de Datos')]")
#                 print(f"❌ No hay datos para el serial {serial_number}.")
#                 resultados.append({
#                     "SERIAL_BUSCADO": serial_number,
#                     "SERIAL_ENCONTRADO": "",
#                     "FECHA_ACTUALIZACION": "",
#                     "ESTADO": "NO_ENCONTRADO"
#                 })
#             except:
#                 # Si no aparece el mensaje, hay datos
#                 try:
#                     fecha_span = wait.until(
#                         EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaFechaActualiza')]"))
#                     )
#                     fecha_actualizacion = fecha_span.get_attribute("textContent").strip()

#                     serial_span = wait.until(
#                         EC.presence_of_element_located((By.XPATH, "//span[contains(@id,'tablaInventarioTecnicoSerial')]"))
#                     )
#                     serial_found = serial_span.get_attribute("textContent").strip()

#                     print(f"✅ La fecha de actualización para el serial {serial_found} es: {fecha_actualizacion}")

#                     resultados.append({
#                         "SERIAL_BUSCADO": serial_number,
#                         "SERIAL_ENCONTRADO": serial_found,
#                         "FECHA_ACTUALIZACION": fecha_actualizacion,
#                         "ESTADO": "OK"
#                     })
#                 except (TimeoutException, StaleElementReferenceException):
#                     print(f"⚠️ No se encontraron datos de actualización para {serial_number}.")
#                     resultados.append({
#                         "SERIAL_BUSCADO": serial_number,
#                         "SERIAL_ENCONTRADO": "",
#                         "FECHA_ACTUALIZACION": "",
#                         "ESTADO": "ERROR_DATOS"
#                     })

#             break  # si llegó aquí, salir del bucle de reintentos

#         except (StaleElementReferenceException, TimeoutException) as e:
#             if intento == 0:
#                 print(f"🔄 Reintentando serial {serial_number} por fallo: {type(e).__name__}")
#                 time.sleep(2)
#                 continue
#             else:
#                 print(f"❌ Fallo al procesar {serial_number}: {type(e).__name__} - {str(e)}")
#                 resultados.append({
#                     "SERIAL_BUSCADO": serial_number,
#                     "SERIAL_ENCONTRADO": "",
#                     "FECHA_ACTUALIZACION": "",
#                     "ESTADO": "ERROR"
#                 })

# # Exportar resultados a Excel
# output_path = "/app/RESULTADO/resultado.xlsx"
# df_resultados = pd.DataFrame(resultados)
# os.makedirs("/app/RESULTADO", exist_ok=True)
# df_resultados.to_excel(output_path, index=False)
# print(f"\n✅ Listo. Resultados guardados en '{output_path}'.")

# driver.quit()
