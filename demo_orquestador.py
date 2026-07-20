import os
import time
from dotenv import load_dotenv

# Importamos las funciones principales de nuestros dos motores
from bot_sii_auto import bot_sii_automatizado
from procesar_masivo import escanear_bandeja_entrada

load_dotenv()

# Usamos la misma ruta base que definiste para tu Drive
RUTA_RAIZ = os.getenv("DRIVE_RUTA_BASE", "./FacturasSII-Respaldo")

def abrir_explorador(ruta):
    """Abre el explorador de Windows en la ruta especificada."""
    try:
        # Nos aseguramos de que la ruta exista antes de intentar abrirla
        os.makedirs(ruta, exist_ok=True)
        # Comando nativo de Windows para abrir carpetas
        os.startfile(ruta)
        print(f"   📂 Explorador abierto en: {ruta}")
    except Exception as e:
        print(f"   ⚠️ No se pudo abrir el explorador automáticamente: {e}")

def iniciar_demo_enterprise():
    print("=========================================================")
    print(" 🚀 INICIANDO ORQUESTADOR ENTERPRISE (SII -> GOOGLE DRIVE) 🚀 ")
    print("=========================================================\n")
    time.sleep(1.5)
    
    # ---------------------------------------------------------
    # FASE 1: EXTRACCIÓN (BOT SII)
    # ---------------------------------------------------------
    print("▶ FASE 1: Activando bot de intercepción en portal SII...")
    print("---------------------------------------------------------")
    try:
        bot_sii_automatizado()
    except Exception as e:
        print(f"❌ Error en la Fase 1: {e}")
        return # Si falla la extracción, detenemos el orquestador
        
    print("\n▶ FASE 1 COMPLETADA: Archivo XML descargado en la bandeja.")
    time.sleep(2)
    
    # ---------------------------------------------------------
    # INTERMEDIO: SHOWTIME (ABRIR EXPLORADOR)
    # ---------------------------------------------------------
    print("\n▶ Preparando entorno visual para la demostración...")
    abrir_explorador(RUTA_RAIZ)
    
    # Pequeña pausa dramática para que acomodes la ventana del explorador
    # y se vea la carpeta vacía antes de que empiece el procesamiento
    print("   ⏳ Esperando 4 segundos para iniciar el procesamiento visual...")
    time.sleep(4)

    # ---------------------------------------------------------
    # FASE 2: PROCESAMIENTO Y ENRUTAMIENTO (MOTOR BATCH)
    # ---------------------------------------------------------
    print("\n▶ FASE 2: Iniciando motor de renderizado y enrutamiento...")
    print("---------------------------------------------------------")
    try:
        # Llamamos a la nueva función que lee la bandeja y organiza todo
        escanear_bandeja_entrada()
    except Exception as e:
        print(f"❌ Error en la Fase 2: {e}")
        
    print("\n=========================================================")
    print("✅ FLUJO TOTAL COMPLETADO DE PUNTA A PUNTA.")
    print("=========================================================")

if __name__ == "__main__":
    iniciar_demo_enterprise()