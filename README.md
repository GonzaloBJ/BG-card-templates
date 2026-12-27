# Generador de cartas HTML

Generador de hojas de cartas para juegos de mesa. El script `generate_card.py` combina un archivo JSON de datos, una plantilla de contenido y `templates/template_card.html` para crear un HTML listo para imprimir o visualizar en navegador.

Puede generar una carta o varias cartas por hoja, con soporte para:

- Anverso y reverso.
- Tamaño de carta configurable.
- Cartas verticales u horizontales.
- Fondos distintos según la orientación.
- Matrices de impresión como `2x4` o `3x3`.
- Varias cartas frontales asociadas a varias cartas traseras.
- Transformación automática de párrafos, tablas, equipo, combate y ranuras de unidades.

## Requisitos

- Python 3.7 o superior.
- Solo usa módulos estándar de Python.

## Estructura del proyecto

```text
.
├── generate_card.py
├── config.json
├── data/
│   ├── brokenAmulet2.json
│   ├── enemiesList.json
│   ├── enemiesTracker.json
│   ├── questsList.json
│   ├── spellList.json
│   └── tobarosBane.json
├── templates/
│   ├── template_card.html
│   ├── template_enemy_card_content.html
│   ├── template_enemies_tracker_card.html
│   ├── template_item_card_content.html
│   └── template_quest_card_content.html
├── images/
└── outputFiles/
```

## Configuración

La configuración principal está en `config.json`.

### Tamaños de carta

`cardSizeList` define el tamaño base vertical. El script puede invertir las dimensiones cuando `meta.isLandscapeCard` es `true`.

```json
{
  "cardSizeList": {
    "tarot": {
      "w": "80mm",
      "h": "120mm"
    },
    "miniEuro": {
      "w": "44mm",
      "h": "67mm"
    }
  }
}
```

### Fondos

`backgroundImageList` contiene los fondos base según la orientación:

- `oldPaperWhiteVertical`: cartas verticales.
- `oldPaperWhiteHorizontal`: cartas horizontales.

Las rutas deben ser accesibles desde el HTML generado en `outputFiles/`.

### Tipos de carta

Cada entrada de `cardTypeList` conecta un ID con su JSON, plantilla de contenido y archivo de salida:

```json
{
  "cardTypeList": {
    "10": {
      "json": "questsList.json",
      "template": "template_quest_card_content.html",
      "output": "cartas_QUEST_LIST.html"
    }
  }
}
```

Configuración disponible actualmente:

| ID | Archivo JSON | Plantilla | Archivo generado |
|---|---|---|---|
| 1 | `spellList.json` | `template_item_card_content.html` | `cartas_SPELL_LIST.html` |
| 6 | `enemiesTracker.json` | `template_enemies_tracker_card.html` | `cartas_ENEMIES_TRACKER.html` |
| 9 | `enemiesList.json` | `template_enemy_card_content.html` | `cartas_ENEMIES_LIST.html` |
| 10 | `questsList.json` | `template_quest_card_content.html` | `cartas_QUEST_LIST.html` |

Si se añade un archivo independiente como `brokenAmulet2.json`, debe registrarse primero en `config.json`:

```json
{
  "11": {
    "json": "brokenAmulet2.json",
    "template": "template_quest_card_content.html",
    "output": "cartas_BROKEN_AMULET_2.html"
  }
}
```

## Uso

Desde la raíz del proyecto:

```bash
python generate_card.py <ID>
```

Ejemplos:

```bash
python generate_card.py 10
python generate_card.py 6
```

Al finalizar, el script informa el JSON usado, la configuración aplicada y la ruta del HTML generado.

## Metadatos JSON

Los ajustes de una hoja se definen en el bloque `meta`:

```json
{
  "meta": {
    "cardSize": "tarot",
    "isLandscapeCard": true,
    "twoSidedCard": true,
    "multipleCardPrintMatrix": "2x4",
    "paperSize": "letter"
  }
}
```

Campos admitidos:

- `cardSize`: clave presente en `cardSizeList`. Valor predeterminado: `tarot`.
- `isLandscapeCard`: invierte las dimensiones para cartas horizontales.
- `twoSidedCard`: genera hojas de reverso cuando existe contenido trasero. Usar exactamente esta clave, no `twoSizedCard`.
- `multipleCardPrintMatrix`: matriz de impresión en formato `COLUMNASxFILAS`, por ejemplo `2x4`.
- `paperSize`: tamaño de página usado en `@page`, por ejemplo `letter` o `A4`.

Si `multipleCardPrintMatrix` no es válido, el script usa `1x1`.

## Datos de las cartas

El script admite un objeto único o una lista de cartas en `frontCard` y `backCard`.

```json
{
  "meta": {
    "cardSize": "tarot",
    "isLandscapeCard": true,
    "twoSidedCard": true,
    "multipleCardPrintMatrix": "1x1",
    "paperSize": "letter"
  },
  "frontCard": {
    "title": "Título frontal",
    "subtitle": "Subtítulo",
    "sections": {
      "objectiveTitle": "Objetivos",
      "objectiveParagraphs": [
        "Primer objetivo",
        "Segundo objetivo"
      ]
    }
  },
  "backCard": {
    "title": "Título trasero",
    "subtitle": "Subtítulo",
    "sections": {
      "loreParagraphs": [
        "Texto de historia"
      ]
    }
  }
}
```

### Varias cartas

Si `frontCard` contiene una lista y `backCard` contiene un único objeto, el script replica el reverso para cada frontal.

```json
{
  "frontCard": [
    { "title": "Carta 1" },
    { "title": "Carta 2" }
  ],
  "backCard": {
    "title": "Reverso común"
  }
}
```

## Transformaciones automáticas

Durante la generación se transforma contenido JSON en HTML:

- `objectiveParagraphs`, `rewardParagraphs` y `deploymentParagraphs`: listas de párrafos HTML.
- `loreParagraphs`: párrafos para el reverso.
- `monstersTableHeaders`: encabezados de tabla.
- `monstersTableRows`: filas de la tabla de monstruos.
- `equipment`: lista separada por viñetas.
- `unitSlots` y `statSlots`: cuadrícula de seguimiento de unidades.
- `meleeCombat`: cuadrícula de combate cuerpo a cuerpo.

La plantilla puede acceder a cualquier dato mediante variables anidadas:

```html
{{ frontCard.title }}
{{ frontCard.sections.objectiveParagraphs }}
```

## Plantillas

`templates/template_card.html` contiene la estructura base:

- `{{ FRONTCARD }}`: hojas de anversos.
- `{{ BACKCARD }}`: hojas de reversos.
- `{{ TWO_SIDED }}`: separa el anverso del reverso dentro de una plantilla de contenido.

Una plantilla concreta contiene normalmente un artículo para el anverso y otro para el reverso:

```html
<article class="card front">
  <div class="title">{{ frontCard.title }}</div>
</article>
<!-- {{ TWO_SIDED }}
<article class="card back">
  <div class="title">{{ backCard.title }}</div>
</article> -->
```

Si el HTML del reverso está separado por `{{ TWO_SIDED }}`, el texto posterior se usa para construir las hojas traseras. Una plantilla sin este separador solo genera contenido frontal.

## Hojas de impresión

El script calcula:

- El ancho y alto de cada carta.
- El número de columnas y filas.
- La cantidad de cartas por hoja.
- Las hojas de anverso necesarias.
- Las hojas de reverso necesarias, si `twoSidedCard` es `true`.

Las hojas traseras usan una cuadrícula invertida horizontalmente para facilitar la impresión a doble cara.

## Depuración

Errores habituales:

- El ID no existe en `config.json`: se muestra `La carta con ID ... no existe en la configuración.`
- Falta un JSON o una plantilla: se muestra la ruta del archivo no encontrado.
- El ID no es un número: el script devuelve un mensaje de uso.
- El campo de doble cara no coincide: usar `twoSidedCard` en el JSON.

## Ejemplo completo

```bash
python generate_card.py 10
```

Con `questsList.json`, el script:

1. Lee la configuración del ID `10`.
2. Carga `data/questsList.json`.
3. Carga `templates/template_quest_card_content.html`.
4. Genera los estilos desde `meta`.
5. Transforma los datos de cada carta.
6. Escribe `outputFiles/cartas_QUEST_LIST.html`.
