import os
import random
import string
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()

# =========================================================
# CONFIGURACIÓN GENERAL
# =========================================================
RUT = os.getenv("SII_RUT")
CLAVE = os.getenv("SII_CLAVE")
RUTA_DRIVE = os.getenv("BANDEJA_ENTRADA", "./Bandeja_Entrada_SII")
RUT_EMPRESA = os.getenv("RUT_EMPRESA", "")

ORIGEN_DOC = "RCP" 
FECHA_INICIO = "2025-09-01"
FECHA_FIN = "2025-09-30"

# =========================================================
# FUNCIONES DE "HUMANIZACIÓN EXTREMA" (ANTI-WAF)
# =========================================================
def pausa_humana(page, min_segundos=2, max_segundos=4):
    milisegundos = random.uniform(min_segundos, max_segundos) * 1000
    page.wait_for_timeout(milisegundos)

def pausa_humana_larga(page, min_segundos=6, max_segundos=10):
    milisegundos = random.uniform(min_segundos, max_segundos) * 1000
    page.wait_for_timeout(milisegundos)

def simular_comportamiento_erratico(page):
    print("   🖱️ [Modo Humano] Leyendo pantalla (moviendo mouse y haciendo scroll)...")
    for _ in range(random.randint(1, 3)):
        x = random.randint(100, 800)
        y = random.randint(100, 500)
        page.mouse.move(x, y, steps=random.randint(10, 25))
        desplazamiento = random.choice([-200, -100, 100, 200])
        page.mouse.wheel(0, desplazamiento)
        page.wait_for_timeout(random.randint(500, 1500))

def tipeo_humano_erratico(page, selector, texto, es_fecha=False):
    caja = page.locator(selector)
    
    # HACK PARA FECHAS: Burlamos la máscara regional del navegador inyectando el valor directo
    if es_fecha:
        caja.evaluate(f"el => el.value = '{texto}'")
        # Disparamos un evento para que la web del SII registre el cambio
        caja.evaluate("el => el.dispatchEvent(new Event('change', { bubbles: true }))")
        page.wait_for_timeout(random.randint(1000, 2000)) # Simulamos el tiempo que tomó escribirlo
        return
        
    # TIPEO NORMAL CON ERRORES PARA TEXTO
    caja.focus()
    caja.clear()
    for char in texto:
        if random.random() < 0.15:
            letra_erronea = random.choice(string.ascii_lowercase)
            print(f"   ⌨️ [Modo Humano] Ups! Error de tipeo ('{letra_erronea}'), corrigiendo...")
            page.keyboard.type(letra_erronea, delay=random.randint(200, 500))
            page.wait_for_timeout(random.randint(400, 800)) 
            page.keyboard.press("Backspace")
            page.wait_for_timeout(random.randint(300, 600))
            
        retraso = random.randint(300, 600)
        page.keyboard.type(char, delay=retraso)
        page.wait_for_timeout(random.randint(50, 150))

def asegurar_renderizado(page, selector_clave, max_intentos=2):
    for intento in range(max_intentos):
        try:
            page.locator(selector_clave).first.wait_for(state="attached", timeout=8000)
            return True
        except:
            print(f"   ⚠️ SII inestable. Presionando F5... (Intento {intento + 1}/{max_intentos})")
            page.reload()
            page.wait_for_load_state("domcontentloaded")
            pausa_humana(page, 6, 10)
    raise Exception(f"Fallo crítico: No se encontró el elemento {selector_clave}")

# =========================================================
# RUTINA PRINCIPAL DEL BOT
# =========================================================
def bot_sii_automatizado():
    print("=========================================================")
    print(" 🤖 INICIANDO BOT DE EXTRACCIÓN SII (MODO HUMANO AVANZADO) 🤖 ")
    print("=========================================================\n")
    
    if not os.path.exists(RUTA_DRIVE):
        os.makedirs(RUTA_DRIVE, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            user_data_dir="perfil_bot_sii",
            headless=False,
            accept_downloads=True, 
            slow_mo=50 
        )
        page = browser.new_page()

        try:
            print("1. Navegando al portal de autenticación del SII...")
            page.goto("https://misiir.sii.cl/cgi_misii/siihome.cgi")
            page.wait_for_load_state("domcontentloaded")

            # =========================================================
            # LOGIN 
            # =========================================================
            caja_rut = page.locator("#rutcntr")
            try:
                caja_rut.wait_for(state="visible", timeout=8000)
                necesita_login = True
            except:
                necesita_login = False

            if necesita_login:
                print("   ⏳ Esperando 15 segundos antes de actuar (Simulación humana)...")
                page.wait_for_timeout(15000)
                simular_comportamiento_erratico(page)

                print("   - Inyectando credenciales con tipeo lento y torpe...")
                tipeo_humano_erratico(page, "#rutcntr", RUT)
                pausa_humana(page, 6, 10)
                tipeo_humano_erratico(page, "#clave", CLAVE)
                pausa_humana(page, 6, 10)

                print("   - Presionando 'Ingresar'...")
                page.locator("#bt_ingresar").click()
                page.wait_for_load_state("networkidle")
                pausa_humana_larga(page) 
            else:
                print("   - Sesión activa detectada. Saltando login.")

            # =========================================================
            # NAVEGACIÓN A LA BOVEDA CON SISTEMA DE AUTO-RECUPERACIÓN
            # =========================================================
            ruta_completada = False
            
            for intento_ruta in range(3):
                try:
                    if intento_ruta > 0:
                        print(f"\n   🔄 [Auto-Recuperación] Volviendo al inicio (Intento {intento_ruta + 1}/3)...")
                        page.goto("https://misiir.sii.cl/cgi_misii/siihome.cgi")
                        page.wait_for_load_state("domcontentloaded")
                        pausa_humana_larga(page)

                    asegurar_renderizado(page, "#main-menu")
                    simular_comportamiento_erratico(page)

                    print("\n2. Navegando a: Historial de DTE...")
                    page.locator("#main-menu").get_by_text("Servicios online", exact=False).first.click()
                    page.wait_for_load_state("domcontentloaded")
                    pausa_humana(page, 6, 10)
                    
                    asegurar_renderizado(page, "#linkpadre_1039")
                    page.locator("#linkpadre_1039").click()
                    page.wait_for_load_state("domcontentloaded")
                    pausa_humana(page, 6, 10)
                    
                    print("   - Ingresando a 'Sistema de facturación gratuito del SII'...")
                    page.locator('.contenido').get_by_text("Sistema de facturación gratuito del SII", exact=True).first.click()
                    page.wait_for_load_state("domcontentloaded")
                    pausa_humana_larga(page) 
                    simular_comportamiento_erratico(page)
                    
                    print("   - Desplegando panel de 'Historial de DTE y respuesta a documentos recibidos'...")
                    asegurar_renderizado(page, 'a[href="#collapseTwo"]')
                    page.locator('a[href="#collapseTwo"]').first.click()
                    pausa_humana(page, 6, 10) 
                    
                    print("   - Seleccionando 'Ver documentos recibidos'...")
                    page.locator('#collapseTwo').get_by_text("Ver documentos recibidos", exact=False).first.click()
                    page.wait_for_load_state("networkidle")
                    pausa_humana_larga(page)
                    
                    ruta_completada = True
                    break 

                except Exception as e:
                    print(f"   ⚠️ Error en la ruta: {e}")
                    continue 

            if not ruta_completada:
                raise Exception("El bot no pudo alcanzar la pantalla de selección de empresa.")

            # =========================================================
            # SELECCIÓN DE EMPRESA
            # =========================================================
            print("\n2.5. Seleccionando la empresa a consultar...")
            asegurar_renderizado(page, 'select[name="RUT_EMP"]')
            simular_comportamiento_erratico(page)
            
            print(f"   - Seleccionando RUT de la empresa: {RUT_EMPRESA}...")
            select_empresa = page.locator('select[name="RUT_EMP"]')
            select_empresa.click()
            pausa_humana(page, 6, 10)
            select_empresa.select_option(value=RUT_EMPRESA)
            pausa_humana(page, 6, 10)
            
            print("   - Presionando 'Enviar' para confirmar empresa...")
            page.locator('button[type="submit"]').get_by_text("Enviar", exact=True).first.click()
            page.wait_for_load_state("networkidle")
            pausa_humana_larga(page)

            # =========================================================
            # PANTALLA DE ADMINISTRACIÓN DE DOCUMENTOS RECIBIDOS
            # =========================================================
            asegurar_renderizado(page, '#tablaDatos_wrapper')
            simular_comportamiento_erratico(page)

            print("\n3. Configurando filtros de búsqueda...")
            
            # Verificamos si la caja de fecha ya está visible. Si no, abrimos el acordeón.
            caja_fecha = page.locator('input[name="FEC_DESDE"]')
            if not caja_fecha.is_visible():
                print("   - Desplegando menú 'SELECCIÓN DE DOCUMENTOS'...")
                page.locator('a[aria-controls="collapseFiltro"]').first.click()
                pausa_humana(page, 6, 10)
            
            caja_fecha.wait_for(state="visible", timeout=10000)

            print(f"   - Ingresando rango: {FECHA_INICIO} a {FECHA_FIN}")
            tipeo_humano_erratico(page, 'input[name="FEC_DESDE"]', FECHA_INICIO, es_fecha=True)
            tipeo_humano_erratico(page, 'input[name="FEC_HASTA"]', FECHA_FIN, es_fecha=True)
            pausa_humana(page, 6, 10)

            print("   - Solicitando 'Buscar Documentos' al servidor...")
            page.locator('input[name="BTN_SUBMIT"]').click()
            
            page.wait_for_load_state("networkidle")
            pausa_humana_larga(page) 
            simular_comportamiento_erratico(page)

            # =========================================================
            # DESCARGA DEL ARCHIVO RESPALDO (XML)
            # =========================================================
            print("\n4. ¡Resultados en pantalla! Iniciando intercepción de descarga...")
            btn_archivo_respaldo = page.locator('input[name="Button_xml"]')
            
            with page.expect_download() as download_info:
                btn_archivo_respaldo.click()
                print("   - Empaquetando XML desde la Bóveda del SII...")
                
            descarga = download_info.value
            nombre_original = descarga.suggested_filename
            ruta_final = os.path.join(RUTA_DRIVE, nombre_original)
            
            print(f"   - Guardando en Google Drive Desktop: {nombre_original}")
            descarga.save_as(ruta_final)
            
            print(f"\n✅ ¡EXTRACCIÓN EXITOSA! El archivo masivo está en: {RUTA_DRIVE}")
            pausa_humana_larga(page)

        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"\n❌ ERROR DURANTE LA EJECUCIÓN: {e}")
        
        finally:
            print("Cerrando sesión del navegador de forma segura...")
            browser.close()

if __name__ == "__main__":
    bot_sii_automatizado()