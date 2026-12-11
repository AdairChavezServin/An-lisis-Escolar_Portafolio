# Diseño e implementación de un Sistema de Control Académico en SQLite

**Documento teórico y metodológico · Proyecto 3 del portafolio de ciencia de datos**

Autor: Adair Chávez Servín, Universidad Michoacana de San Nicolás de Hidalgo

Diciembre de 2026

## Resumen

Este proyecto diseña e implementa una base de datos relacional que modela el control académico de una carrera universitaria: estudiantes, profesores, plan de estudios con seriación de materias, grupos por periodo, inscripciones y calificaciones. El esquema, de 10 tablas, se normaliza hasta tercera forma normal y hace cumplir las reglas de negocio dentro de la propia base de datos mediante claves foráneas, restricciones `CHECK` y dos *triggers*. Sobre el modelo se construyen 4 vistas y 20 consultas analíticas (agregaciones, funciones de ventana y consultas recursivas), se mide el efecto de los índices con `EXPLAIN QUERY PLAN` y se demuestra el manejo de transacciones con `COMMIT`, `ROLLBACK` y `SAVEPOINT`. Con los datos de ejemplo, el análisis permite identificar la materia con mayor reprobación (Cálculo diferencial, 44.1%) y observar que los estudiantes dados de baja reprobaron 32.9% de sus materias, contra 9.8% de los activos.

## 1. El porqué: problema y contexto

El control académico de una institución genera información que se relaciona entre sí: quién estudia qué carrera, qué materias existen y cuáles dependen de otras, qué profesor imparte cada grupo en cada periodo y qué calificaciones obtuvo cada estudiante. Cuando esta información se lleva en hojas de cálculo separadas aparecen problemas conocidos:

- **Redundancia:** el mismo dato (por ejemplo, el nombre de una materia) se repite en muchos lugares y puede quedar inconsistente.
- **Anomalías de actualización:** cambiar un dato exige modificarlo en varios sitios.
- **Reglas que nadie hace cumplir:** nada impide inscribir a un estudiante sin haber aprobado el requisito, sobrepasar el cupo de un grupo o inscribir a alguien que ya causó baja.
- **Análisis lento y propenso a errores:** obtener, por ejemplo, el porcentaje de reprobación por materia obliga a combinar archivos a mano.

Un sistema de gestión de bases de datos relacional resuelve estos problemas al almacenar cada hecho una sola vez, relacionar las tablas mediante claves y hacer cumplir las reglas de forma automática, sin depender de que cada usuario las recuerde.

## 2. El para qué: objetivo e impacto

### 2.1 Objetivo general

Diseñar, implementar y analizar una base de datos relacional en SQLite que registre la operación académica de una carrera y garantice la consistencia de sus datos.

### 2.2 Objetivos específicos

1. Modelar las entidades y relaciones del control académico y llevar el diseño a tercera forma normal.
2. Hacer cumplir reglas de negocio (seriación, cupo, estatus del estudiante) dentro de la base de datos.
3. Construir vistas y consultas que permitan detectar materias problemáticas, estudiantes en riesgo y patrones de deserción.
4. Evaluar el efecto de los índices sobre los planes de ejecución.
5. Demostrar el manejo de transacciones y la recuperación ante errores.

### 2.3 Impacto esperado

Una base así permite a una coordinación académica pasar de preguntar "¿cuántos reprobaron?" a responder preguntas de decisión: qué materias son cuellos de botella en la seriación, qué estudiantes conviene atender primero, si el desempeño por profesor o por periodo cambia con el tiempo, y qué señales anteceden a una baja. Además, el proyecto demuestra competencias de modelado de datos, SQL avanzado y diseño de integridad, que son habilidades centrales para un perfil de análisis de datos.

## 3. El cómo: fundamento teórico y metodología

### 3.1 El modelo relacional

El modelo relacional, propuesto por Codd (1970), representa los datos como relaciones (tablas) formadas por filas (tuplas) y columnas (atributos). Sus conceptos clave son:

- **Clave primaria:** atributo o conjunto de atributos que identifica de forma única cada fila.
- **Clave foránea:** atributo que referencia la clave primaria de otra tabla y expresa una relación entre entidades.
- **Integridad referencial:** toda clave foránea debe apuntar a una fila existente (o ser nula, si se permite).
- **Álgebra relacional:** selección, proyección, unión y combinación (*join*) son las operaciones sobre las que se construye SQL.

### 3.2 Diseño: modelo entidad-relación

Las entidades del dominio y sus relaciones son:

| Relación | Cardinalidad | Cómo se implementa |
| --- | --- | --- |
| Departamento – Carrera | 1 a N | `carrera.id_departamento` |
| Departamento – Profesor | 1 a N | `profesor.id_departamento` |
| Carrera – Estudiante | 1 a N | `estudiante.id_carrera` |
| Carrera – Materia | 1 a N | `materia.id_carrera` |
| Materia – Materia (seriación) | N a M reflexiva | tabla `materia_requisito` |
| Materia – Grupo | 1 a N | `grupo.id_materia` |
| Profesor – Grupo | 1 a N | `grupo.id_profesor` |
| Periodo – Grupo | 1 a N | `grupo.id_periodo` |
| Estudiante – Grupo | N a M | tabla `inscripcion` |
| Inscripción – Calificación | 1 a N | `calificacion.id_inscripcion` |

Dos decisiones de diseño merecen explicación:

- **`grupo` como entidad propia.** Una materia se imparte en muchos periodos, con distintos profesores y varios grupos por periodo. Modelar el grupo (materia + profesor + periodo + clave) evita repetir esos datos en cada inscripción.
- **`inscripcion` y `calificacion` separadas.** Una inscripción representa que el estudiante cursó un grupo; sus evaluaciones (parcial 1, parcial 2 y final) son varias filas en `calificacion`. Así el esquema no necesita columnas repetidas ni valores nulos para evaluaciones que aún no existen.

### 3.3 Normalización

La normalización organiza los datos para eliminar redundancia y anomalías (Elmasri y Navathe, 2016). Se dice que una relación está en:

- **Primera forma normal (1FN):** todos los atributos son atómicos y no hay grupos repetidos.
- **Segunda forma normal (2FN):** está en 1FN y cada atributo no clave depende de toda la clave, no de una parte.
- **Tercera forma normal (3FN):** está en 2FN y ningún atributo no clave depende de otro atributo no clave (no hay dependencias transitivas).

El esquema cumple 3FN. Por ejemplo, el nombre de la carrera no se guarda en `estudiante`, sino que se obtiene por la clave foránea `id_carrera`; el nombre del profesor no se repite en `grupo`; y las calificaciones no se almacenan como columnas `parcial1`, `parcial2`, `final` sino como filas, lo que cumple 1FN y facilita agregar nuevos tipos de evaluación. Los valores derivados, como el promedio de un estudiante o el porcentaje de reprobación de una materia, **no se almacenan**: se calculan en vistas, de modo que nunca quedan desactualizados.

### 3.4 Integridad de datos

La integridad se hace cumplir en la base de datos y no solo en la aplicación, porque así vale para cualquier forma de acceso.

**Restricciones declarativas:**

- `PRIMARY KEY` y `FOREIGN KEY` (con `PRAGMA foreign_keys = ON`, porque SQLite no las activa por defecto). Se usa `ON DELETE RESTRICT` para impedir borrar datos de los que otros dependen, y `ON DELETE CASCADE` donde la dependencia es total (las calificaciones de una inscripción).
- `UNIQUE`: matrícula y correo únicos; una sola calificación por tipo y por inscripción; imposibilidad de inscribirse dos veces al mismo grupo.
- `CHECK`: calificaciones entre 0 y 10, créditos entre 1 y 12, semestres entre 1 y 14, formato básico de correo, y la regla `(estatus = 'baja') = (fecha_baja IS NOT NULL)`, que obliga a que toda baja tenga fecha y solo las bajas la tengan.

**Triggers.** Algunas reglas dependen de otras tablas y no pueden expresarse con un `CHECK`. Para ellas se usan *triggers* `BEFORE INSERT` que abortan la operación con `RAISE(ABORT, ...)`:

- `trg_requisito_semestre`: un requisito debe pertenecer a un semestre estrictamente anterior al de la materia. Esta regla garantiza que la seriación no tenga ciclos: si cada requisito está en un semestre menor, seguir la cadena de requisitos produce una secuencia estrictamente decreciente de números enteros positivos, que no puede cerrarse sobre sí misma.
- `trg_inscripcion_validar`: antes de inscribir, comprueba que (a) el estudiante esté activo, (b) el grupo tenga cupo, (c) la materia no haya sido aprobada antes y (d) todos los requisitos de la materia estén aprobados con una calificación final de al menos 6.0.

### 3.5 Consultas analíticas

Las vistas encapsulan consultas complejas para reutilizarlas: `v_historial` (una fila por materia cursada con su calificación final), `v_promedio_estudiante`, `v_reprobacion_materia` y `v_estudiantes_riesgo`. Las 20 consultas (C01 a C20) emplean las siguientes técnicas:

- **Agregación y agrupación** (`GROUP BY`, `HAVING`, agregados condicionales) para resumir por generación, semestre o profesor.
- **Funciones de ventana** (`RANK() OVER`, `PARTITION BY`, `LAG`) para clasificar estudiantes por promedio ponderado por créditos, por generación, y para medir el cambio del promedio entre periodos sin perder el detalle de las filas.
- **Expresiones de tabla comunes recursivas** (`WITH RECURSIVE`) para recorrer la seriación. Obtienen la cadena completa de requisitos de una materia y el número de materias que dependen, directa o indirectamente, de cada una. Equivalen al cálculo de la cerradura transitiva de la relación de seriación.
- **Subconsultas correlacionadas y `NOT EXISTS`** para preguntas del tipo "materias que el estudiante aún no aprueba y cuyos requisitos sí aprobó", que se resuelven con doble negación.
- **`LEFT JOIN`** para incluir también a los profesores sin grupo.

### 3.6 Índices y optimización

Un índice es una estructura auxiliar, en SQLite un árbol B, que permite localizar filas sin recorrer toda la tabla. Su costo es espacio y mayor trabajo en cada escritura, por lo que se crean sobre las columnas usadas en uniones y filtros. El comando `EXPLAIN QUERY PLAN` muestra la estrategia del optimizador: `SCAN` indica recorrido de la tabla y `SEARCH` indica búsqueda mediante un índice (SQLite, s. f.).

Se crearon índices sobre las claves foráneas más usadas (`inscripcion(id_grupo)`, `grupo(id_materia)`, `grupo(id_profesor)`, `grupo(id_periodo)`, entre otros) y sobre `calificacion(tipo_evaluacion, id_inscripcion, valor)` para acelerar el cálculo de calificaciones finales. Al final se ejecuta `ANALYZE` para actualizar las estadísticas que usa el optimizador.

### 3.7 Transacciones y propiedades ACID

Una transacción es un conjunto de operaciones que se ejecuta como una unidad. Las propiedades ACID garantizan que sea **atómica** (se aplica completa o no se aplica), **consistente** (lleva la base de un estado válido a otro), **aislada** (no interfiere con otras) y **durable** (lo confirmado persiste) (Silberschatz, Korth y Sudarshan, 2019). SQLite es una base de datos transaccional que cumple estas propiedades.

El proyecto demuestra tres mecanismos:

- **`COMMIT`:** confirma una inscripción junto con su primera calificación en un solo bloque.
- **`ROLLBACK`:** se sube temporalmente a 10 la calificación final de un grupo completo, el promedio dentro de la transacción es 10.0 y, tras deshacer, vuelve a 6.35.
- **`SAVEPOINT`:** dentro de una transacción se conserva un ajuste legítimo y se deshace solo un error de captura posterior, con `ROLLBACK TO`.

### 3.8 Procedimiento paso a paso

1. Identificar entidades, atributos y reglas de negocio del control académico.
2. Diseñar el modelo entidad-relación y llevarlo a tablas normalizadas hasta 3FN.
3. Crear el esquema con claves, restricciones `CHECK`, `UNIQUE` y claves foráneas.
4. Implementar los *triggers* de seriación e inscripción.
5. Poblar la base con datos de ejemplo coherentes con el plan de estudios (14 profesores, 30 estudiantes de cinco generaciones, 45 materias, 9 periodos).
6. Verificar las reglas con pruebas de integridad, incluidas pruebas que deben fallar.
7. Crear vistas y ejecutar las 20 consultas analíticas.
8. Crear índices y comparar los planes de ejecución antes y después.
9. Demostrar transacciones, *rollback* y *savepoint*.

## 4. Resultados

### 4.1 Contenido de la base

Los datos son de ejemplo (ficticios) y modelan la carrera *Actuaría y Ciencia de Datos*, de 9 semestres, 45 materias y 288 créditos.

| Tabla | Filas |
| --- | --- |
| departamento | 1 |
| carrera | 1 |
| profesor | 14 |
| estudiante | 30 |
| materia | 45 |
| materia\_requisito | 26 |
| periodo | 9 |
| grupo | 139 |
| inscripcion | 762 |
| calificacion | 2,161 |

### 4.2 Pruebas de integridad

Se verificó que la base rechaza los datos inválidos. Todas las sentencias inválidas fueron rechazadas, y las verificaciones de consistencia arrojaron 0 casos:

| Prueba | Resultado |
| --- | --- |
| Requisito de semestre igual o posterior | Rechazado por el trigger |
| Inscripción sin requisitos aprobados | Rechazada ("Faltan requisitos por aprobar") |
| Inscripción de un estudiante dado de baja | Rechazada ("El estudiante no esta activo") |
| Inscripción repetida al mismo grupo | Rechazada por la restricción `UNIQUE` |
| Inscripciones a materias ya aprobadas | 0 casos |
| Grupos con más inscritos que su cupo | 0 casos |
| Atomicidad: un `INSERT` válido seguido de uno inválido | El `ROLLBACK` deja el conteo igual (6 antes y 6 después) |

### 4.3 Hallazgos del análisis

- **Materia con mayor reprobación:** Cálculo diferencial, con 44.1% (15 de 34 cursadas). Le siguen Derecho mercantil y contabilidad de sociedades mercantiles (27.3%), Álgebra 1 (25.9%) y Cálculo integral (23.8%).
- **Por semestre del plan:** el primer semestre tiene la mayor reprobación (22.0%), frente a 11.5% del segundo.
- **Deserción:** los 5 estudiantes dados de baja reprobaron 32.9% de sus materias, contra 9.8% de los 19 estudiantes activos con historial, y su promedio fue 6.35 contra 7.35.
- **Recuperación:** de 96 calificaciones con primer parcial reprobado, 51 (53.1%) terminaron aprobando.
- **Distribución de calificaciones finales** (637 en total): 12.9% reprobado, 26.8% entre 6.0 y 6.9, 31.6% entre 7.0 y 7.9, 25.6% entre 8.0 y 8.9 y 3.1% de 9.0 a 10.
- **Cuellos de botella de la seriación:** Programación 1 y Análisis financiero son requisito, directo o indirecto, de 5 materias cada una.

### 4.4 Efecto de los índices

Con `EXPLAIN QUERY PLAN` se observó que la consulta de inscritos por grupo pasó de recorrer el índice automático de la tabla (`SCAN`) a buscar directamente por `idx_inscripcion_grupo` (`SEARCH`), y que la consulta de grupos por periodo pasó a usar `idx_grupo_periodo`. Con solo 762 inscripciones la diferencia de tiempo no es apreciable, por lo que la mejora se documenta a través del plan de ejecución y no de tiempos medidos.

## 5. Interpretación y conclusiones

1. **Las reglas de negocio quedan garantizadas por la base y no por quien captura.** Las pruebas muestran que no es posible inscribir a un estudiante sin cumplir la seriación, sobrepasar el cupo o inscribir a una persona dada de baja.
2. **El diseño normalizado evita redundancia.** Cada hecho se guarda una vez, y los valores derivados se calculan en vistas.
3. **El análisis es consistente con la lógica del plan.** Las materias con mayor reprobación se concentran en los primeros semestres y en las asignaturas que son requisito de muchas otras. Esa combinación es la que hace costoso reprobarlas, porque retrasa toda la trayectoria.
4. **Hay una asociación entre reprobar y causar baja** en los datos de ejemplo. Una coordinación podría usar `v_estudiantes_riesgo` como lista de seguimiento.
5. **SQLite es adecuado para este alcance**: no requiere servidor, cumple las propiedades ACID y permite distribuir el proyecto como un solo archivo.

## 6. Limitaciones

- **Datos ficticios y pocos.** Con 30 estudiantes de una sola carrera, las cifras ilustran el análisis y no permiten generalizar. La asociación entre baja y reprobación se basa en solo 5 bajas y no es evidencia causal.
- **Triggers solo en inserciones.** Las validaciones de inscripción y de seriación se ejecutan en `INSERT`. Una modificación posterior con `UPDATE` podría saltarlas, por lo que habría que agregar *triggers* equivalentes.
- **Cupo y concurrencia.** SQLite permite un solo escritor a la vez. En un sistema con muchos usuarios simultáneos convendría un servidor como PostgreSQL, que ofrece control de concurrencia más fino.
- **Alcance del modelo.** No incluye horarios, salones, convocatorias extraordinarias ni límites de créditos por semestre.
- **Parámetros fijos.** La calificación aprobatoria (6.0) está escrita en las reglas y las vistas; sería preferible guardarla como parámetro de configuración.

## 7. Trabajo futuro

- Agregar *triggers* para `UPDATE` y para impedir modificar calificaciones ya cerradas.
- Incorporar más carreras y una tabla de bitácora de cambios.
- Conectar la base con Python o Power BI para construir un tablero de seguimiento.
- Reemplazar la calificación aprobatoria fija por un parámetro.
- Migrar a PostgreSQL y comparar el comportamiento con varios usuarios.

## Referencias

- Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM*, 13(6), 377–387.
- Elmasri, R. y Navathe, S. B. (2016). *Fundamentals of Database Systems* (7.ª ed.). Pearson.
- Silberschatz, A., Korth, H. F. y Sudarshan, S. (2019). *Database System Concepts* (7.ª ed.). McGraw-Hill.
- SQLite. (s. f.). *SQLite documentation* \[documentación en línea\]. https://www.sqlite.org/docs.html
