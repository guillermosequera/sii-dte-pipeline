import os
import io
import base64
import xmltodict
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML, CSS
from pdf417gen import encode, render_image
from num2words import num2words 

# =========================================================
# ESCUDO ANTIBLOQUEOS (OBJETO INTELIGENTE)
# =========================================================
class SafeMissing(str):
    def __round__(self, ndigits=None): return 0
    def __float__(self): return 0.0
    def __int__(self): return 0
    def __getattr__(self, name): 
        if name.startswith('__'): raise AttributeError(name)
        return self 
    def __bool__(self): return False

class DictObj:
    def __init__(self, in_dict:dict):
        for key, val in in_dict.items():
            key = key.replace('@', '').replace('#', '')
            if isinstance(val, (list, tuple)):
               setattr(self, key, [DictObj(x) if isinstance(x, dict) else x for x in val])
            elif isinstance(val, dict):
               setattr(self, key, DictObj(val))
            else:
               try:
                   if isinstance(val, str):
                       clean_val = val.replace(',', '.').strip()
                       if clean_val == '': val = 0
                       else:
                           val_num = float(clean_val)
                           val = int(val_num) if val_num.is_integer() else val_num
               except (ValueError, TypeError):
                   pass
               setattr(self, key, val)

    def __getattr__(self, name):
        if name.startswith('__'): raise AttributeError(name)
        return SafeMissing('')

# =========================================================
# FILTRO PERSONALIZADO PARA PESOS CHILENOS
# =========================================================
def formato_clp(valor):
    try:
        if not valor or str(valor).strip() == '': return "$0"
        numero = int(float(str(valor).replace(',', '.')))
        return f"${numero:,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(valor)

def procesar_xml_a_pdf(ruta_xml_entrada, carpeta_salida="Pdfs_Generados"):
    try:
        with open(ruta_xml_entrada, 'r', encoding='ISO-8859-1') as file:
            xml_data = file.read()
            dte_dict = xmltodict.parse(xml_data)

        nodo_dte = dte_dict.get('DTE', dte_dict)
        documento = nodo_dte.get('Documento', {})
        encabezado = documento.get('Encabezado', {})
        ted_string = documento.get('TED', '')
        
        # =========================================================
        # REGLA DE NEGOCIO: Nombre dinámico del archivo
        # =========================================================
        tipo_dte = encabezado.get('IdDoc', {}).get('TipoDTE', '00')
        folio = encabezado.get('IdDoc', {}).get('Folio', '0')
        rut_emisor = encabezado.get('Emisor', {}).get('RUTEmisor', 'SRUT')
        
        # Limpiamos caracteres raros por si acaso
        rut_emisor = rut_emisor.replace('.', '')
        nombre_archivo = f"{tipo_dte}_{rut_emisor}_{folio}.pdf"
        
        os.makedirs(carpeta_salida, exist_ok=True)
        ruta_pdf_salida = os.path.join(carpeta_salida, nombre_archivo)
        # =========================================================

        super_dict = {
            'tipo_dte_palabras': "Factura Electrónica" if str(tipo_dte) == "33" else f"Documento Tipo {tipo_dte}",
            'numero_factura': folio,
            
            # Datos del Emisor
            'razon_social': encabezado.get('Emisor', {}).get('RznSoc', ''),
            'giro_proveedor': encabezado.get('Emisor', {}).get('GiroEmis', ''),
            'direccion_proveedor': encabezado.get('Emisor', {}).get('DirOrigen', ''),
            'comuna_proveedor': encabezado.get('Emisor', {}).get('CmnaOrigen', ''),
            'ciudad_proveedor': encabezado.get('Emisor', {}).get('CiudadOrigen', ''),
            'rut_proveedor': rut_emisor,
            
            # Datos del Receptor
            'receptor_razon_social': encabezado.get('Receptor', {}).get('RznSocRecep', ''),
            'receptor_ciudad': encabezado.get('Receptor', {}).get('CiudadRecep', ''),
            'receptor_giro': encabezado.get('Receptor', {}).get('GiroRecep', ''),
            'receptor_comuna': encabezado.get('Receptor', {}).get('CmnaRecep', ''),
            'receptor_rut': encabezado.get('Receptor', {}).get('RUTRecep', ''),
            'receptor_direccion': encabezado.get('Receptor', {}).get('DirRecep', ''),
            
            # Otros Datos
            'forma_pago_palabras': "Crédito" if str(encabezado.get('IdDoc', {}).get('FmaPago')) == "2" else "Contado",
            'fecha_vencimiento': encabezado.get('IdDoc', {}).get('FchVenc', ''),
            
            # Totales
            'monto_neto': encabezado.get('Totales', {}).get('MntNeto', 0),
            'monto_exento': encabezado.get('Totales', {}).get('MntExe', 0),
            'monto_iva': encabezado.get('Totales', {}).get('IVA', 0),
            'monto_total': encabezado.get('Totales', {}).get('MntTotal', 0)
        }
        
        # Mapeamos los Productos (Items)
        detalle = documento.get('Detalle', [])
        lista_items = [detalle] if isinstance(detalle, dict) else detalle
        
        for item in lista_items:
            if isinstance(item, dict):
                item['codigo'] = item.get('CdgItem', {}).get('VlrCodigo', '') if isinstance(item.get('CdgItem'), dict) else ''
                item['descripcion'] = item.get('NmbItem', '')
                item['qty'] = float(str(item.get('QtyItem', 1)).replace(',', '.'))
                item['rate'] = float(str(item.get('PrcItem', item.get('MontoItem', 0))).replace(',', '.'))
                item['total'] = float(str(item.get('MontoItem', 0)).replace(',', '.'))
        
        super_dict['items'] = lista_items

        if ted_string:
            codigos = encode(str(ted_string), columns=15)
            imagen_barcode = render_image(codigos, scale=3)
            buffered = io.BytesIO()
            imagen_barcode.save(buffered, format="PNG")
            b64_str = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode()
            # ¡Solución del timbre aplicada aquí! (max-height: 3.0cm para evitar que se coma toda la página)
            fake_svg = f'<img src="{b64_str}" style="width: 100%; max-height: 3.0cm; object-fit: contain; margin-bottom: 5px;" />'
        else:
            fake_svg = ""

        d_obj = DictObj(super_dict)
        ruta_templates = os.path.join(os.getcwd(), 'templates')

        env = Environment(loader=FileSystemLoader(ruta_templates), autoescape=False)
        env.filters['clp'] = formato_clp
        template = env.get_template('invoice.html') 

        monto_total_numero = int(float(str(super_dict['monto_total']).replace(',', '.')))
        monto_palabras = num2words(monto_total_numero, lang="es").upper() + " PESOS"

        html_renderizado = template.render(
            d=d_obj, 
            fecha_emision_larga=encabezado.get('IdDoc', {}).get('FchEmis', ''),
            monto_total_palabras=monto_palabras,
            verificacion_url="http://www.sii.cl",
            monto_impuesto_y_retenciones=0,
            barcode_svg=fake_svg
        )

        base_url_uri = Path(ruta_templates).resolve().as_uri()
        ruta_css = os.path.join(ruta_templates, 'invoice.css')
        
        HTML(string=html_renderizado, base_url=base_url_uri).write_pdf(
            ruta_pdf_salida,
            stylesheets=[CSS(filename=ruta_css)] if os.path.exists(ruta_css) else None
        )

        print(f"✅ Convertido: {nombre_archivo}")

    except Exception as e:
        print(f"❌ Error en {os.path.basename(ruta_xml_entrada)}: {e}")

if __name__ == "__main__":
    # Prueba local si se ejecuta este script directamente
    procesar_xml_a_pdf("ejemplo_factura.xml")