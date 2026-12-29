import json
import math
import re
import sys
from copy import deepcopy
from pathlib import Path


# ============================================================
# CONFIGURACIÓN
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "outputFiles"

HTML_TEMPLATE = TEMPLATES_DIR / "template_card.html"
VARIABLE_PATTERN = re.compile(r"\{\{(.+?)\}\}")

DEFAULT_CARD_SIZE = {"w": "44mm", "h": "67mm"}

PARAGRAPH_SECTIONS = (
    "objectiveParagraphs",
    "rewardParagraphs",
    "deploymentParagraphs",
)


# ============================================================
# LECTURA DE ARCHIVOS
# ============================================================

def leer_json(path):
    """Lee un archivo JSON y devuelve sus datos."""
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def leer_texto(path):
    """Lee un archivo de texto."""
    return path.read_text(encoding="utf-8")


def cargar_entradas(card_id):
    """Carga la configuración, los datos y las plantillas."""
    config = leer_json(CONFIG_PATH)

    card_config = config.get("cardTypeList", {}).get(str(card_id))
    if card_config is None:
        raise ValueError(
            f"La carta con ID {card_id} no existe en la configuración."
        )

    json_path = DATA_DIR / card_config["json"]
    quest_template_path = TEMPLATES_DIR / card_config["template"]
    output_path = OUTPUT_DIR / card_config["output"]

    for path in (json_path, HTML_TEMPLATE, quest_template_path):
        if not path.is_file():
            raise FileNotFoundError(f"No se encuentra el archivo: {path}")

    return {
        "config": config,
        "card_config": card_config,
        "data": leer_json(json_path),
        "html_template": leer_texto(HTML_TEMPLATE),
        "quest_template": leer_texto(quest_template_path),
        "json_path": json_path,
        "output_path": output_path,
    }


# ============================================================
# UTILIDADES DE TRANSFORMACIÓN
# ============================================================

def obtener_valor_anidado(data, path):
    """Obtiene un valor mediante una ruta como 'backCard.title'."""
    value = data

    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            return ""

        value = value[key]

    return value


def unir_parrafos(paragraphs):
    """Convierte una lista de párrafos en HTML."""
    return "".join(
        f'<p class="body">{paragraph}</p>'
        for paragraph in paragraphs
    )


def generar_encabezados(headers):
    """Genera las celdas de encabezado de una tabla."""
    return "".join(f"<th>{header}</th>" for header in headers)


def generar_filas_monstruos(rows):
    """Genera las filas HTML de la tabla de monstruos."""
    return "".join(
        f"""
        <tr>
            <td class="level">{row.get('level', '')}</td>
            <td>{row.get('monster', '')}</td>
            <td>{row.get('item', '')}</td>
        </tr>
        """
        for row in rows
    )


def generar_ranuras_unidades(quantity, stat_slots):
    """Genera las filas de seguimiento de unidades."""
    return "".join(
        f"""
        <div class="row-header-cell">{number}</div>
        {"<div class='track-cell'></div>" * stat_slots}
        """
        for number in range(1, quantity + 1)
    )


def generar_equipo(equipment):
    """Muestra los elementos del equipo en línea, con viñetas."""
    if not isinstance(equipment, list):
        return equipment

    return " &nbsp; ".join(
        f"&bull; {item}" for item in equipment
    )


def generar_combate_cuerpo_a_cuerpo(melee):
    """Genera la cuadrícula de combate cuerpo a cuerpo."""
    headers = ["HA del Blanco", *range(1, 13), "D. Daño"]

    header_html = "".join(
        f'<div class="cg-cell cg-header">{header}</div>'
        for header in headers
    )

    rolls_html = "".join(
        f'<div class="cg-cell">{roll}</div>'
        for roll in melee.get("rolls", [])
    )

    damage = melee.get("damage", "")

    return f"""
    <div class="combat-grid">
        {header_html}
        <div class="cg-cell cg-header">Tirada para Impactar</div>
        {rolls_html}
        <div class="cg-cell" style="font-weight:700;">{damage}</div>
    </div>
    """

def generar_combate_distancia(distance):
    """Genera la cuadrícula de combate a distancia del héroe."""
    headers = ["Distancia", *range(1, 13)]
    header_html = "".join(
        f'<div class="cg-cell cg-header">{header}</div>'
        for header in headers
    )

    rolls = distance.get("rolls", []) if isinstance(distance, dict) else []
    rolls_html = "".join(
        f'<div class="cg-cell">{roll}</div>'
        for roll in rolls
    )

    return f"""
    <div class="combat-grid hero-distance-grid">
        {header_html}
        <div class="cg-cell cg-header">Tirada</div>
        {rolls_html}
    </div>
    """


def generar_armas(weapons):
    """Convierte el listado de armas en filas de tabla HTML."""
    if not isinstance(weapons, list):
        return ""

    rows = []
    for weapon in weapons:
        detail_parts = []
        if weapon.get("distance") is not None:
            detail_parts.append(f'Distancia: {weapon["distance"]}')
        if weapon.get("damage") is not None:
            detail_parts.append(f'Daño: {weapon["damage"]}')
        if weapon.get("criticalFail") is not None:
            detail_parts.append(f'Fallo crítico: {weapon["criticalFail"]}')
        if weapon.get("criticalHit") is not None:
            detail_parts.append(f'Crítico: {weapon["criticalHit"]}')

        rows.append(
            f"""
            <tr>
                <td>{weapon.get('type', '')}</td>
                <td>{' &nbsp; '.join(detail_parts)}</td>
            </tr>
            """
        )

    return f"""
    <table class="hero-table">
        <thead><tr><th>Arma</th><th>Características</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
    </table>
    """


def generar_protecciones(protection):
    """Convierte el listado de protección en filas de tabla HTML."""
    if not isinstance(protection, list):
        return ""

    rows = []
    for item in protection:
        details = []
        for key, label in (("HP", "HP"), ("tough", "Dureza"), ("speed", "Velocidad")):
            if item.get(key) is not None:
                details.append(f"{label}: {item[key]:+d}" if isinstance(item[key], int) else f"{label}: {item[key]}")

        rows.append(
            f"""
            <tr>
                <td>{item.get('type', '')}</td>
                <td>{' &nbsp; '.join(details)}</td>
            </tr>
            """
        )

    return f"""
    <table class="hero-table">
        <thead><tr><th>Protección</th><th>Modificadores</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
    </table>
    """


def generar_listado_html(items):
    """Convierte una lista de textos en párrafos HTML."""
    if not isinstance(items, list):
        return ""
    return "".join(f'<p class="hero-note">{item}</p>' for item in items)


def unir_lista_inline(items):
    """Convierte una lista en texto separado por viñetas."""
    if not isinstance(items, list):
        return items

    return " &nbsp; ".join(f"&bull; {item}" for item in items)


def unir_lista_html(items, class_name="item-effect"):
    """Convierte una lista en párrafos HTML."""
    if not isinstance(items, list):
        return items

    return "".join(
        f'<p class="{class_name}">{item}</p>'
        for item in items
    )


def generar_indicador_coste(cost):
    """Devuelve una i para conjuros gratuitos o monedas y valor para otros."""
    if cost is None or str(cost).strip() == "":
        return '<span class="spell-cost-free" aria-label="Inicial">i</span>'

    try:
        is_free = float(cost) == 0
    except (TypeError, ValueError):
        is_free = False

    if is_free:
        return '<span class="spell-cost-free" aria-label="Inicial">i</span>'

    return f'''
    <svg class="spell-cost-icon" viewBox="0 0 24 20" role="img" aria-label="Coste en monedas">
      <ellipse cx="8" cy="5" rx="5.5" ry="3" fill="none" stroke="currentColor" stroke-width="1.8" />
      <path d="M2.5 5v6c0 1.7 2.5 3 5.5 3 1 0 1.9-.15 2.7-.42M13.5 5v2" fill="none" stroke="currentColor" stroke-width="1.8" />
      <ellipse cx="16" cy="11" rx="5.5" ry="3" fill="none" stroke="currentColor" stroke-width="1.8" />
      <path d="M10.5 11v5c0 1.7 2.5 3 5.5 3s5.5-1.3 5.5-3v-5" fill="none" stroke="currentColor" stroke-width="1.8" />
    </svg>
    <span class="spell-value-number">{cost}</span>
    '''

# ============================================================
# PROCESAMIENTO DE DATOS DE LAS CARTAS
# ============================================================

def transformar_secciones(data):
    """
    Devuelve una copia de los datos con las secciones
    que requieren HTML ya transformadas.
    """
    result = deepcopy(data)

    front_cards = result.get("frontCard", [])
    if isinstance(front_cards, dict):
        front_cards = [front_cards]

    back_cards = result.get("backCard", [])
    if isinstance(back_cards, dict):
        back_cards = [back_cards]
        
    if len(back_cards) == 1 and len(front_cards) > 1:
        back_cards = [back_cards[0].copy() for _ in range(len(front_cards))]
        
    transformed_fronts = []
    for front in front_cards:
        sections = front.get("sections", {})
        for key in PARAGRAPH_SECTIONS:
            if key in sections:
                sections[key] = unir_parrafos(sections[key])

        if "monstersTableHeaders" in sections:
            sections["monstersTableHeaders"] = generar_encabezados(
                sections["monstersTableHeaders"]
            )

        if "monstersTableRows" in sections:
            sections["monstersTableRows"] = generar_filas_monstruos(
                sections["monstersTableRows"]
            )

        if "unitSlots" in sections:
            sections["unitSlotsRows"] = generar_ranuras_unidades(
                sections["unitSlots"], sections["statSlots"]
            )

        if "equipment" in sections:
            sections["equipment"] = generar_equipo(sections["equipment"])

        if isinstance(sections.get("meleeCombat"), dict):
            sections["meleeCombatHtml"] = generar_combate_cuerpo_a_cuerpo(
                sections["meleeCombat"]
            )

        if isinstance(sections.get("distanceCombat"), dict):
            sections["distanceCombatHtml"] = generar_combate_distancia(
                sections["distanceCombat"]
            )

        if "weapons" in sections:
            sections["weaponsHtml"] = generar_armas(sections["weapons"])

        if "protection" in sections:
            sections["protectionHtml"] = generar_protecciones(sections["protection"])

        if "equipment" in sections:
            sections["equipmentHtml"] = generar_listado_html(sections["equipment"])

        if "notes" in sections:
            sections["notesHtml"] = generar_listado_html(sections["notes"])

        sections["costIndicator"] = generar_indicador_coste(
            sections.get("cost")
        )
            
        transformed_fronts.append(front)

    transformed_backs = []
    for back in back_cards:
        sections = back.get("sections", {})
        for key in ("loreParagraphs",):
            if key in sections:
                sections[key] = unir_parrafos(sections[key])
        transformed_backs.append(back)

    result["frontCard"] = transformed_fronts
    result["backCard"] = transformed_backs
    return result


# ============================================================
# CONFIGURACIÓN DEL DISEÑO
# ============================================================

def obtener_dimensiones(config, meta):
    """Calcula el ancho y alto de la carta según su orientación."""
    card_size = meta.get("cardSize", "tarot")
    is_landscape = meta.get("isLandscapeCard", True)

    dimensions = config.get("cardSizeList", {}).get(
        card_size,
        DEFAULT_CARD_SIZE,
    )

    if is_landscape:
        return dimensions["h"], dimensions["w"]

    return dimensions["w"], dimensions["h"]

def obtener_bg(config, meta):
    is_landscape = meta.get("isLandscapeCard", True)
    
    bg_vertical = config.get("backgroundImageList").get("oldPaperWhiteVertical", "")
    bg_horizontal = config.get("backgroundImageList").get("oldPaperWhiteHorizontal", "")
    
    background_image_by_orientation = bg_horizontal if is_landscape else bg_vertical
    
    return background_image_by_orientation 

def obtener_matriz(matrix):
    """Convierte '3x2' en (3, 2), usando (1, 1) si es inválido."""
    try:
        cols, rows = map(int, matrix.lower().split("x"))
        if cols < 1 or rows < 1:
            raise ValueError
        return cols, rows
    except (ValueError, AttributeError):
        return 1, 1


def generar_estilos(meta, config, data):
    """Construye los estilos dinámicos de impresión."""
    card_w, card_h = obtener_dimensiones(config, meta)
    
    bg_by_orientation = obtener_bg(config, meta)

    cols, rows = obtener_matriz(
        meta.get("multipleCardPrintMatrix", "1x1")
    )

    paper_size = meta.get("paperSize", "letter")
        
    front_cards = data.get("frontCard", [])
    stat_slots = 1
    if front_cards and isinstance(front_cards, list):
        stat_slots = front_cards[0].get("sections", {}).get("statSlots", 1)

    return f"""
    <style>
        @page {{
            size: {paper_size};
            margin: 10mm;
        }}

        html, body {{
            width: 100%;
            height: 100%;
            margin: 0;
            padding: 0;
            background: #fff;
        }}

        .sheet {{
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            page-break-after: always;
            break-after: page;
            position: relative;
            background: #fff;
            box-sizing: border-box;
        }}

        .print-matrix {{
            display: grid;
            grid-template-columns: repeat({cols}, {card_w});
            grid-template-rows: repeat({rows}, {card_h});
            background-color: white;
            gap: 4mm;
            justify-content: center;
            align-content: center;
        }}

        .print-matrix.back-matrix {{
            direction: rtl;
        }}

        .print-matrix.back-matrix .card {{
            direction: ltr;
        }}

        .card {{
            width: {card_w};
            height: {card_h};
            background-image: url('{bg_by_orientation}');
            box-sizing: border-box;
            position: relative;
            overflow: hidden;
            outline: 0.2mm dashed #888;
            outline-offset: 2mm;
        }}
        
        .track-table {{
            grid-template-columns: 7mm repeat({stat_slots}, 8mm) !important;
        }}
    </style>
    """


# ============================================================
# GENERACIÓN DEL HTML
# ============================================================

def reemplazar_variables(html, data):
    """Resuelve los marcadores {{ ruta.anidada }} del HTML."""
    def reemplazar(match):
        path = match.group(1).strip()
        value = obtener_valor_anidado(data, path)
        return str(value)

    return VARIABLE_PATTERN.sub(reemplazar, html)


def insertar_caras(html, quest_template, data, meta):
    """Inserta las cartas (frentes y reversos) organizadas en páginas según la matriz."""
    if "{{ TWO_SIDED }}" in quest_template:
        front_template, back_template = quest_template.split("{{ TWO_SIDED }}", 1)
    else:
        front_template, back_template = quest_template, ""

    cols, rows = obtener_matriz(meta.get("multipleCardPrintMatrix", "1x1"))
    cards_per_page = cols * rows

    front_cards = data.get("frontCard", [])
    if isinstance(front_cards, dict):
        front_cards = [front_cards]

    back_cards = data.get("backCard", [])
    if isinstance(back_cards, dict):
        back_cards = [back_cards]

    two_sided = meta.get("twoSidedCard", False)

    rendered_fronts = []
    for card in front_cards:
        single_data = deepcopy(data)
        single_data["frontCard"] = card
        rendered_fronts.append(reemplazar_variables(front_template, single_data))

    rendered_backs = []
    if two_sided and back_template.strip():
        if len(back_cards) == 1 and len(front_cards) > 1:
            back_cards = [deepcopy(back_cards[0]) for _ in range(len(front_cards))]

        for card in back_cards:
            single_data = deepcopy(data)
            single_data["backCard"] = card
            rendered_backs.append(reemplazar_variables(back_template, single_data))

        while len(rendered_backs) < len(rendered_fronts):
            rendered_backs.append("")

    front_sheets = []
    back_sheets = []

    total_cards = len(rendered_fronts)
    total_pages = math.ceil(total_cards / cards_per_page) if total_cards > 0 else 1

    for page_idx in range(total_pages):
        start = page_idx * cards_per_page
        end = start + cards_per_page

        page_fronts = rendered_fronts[start:end]
        front_grid_html = "\n".join(page_fronts)
        front_sheets.append(f"""
        <section class="sheet">
            <div class="print-matrix">
                {front_grid_html}
            </div>
        </section>
        """)

        if two_sided and rendered_backs:
            page_backs = rendered_backs[start:end]
            back_grid_html = "\n".join(page_backs)
            back_sheets.append(f"""
            <section class="sheet">
                <div class="print-matrix back-matrix">
                    {back_grid_html}
                </div>
            </section>
            """)

    static_front_pattern = re.compile(
        r'<section class="sheet">\s*'
        r'<div class="print-matrix">\s*'
        r'\{\{\s*FRONTCARD\s*\}\}\s*'
        r'</div>\s*'
        r'</section>',
        re.IGNORECASE,
    )

    if static_front_pattern.search(html):
        html = static_front_pattern.sub("{{ FRONTCARD }}", html)

    html = html.replace("{{ FRONTCARD }}", "".join(front_sheets))
    html = html.replace("{{ BACKCARD }}", "".join(back_sheets))
    return html


def insertar_estilos(html, styles):
    """Inserta los estilos antes del cierre de head."""
    if "</head>" in html:
        return html.replace("</head>", f"{styles}\n</head>", 1)

    return f"{styles}\n{html}"


def generar_html(entradas):
    """Coordina las transformaciones y devuelve el HTML final."""
    config = entradas["config"]
    original_data = entradas["data"]
    meta = original_data.get("meta", {})

    data = transformar_secciones(original_data)

    html = insertar_caras(
        entradas["html_template"],
        entradas["quest_template"],
        data,
        meta,
    )

    styles = generar_estilos(meta, config, data)

    return insertar_estilos(html, styles)


# ============================================================
# EJECUCIÓN
# ============================================================

def obtener_card_id(args):
    """Valida los argumentos de la terminal."""
    if len(args) < 2:
        raise ValueError(
            "Debes proporcionar el ID de la carta.\n"
            "Uso: python generar_carta.py <ID_CARTA>"
        )

    try:
        return int(args[1])
    except ValueError as error:
        raise ValueError(
            "El ID de la carta debe ser un número entero."
        ) from error


def guardar_html(path, html):
    """Crea la carpeta de salida y escribe el HTML."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def main():
    try:
        card_id = obtener_card_id(sys.argv)
        entradas = cargar_entradas(card_id)
        html = generar_html(entradas)

        guardar_html(entradas["output_path"], html)

        meta = entradas["data"].get("meta", {})

        print(f"¡Éxito! Se ha generado la carta ID {card_id}.")
        print(f"Archivo JSON: {entradas['json_path']}")
        print(
            "Configuración aplicada -> "
            f"Papel: {meta.get('paperSize', 'letter')}, "
            f"Tamaño: {meta.get('cardSize', 'tarot')}, "
            f"Orientación: {meta.get('isLandscapeCard', 'horizontal')}, "
            f"Matriz: {meta.get('multipleCardPrintMatrix', '1x1')}, "
            f"Doble cara: {meta.get('twoSidedCard', False)}"
        )
        print(f"Archivo de salida: {entradas['output_path']}")

    except (ValueError, FileNotFoundError, KeyError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()