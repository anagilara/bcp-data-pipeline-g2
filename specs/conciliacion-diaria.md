# Especificacion: conciliacion diaria entre core y canal digital

## Objetivo

Generar una conciliacion diaria que compare las transacciones registradas en el core
bancario con las transacciones reportadas por el canal digital. La caracteristica debe
identificar coincidencias, diferencias y registros ausentes en cualquiera de las fuentes,
y producir una salida trazable para operar, auditar y escalar las incidencias.

La ejecucion debe cubrir una unica fecha operativa por corrida. Cada corrida debe ser
reproducible, determinista y sin modificar las fuentes de origen.

## Alcance

Incluye:

- Validacion de los archivos o datasets de entrada.
- Normalizacion de identificadores, montos, monedas y fechas.
- Emparejamiento uno a uno de transacciones core y digitales.
- Clasificacion de resultados en conciliados, solo core, solo digital y discrepantes.
- Generacion de totales, detalles de excepciones y resumen ejecutivo.
- Registro de resultados en tablas o archivos de salida definidos en esta especificacion.

No incluye:

- Resolucion automatica de diferencias financieras.
- Modificacion o reverso de transacciones en el core o en el canal digital.
- Reconciliacion contable de subproductos no incluidos en las entradas.
- Alertas externas por correo, mensajeria o sistemas de tickets.

## Entradas

### Fecha operativa

- `fecha_conciliacion`: fecha unica en formato `YYYY-MM-DD`.
- Representa el dia del negocio que se conciliara.
- Es obligatoria y debe ser una fecha valida.

### Archivo o dataset del core

Debe contener al menos:

| Campo | Tipo | Obligatorio | Descripcion |
|---|---|---|---|
| `core_id` | texto | Si | Identificador unico emitido por el core para la transaccion. |
| `fecha` | fecha | Si | Fecha y, de existir, hora de la transaccion. |
| `cuenta` | texto | Si | Numero o identificador de cuenta. |
| `monto` | decimal | Si | Valor absoluto o firmado segun la convencion de origen. |
| `moneda` | texto | Si | Codigo ISO de moneda, por ejemplo `PEN` o `USD`. |
| `estado` | texto | Si | Estado de la transaccion en el core. |
| `operacion` | texto | Si | Tipo de operacion: debito, credito, reverso u otro. |

### Archivo o dataset del canal digital

Debe contener al menos:

| Campo | Tipo | Obligatorio | Descripcion |
|---|---|---|---|
| `digital_id` | texto | Si | Identificador unico emitido por el canal digital. |
| `referencia_core` | texto | No | Referencia esperada del core, si el canal la reporta. |
| `fecha` | fecha | Si | Fecha y, de existir, hora de la transaccion. |
| `cuenta` | texto | Si | Numero o identificador de cuenta. |
| `monto` | decimal | Si | Valor absoluto o firmado segun la convencion de origen. |
| `moneda` | texto | Si | Codigo ISO de moneda, por ejemplo `PEN` o `USD`. |
| `estado` | texto | Si | Estado de la transaccion en el canal. |
| `operacion` | texto | Si | Tipo de operacion: debito, credito, reverso u otro. |

Los nombres de campos pueden diferir en origen. Antes de conciliar, cada fuente debe
ser mapeada a un esquema canonico equivalente. El mapeo debe ser visible y verificable
para la operacion.

### Supuestos

- El horario de corte de la fecha operativa y la zona horaria se configuran antes de
  ejecutar la conciliacion.
- Las transacciones posteriores al corte deben quedar fuera de la fecha operativa.
- La moneda debe representar la moneda original; no se debe convertir una transaccion
  para compararla salvo que exista una regla aprobada y documentada.
- No se considera un unico monto negativo como reverso si el campo `operacion` indica
  que la fuente utiliza otro criterio.

## Normalizacion

1. La fecha se convierte a la fecha operativa segun la zona horaria configurada.
2. Los identificadores se recortan de espacios laterales y se comparan de forma exacta
   luego de la normalizacion indicada por el origen.
3. Los codigos de moneda se recortan y convierten a mayusculas.
4. Los estados se normalizan a una taxonomia comun, por ejemplo:
   `APROBADA`, `RECHAZADA`, `REVERSADA` y `PENDIENTE`.
5. Las operaciones se normalizan a una taxonomia comun, por ejemplo:
   `DEBITO`, `CREDITO` y `REVERSO`.
6. Los montos se convierten a una representacion decimal sin coma ni separador ambiguo.
7. Los numeros de cuenta se conservan internamente solo para emparejar y auditar.
   Nunca deben exponerse completos en logs o reportes visibles.

Una fila cuyo identificador, monto, moneda, cuenta, fecha o estado no pueda normalizarse
debe pasar a la salida de excepciones de datos y no abortar toda la corrida.

## Reglas de negocio

### Emparejamiento

1. Se consideran candidatas las transacciones de ambas fuentes que pertenezcan a la
   fecha operativa.
2. El identificador de correspondencia prioritario es `referencia_core` del canal digital
   contra `core_id` del core.
3. Si el canal no reporta `referencia_core`, se permite emparejar por una clave compuesta:
   fecha normalizada, cuenta, monto normalizado, moneda y operacion.
4. Un registro solo puede emparejarse una vez. Ante candidatos multiples, el emparejamiento
   debe elegir primero el identificador prioritario y luego los campos de la clave compuesta.
5. El emparejamiento compuesto solo puede usarse cuando todos los campos necesarios sean
   no nulos y esten validados.

### Clasificacion

- **CONCILIADA**: existe un emparejamiento uno a uno y los estados son equivalentes.
- **DISCREPANTE**: existe emparejamiento uno a uno, pero difieren uno o mas campos
  comparables, como monto, moneda, cuenta, fecha, operacion o estado.
- **SOLO_CORE**: existe en el core y no tiene registro correspondiente digital.
- **SOLO_DIGITAL**: existe en el canal digital y no tiene registro correspondiente core.
- **SOLO_REVERSO**: se aplica solo cuando una reversa existe en una fuente y no tiene
  contrapartida compatible en la otra.
- **DATOS_INVALIDOS**: la fila no pudo ser validada o normalizada.

Una discrepancia de estado entre aprobada y rechazada, por ejemplo, nunca se considera
una coincidencia automatica.

### Estados y reversos

- Una operacion aprobada se considera comparable solo con otra operacion aprobada.
- Un reverso solo puede emparejarse con otro reverso compatible o con la transaccion
  original anulada, segun la informacion disponible en las fuentes.
- Si una transaccion original y su reverso tienen la misma cuenta y moneda, el monto del
  reverso no debe sumarse dos veces al resultado agregado.
- Las transacciones rechazadas se incluyen en la conciliacion solo cuando ambos sistemas
  las reportan segun el alcance acordado; no deben aparecer como faltantes por omision
  preexistente del canal.
- Los estados pendientes pueden clasificarse como discrepantes o pendientes de cierre,
  pero no como conciliados hasta alcanzar un estado final comparable.

### Agregados

- La salida debe calcular, por fuente y por moneda:
  cantidad de transacciones, monto total aprobado, cantidad aprobada, monto total
  rechazado y cantidad rechazada.
- Los resultados deben calcularse sobre la transaccion original, sin contar dos veces
  reversos ni duplicados.
- Las diferencias entre fuentes deben mostrarse por moneda y por tipo de operacion.
- Todas las diferencias de monto deben preservarse con exactitud decimal.

## Salidas

### Resumen diario

La salida debe contener como minimo:

- `fecha_conciliacion`
- `fecha_ejecucion`
- `hora_ejecucion`
- `estado_general`: `CONCILIADA`, `CON_OBSERVACIONES` o `FALLIDA`
- Cantidades totales por categoria:
  `CONCILIADA`, `DISCREPANTE`, `SOLO_CORE`, `SOLO_DIGITAL`,
  `SOLO_REVERSO` y `DATOS_INVALIDOS`
- Monto total por categoria y moneda
- Cantidad de registros evaluados de cada fuente
- Indicadores de archivos o datasets procesados

`estado_general` debe ser `CONCILIADA` cuando no existan observaciones ni registros
invalidos; `CON_OBSERVACIONES` cuando existan diferencias controlables o datos invalidos;
y `FALLIDA` cuando no pueda completarse el procesamiento requerido.

### Detalle de conciliacion

Debe producir una fila por transaccion o par encontrado, con al menos:

- `fecha_conciliacion`
- Identificador core
- Identificador digital
- Cuenta enmascarada
- Fecha, monto, moneda, estado y operacion normalizados de cada fuente
- `clasificacion`
- `diferencia_monto`
- `descripcion_diferencia`
- Identificador estable de ejecucion o lote

Las cuentas visibles deben mostrar solo los ultimos cuatro digitos. Los identificadores
tambien pueden considerarse sensibles y solo deben mostrarse cuando sean necesarios para
la trazabilidad.

### Excepciones y auditoria

Debe generar una salida separada para datos invalidos y excepciones tecnicas que incluya:

- origen
- nombre o indice del registro
- campo o motivo de falla
- lote o ejecucion
- nivel de severidad
- descripcion sin datos completos de cuenta

La corrida debe registrar inicio, fin, origen de los datos, fecha operativa, cantidad de
filas entrada y salida, y resultado. Ante una falla, debe conservar los datos y errores
de auditoria necesarios para determinar la causa sin exponer secretos.

## Idempotencia y procesamiento

- Ejecutar nuevamente la misma fecha operativa con las mismas entradas debe producir el
  mismo resultado y las mismas cantidades.
- Una reejecucion no debe crear filas duplicadas ni sobrescribir historico sin
  identificacion explicita del lote.
- Si existe un lote previo para la misma fecha operativa y conjunto de entradas, el
  sistema puede reutilizarlo o rechazar la reejecucion, pero debe informar el resultado
  sin dejar ambiguedad.
- La salida debe permitir rastrear su lote, aun cuando se genere en formato tabular.

## Criterios de aceptacion

1. Dado un dia sin diferencias, la cantidad de conciliadas debe ser igual al total de
   transacciones validas de ambas fuentes y el estado general debe ser `CONCILIADA`.
2. Dada una transaccion presente solo en el core, el detalle debe clasificarse
   `SOLO_CORE`, con la cuenta enmascarada y sin exponer el numero completo.
3. Dada una transaccion presente solo en el canal digital, el detalle debe clasificarse
   `SOLO_DIGITAL`.
4. Dada una misma transaccion con diferente monto, moneda, cuenta, fecha, estado u
   operacion, el detalle debe clasificarse `DISCREPANTE` y describir el campo afectado.
5. Una transaccion emparejada por identificador no debe emparejarse de nuevo por la clave
   compuesta ni producir registros duplicados.
6. Las diferencias por moneda no deben mezclarse ni sumarse como si fueran equivalentes.
7. Una transaccion negativa con operacion `REVERSO` debe contabilizarse segun las reglas
   de reversos y no como saldo positivo o negativo independiente.
8. Los datos invalidos deben aparecer en la salida de excepciones y no abortar el resto
   de la corrida.
9. Si falta una entrada obligatoria o no puede abrirse, la corrida debe terminar con
   estado `FALLIDA`, sin generar resumen parcial como resultado final.
10. Ejecutar dos veces la misma entrada debe cumplir idempotencia y no producir conteos
    duplicados.
11. Toda cuenta debe aparecer enmascarada en logs y reportes visibles.
12. Los montos deben conservar precision decimal y la diferencia debe calcularse en la
    moneda original.

## Casos borde

| Caso | Resultado esperado |
|---|---|
| Ambas fuentes vacias para la fecha operativa | Ejecucion correcta; todas las cantidades son cero y estado `CONCILIADA`, salvo que la fuente haya confirmado que no contiene datos por ausencia temporal. |
| Fecha operativa fuera de rango o invalida | Ejecucion `FALLIDA`; no procesar datos. |
| Una cuenta contiene menos de cuatro caracteres | Mostrar `****` o conservar el formato seguro que deje visibles como maximo los ultimos cuatro caracteres. |
| Cuenta nula o vacia | Registrar como dato invalido y enmascarar como `****`. |
| Dos transacciones digitales apuntan al mismo `core_id` | Emparejar como maximo una; las restantes quedan `SOLO_DIGITAL` o como excepcion de duplicado. |
| Dos transacciones del core apuntan al mismo identificador digital | Emparejar como maximo una; las restantes quedan `SOLO_CORE` o como excepcion de duplicado. |
| Monto cero | Se considera valido si la operacion y el estado tambien lo son; se compara normalmente. |
| Monto negativo sin tipo reverso | Incluir como dato valido solo si la fuente lo admite; mostrarlo con su signo y clasificar segun las reglas de operacion. |
| Moneda en minusculas o con espacios | Normalizar antes de comparar. |
| Diferencia menor por separacion decimal o redondeo | No redondear antes de emparejar; comparar segun la precision configurada y registrar diferencias exactas. |
| Fecha con hora y zona horaria distintas | Convertir a la zona operativa antes de determinar pertenencia y comparar fecha normalizada. |
| Una transaccion cae fuera de la fecha por zona horaria | Excluirla del lote si no pertenece a la fecha operativa configurada. |
| Estado desconocido | Clasificar como dato invalido o discrepante, segun la fase donde se detecte; no conciliarlo automaticamente. |
| Campo obligatorio ausente | Incluirlo en `DATOS_INVALIDOS` y continuar con el resto de registros. |
| Archivo con fila parcialmente incompleta | Procesar los campos validos disponibles y registrar la fila como dato invalido si impide emparejar. |
| Archivo duplicado dentro de la misma fuente | Detectar y retirar duplicados; conservar una excepcion de auditoria para el registro repetido. |
| Reverso sin transaccion original | Clasificar como `SOLO_REVERSO` o `SOLO_DIGITAL`/`SOLO_CORE` segun su origen. |
| Reverso posterior a la fecha operativa | No formar parte del lote hasta que la fecha operativa incluya el reverso. |
| Transaccion rechazada reportada solo por el canal | No se considera necesariamente falta core si el alcance excluye rechazos digitales; el mapeo de alcance debe decidirlo y documentarlo. |
| Una fuente no confirma ausencia o presencia de datos | Registrar fallida o observada segun el nivel de integridad acordado; no asumir que una fuente vacia significa cero transacciones. |

## Reglas de integridad y seguridad

- No registrar cuentas completas en logs, reportes o mensajes de excepcion.
- Validar tamanos y formatos antes de cargar entradas masivas.
- Mantener trazabilidad entre resultado y registro original sin exponer datos sensibles.
- No incluir secretos, rutas privadas ni credenciales en la salida.
- La corrida debe permitir reproducir resultados a partir de las entradas, parametros y
  version de reglas del lote.
