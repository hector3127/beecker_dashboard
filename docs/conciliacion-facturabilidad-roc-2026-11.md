# Conciliación ROC — noviembre 2026

Actualización: Héctor autorizó sustituir la base por rol por el grupo ROC de
Clockify y el calendario confirmado. Ambas pantallas muestran ahora 71.84 %:
1,810.261944 h facturables / 2,520 h. Lo siguiente conserva la auditoría anterior.

Consulta local del 19/11/2026 con roles=1&rol=ROC en ambas pantallas.

| Indicador | Facturabilidad | Por especialidad |
| --- | ---: | ---: |
| Capacidad | 2,240 h | 2,240 h |
| Horas fijas | 64 h | 64 h |
| Horas variables | 1,130.093333 h | 1,130.093333 h |
| Horas facturables (fijas + variables) | 1,194.093333 h | 1,194.093333 h |
| Saldo | 1,045.906667 h | 1,045.906667 h |

Global = 1,194.093333 / 2,240 = 53.31 %. Las diferencias de precisión
entre ambas estructuras no alteran los totales. Fijo 2.86 % usa capacidad;
variable 51.93 % usa capacidad restante, por lo que no deben sumarse.

## Diferencia con Capacidad ROC

Las pantallas de facturabilidad filtran rol ROC de Bandas/rol: 14 recursos y
160 h por persona (20 días). Incluyen Diana Arali Evangelista Carmona con
cero horas. Diego Ovadid Acevedo Cruz figura como DEV y octavio.ibarra como QA,
por lo que sus horas no entran en la selección por rol ROC.

La base nueva es el grupo ROC de Clockify: 15 personas con registros, incluye
Diego y octavio.ibarra, y no tiene registros de Diana. La capacidad compartida
por Héctor es 15 × 21 × 8 = 2,520 h; las horas facturables de ese grupo son
1,810.261944 h, contra 1,194.093333 h en la consulta por rol. Las dos bases
no son intercambiables. Con la base de grupo y calendario confirmado la razón
sería 71.84 %, pero NO se cambia la regla de facturabilidad con esta revisión.
El cruce de personas y calendarios confirma que los universos no son iguales;
se conserva la procedencia y el corte de cada base, sin sustituir cifras.

## Selección de áreas

ROC se ofrece en Facturabilidad y Por especialidad, desmarcado por defecto.
Al marcar ROC se desmarcan las demás áreas; al marcar otra se desmarca ROC.
El servidor normaliza una solicitud mezclada a ROC exclusivamente. Los
cierres publicados y fórmulas de las demás áreas no se modifican.
