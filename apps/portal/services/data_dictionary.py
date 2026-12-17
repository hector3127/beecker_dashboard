"""Definiciones y cálculos aprobados para los indicadores de Dirección."""

# (indicador, definición, categoría, cálculo)
INDICATORS = [
    (
        "Facturación",
        (
            "Importe de los registros facturados o cobrados del periodo, "
            "incluidos los de factoraje."
        ),
        "Financieros",
        "Suma de registros únicos facturados o cobrados, incluido factoraje.",
    ),
    (
        "Importe cobrado",
        (
            "Importe de los registros con estado cobrado, incluidos los "
            "de factoraje."
        ),
        "Financieros",
        "Suma de importes cobrados del periodo, incluido factoraje.",
    ),
    (
        "Porcentaje de cobranza",
        "Importe cobrado como porcentaje de la facturación del mismo corte.",
        "Financieros",
        "Importe cobrado ÷ facturación × 100. Sin facturación: no disponible.",
    ),
    (
        "Revenue",
        (
            "Ingresos del periodo de servicio, confirmados, facturados "
            "o cobrados. "
            "Se consulta en el detalle financiero o de proyectos."
        ),
        "Financieros",
        (
            "Suma de importes confirmados, facturados y cobrados, "
            "incluido factoraje."
        ),
    ),
    (
        "Ingresos confirmados futuros",
        (
            "Importe confirmado con fecha posterior al corte y dentro del "
            "periodo seleccionado."
        ),
        "Financieros",
        (
            "Suma de importes confirmados cuya fecha es posterior al "
            "corte y está entre Desde y Hasta."
        ),
    ),
    (
        "Costo de horas registradas",
        (
            "Valor de las horas trabajadas según la tarifa de costo "
            "aplicable en Finanzas. Cada registro se cuenta una sola vez; "
            "los vínculos o tarifas faltantes dejan el resultado parcial."
        ),
        "Financieros",
        "Suma de horas de cada registro único × tarifa de costo aplicable.",
    ),
    (
        "Utilidad bruta",
        (
            "Dinero que queda del revenue al descontar el costo disponible "
            "del mismo alcance. Es parcial mientras falten costos."
        ),
        "Financieros",
        "Revenue − costos disponibles del periodo.",
    ),
    (
        "Margen bruto",
        (
            "Porcentaje del revenue que queda después del costo disponible. "
            "Un margen parcial puede cambiar al completar costos; "
            "no representa la rentabilidad proyectada al cierre."
        ),
        "Financieros",
        "Utilidad bruta ÷ revenue × 100. Sin revenue: no disponible.",
    ),
    (
        "Cobertura de costos",
        (
            "Proyectos con costos completos, parciales o faltantes, sobre "
            "el total incluido en el cálculo."
        ),
        "Financieros",
        (
            "Cantidad de proyectos por estado de cobertura ÷ total de "
            "proyectos incluidos × 100."
        ),
    ),
    (
        "Margen vendido",
        (
            "Margen comercial reportado para la oportunidad en DataRevenue. "
            "Debe validarse contra la venta aprobada; no es el margen real."
        ),
        "Financieros",
        (
            "Margen registrado en la venta. Si existen valores "
            "contradictorios: pendiente de validación."
        ),
    ),
    (
        "Margen real por oportunidad",
        (
            "Porcentaje que queda tras restar los costos disponibles a "
            "los ingresos considerados para la oportunidad, incluidos los "
            "confirmados."
        ),
        "Financieros",
        (
            "(Ingresos de la oportunidad − costos disponibles) ÷ ingresos "
            "de la oportunidad × 100."
        ),
    ),
    (
        "Desviación de margen",
        (
            "Diferencia entre el margen real y el vendido. Un valor positivo "
            "está por encima de lo vendido; uno negativo indica pérdida de "
            "margen. Por ejemplo, 60% menos 55% son 5 puntos porcentuales."
        ),
        "Financieros",
        "Margen real − margen vendido (pp).",
    ),
    (
        "Ventas ganadas (booking)",
        (
            "Importe en USD de las oportunidades ganadas en el periodo "
            "seleccionado."
        ),
        "Comerciales",
        "Suma de importes en USD de oportunidades ganadas en el periodo.",
    ),
    (
        "Importe de oportunidades abiertas",
        (
            "Importe en USD de las oportunidades abiertas cuya fecha "
            "prevista de cierre cae dentro del periodo seleccionado. Cada "
            "oportunidad se cuenta una vez."
        ),
        "Comerciales",
        (
            "Suma de importes en USD de oportunidades abiertas únicas con "
            "cierre previsto en el periodo."
        ),
    ),
    (
        "Número de oportunidades abiertas",
        "Cantidad de oportunidades abiertas que cumplen los filtros del corte.",
        "Comerciales",
        "Conteo de oportunidades abiertas únicas incluidas en el corte.",
    ),
    (
        "Cuentas con oportunidades abiertas",
        (
            "Cantidad de cuentas distintas con al menos una oportunidad "
            "abierta en el corte."
        ),
        "Comerciales",
        "Conteo de cuentas distintas de las oportunidades abiertas del corte.",
    ),
    (
        "Tarifa de costo estimada en la venta",
        (
            "Tarifa de costo considerada al vender la oportunidad. "
            "Pendiente de validación hasta confirmar fuente, unidad y "
            "asignación."
        ),
        "Comerciales",
        "Pendiente de validación.",
    ),
    (
        "Capacidad del equipo",
        "Horas disponibles del equipo para el periodo consultado.",
        "Operativos",
        (
            "Suma de la capacidad de las personas elegibles durante su "
            "periodo activo: FTE × días laborables × 8 horas."
        ),
    ),
    (
        "Horas registradas",
        (
            "Horas capturadas en Clockify para los proyectos incluidos en "
            "el corte."
        ),
        "Operativos",
        "Suma de horas de registros únicos del periodo, sin Comida.",
    ),
    (
        "Horas facturables",
        "Horas clasificadas como facturables según la regla de Operaciones.",
        "Operativos",
        "Suma de horas que cumplen la regla de facturabilidad del periodo.",
    ),
    (
        "Saldo de capacidad (h)",
        (
            "Capacidad del equipo menos horas registradas. Si el saldo es "
            "negativo, la tarjeta muestra Exceso sobre capacidad."
        ),
        "Operativos",
        "Capacidad del equipo − horas registradas.",
    ),
    (
        "Capacidad total",
        "Horas de capacidad base del equipo en el periodo seleccionado.",
        "Operativos",
        "Suma de la capacidad por persona y mes de Capacidad instalada.",
    ),
    (
        "Capacidad consumida",
        "Horas registradas del equipo incluidas en Capacidad instalada.",
        "Operativos",
        "Suma de horas registradas elegibles del periodo seleccionado.",
    ),
    (
        "Consumo de capacidad (%)",
        "Horas registradas como porcentaje de la capacidad del equipo.",
        "Operativos",
        "Horas registradas ÷ capacidad del equipo × 100.",
    ),
    (
        "Facturabilidad (%)",
        (
            "Horas facturables como porcentaje de la capacidad del "
            "equipo. El Resumen ejecutivo usa la misma plantilla, capacidad "
            "y horas facturables de Capacidad instalada, dentro del rango "
            "seleccionado. La gráfica mensual de Operativa usa esa misma "
            "fuente para cada mes."
        ),
        "Operativos",
        "Horas facturables ÷ capacidad del equipo × 100.",
    ),
    (
        "Horas de inversión operativa",
        "Horas registradas con la etiqueta de inversión operativa.",
        "Operativos",
        "Suma de horas de registros únicos con la etiqueta INV_OPERATIVA.",
    ),
    (
        "Horas de inversión comercial",
        "Horas registradas con la etiqueta de inversión comercial.",
        "Operativos",
        "Suma de horas de registros únicos con la etiqueta INV_COMERCIAL.",
    ),
    (
        "TP · carga total (KPIs DM)",
        (
            "Total de proyectos del Delivery Manager en el corte guardado, "
            "incluidos suspendidos y proyectos con información pendiente."
        ),
        "Operativos",
        "Conteo de proyectos del corte; es el denominador de T y C.",
    ),
    (
        "T · en tiempo (KPIs DM)",
        "Porcentaje de la carga del DM que cumple el tiempo previsto.",
        "Operativos",
        "Proyectos con desviación de días ≤ 0 ÷ TP × 100.",
    ),
    (
        "C · cumplimiento en costo (KPIs DM)",
        (
            "Porcentaje de proyectos dentro del presupuesto de horas. "
            "No mide margen financiero. Un proyecto sin dato permanece en "
            "TP y no se acredita como cumplido."
        ),
        "Operativos",
        "Proyectos con consumo de presupuesto ≤ 100% ÷ TP × 100.",
    ),
]

SOURCES = {
    "Financieros": "DataRevenue + Clockify + Bandas/rol + Master rates",
    "Comerciales": "Backlog_Proyectos",
    "Operativos": "Clockify + Bandas/rol + cierres publicados",
}
SOURCE_OVERRIDES = {
    "Tarifa de costo estimada en la venta": "Pendiente de validación",
    "Ingresos confirmados futuros": "DataRevenue",
    "Facturación": "DataRevenue",
    "Importe cobrado": "DataRevenue",
    "Porcentaje de cobranza": "DataRevenue",
    "Ingresos contratados": "DataRevenue",
    "Capacidad del equipo": "Bandas/rol + calendario laboral",
    "Capacidad total": "Capacidad instalada · Bandas/rol + Clockify",
    "Capacidad consumida": "Capacidad instalada · Clockify",
    "Costo de horas registradas": (
        "Clockify + CrossMargen + Bandas/rol + Master rates"
    ),
    "TP · carga total (KPIs DM)": "Capturas guardadas de KPIs DM",
    "T · en tiempo (KPIs DM)": "Capturas guardadas de KPIs DM",
    "C · cumplimiento en costo (KPIs DM)": "Capturas guardadas de KPIs DM",
}
CONCEPTS = [
    (name, definition, SOURCE_OVERRIDES.get(name, SOURCES[category]))
    for name, definition, category, _ in INDICATORS
]
DEFINITIONS_DATE = "2026-12-16"

GLOSSARY = (
    (
        "Finanzas",
        tuple(
            (name, name, definition)
            for name, definition, category, _ in INDICATORS
            if category == "Financieros"
            and name in {"Revenue", "Margen bruto", "Porcentaje de cobranza"}
        ),
    ),
    (
        "Operaciones",
        tuple(
            (name, name, definition)
            for name, definition, category, _ in INDICATORS
            if category == "Operativos"
            and name
            in {
                "Capacidad total",
                "Capacidad consumida",
                "Consumo de capacidad (%)",
                "Facturabilidad (%)",
                "Horas de inversión operativa",
                "Horas de inversión comercial",
            }
        ),
    ),
    (
        "Comercial",
        tuple(
            (name, name, definition)
            for name, definition, _, _ in INDICATORS
            if name
            in {
                "Ventas ganadas (booking)",
                "Ingresos confirmados futuros",
                "Importe de oportunidades abiertas",
            }
        ),
    ),
)


def indicator_concepts() -> list[dict[str, str]]:
    """Entrega definición y cálculo por separado para el glosario."""
    return [
        {
            "name": name,
            "definition": definition,
            "category": category,
            "calculation": calculation,
            "source": source_description(
                SOURCE_OVERRIDES.get(name, SOURCES[category])
            ),
        }
        for name, definition, category, calculation in INDICATORS
    ]


def source_description(source: str) -> str:
    """Name HR for migrated periods without relabelling historical sources."""
    from django.conf import settings

    if settings.PLANILLA_MASTER_SPREADSHEET_ID:
        month = getattr(settings, "PLANILLA_CAPACITY_FROM_MONTH", "2026-12")
        source = source.replace(
            "Bandas/rol",
            f"Planilla Máster desde {month} "
            "(Bandas/rol en periodos anteriores)",
        )
    return source


def glossary_groups() -> list[dict[str, object]]:
    """Agrupa los indicadores de las tres tarjetas ejecutivas."""
    return [
        {
            "name": group,
            "terms": [
                {"term": term, "concept": concept, "summary": summary}
                for term, concept, summary in terms
            ],
        }
        for group, terms in GLOSSARY
    ]
