# # Sistema de Control Académico en SQLite

Base de datos relacional que modela el control académico de una carrera universitaria: estudiantes, profesores, plan de estudios con seriación, grupos, inscripciones y calificaciones. Incluye reglas de integridad aplicadas con restricciones y *triggers*, vistas analíticas, 20 consultas de análisis, optimización con índices y manejo de transacciones.

> Proyecto 3 de 3 de mi portafolio de ciencia de datos. Perfil: [enlace a tu perfil de GitHub]

## Resumen ejecutivo

- **Problema:** una institución necesita registrar su operación académica y detectar a tiempo qué materias y qué estudiantes presentan problemas, sin permitir datos inconsistentes (inscribir a alguien sin cumplir la seriación, sobrepasar el cupo de un grupo, etc.).
- **Solución:** un esquema normalizado de 10 tablas en SQLite con claves foráneas, restricciones `CHECK` y dos triggers que hacen cumplir las reglas de negocio.
- **Análisis:** 4 vistas y 20 consultas (agregaciones, funciones de ventana, CTE recursivas, subconsultas correlacionadas) para estudiar reprobación, desempeño docente, avance de créditos y deserción.
- **Rendimiento y consistencia:** índices verificados con `EXPLAIN QUERY PLAN` y demostración de `COMMIT`, `ROLLBACK` y `SAVEPOINT`.

## Contenido de la base

La carrera modelada es *Actuaría y Ciencia de Datos* (9 semestres, 45 materias, 288 créditos). **Los datos son de ejemplo (ficticios)**.

| Tabla | Filas |
|---|---|
| departamento | 1 |
| carrera | 1 |
| profesor | 14 |
| estudiante | 30 |
| materia | 45 |
| materia_requisito | 26 |
| periodo | 9 (2022-B a 2026-B) |
| grupo | 139 |
| inscripcion | 762 |
| calificacion | 2,161 |

Después de ejecutar el script completo quedan 763 inscripciones y 2,162 calificaciones, porque la sección de transacciones agrega una inscripción de demostración.

## Diseño

Las relaciones principales son:

```
departamento ─< carrera ─< estudiante
departamento ─< profesor
carrera ─< materia >─< materia (seriación: materia_requisito)
materia ─< grupo >─ profesor
periodo ─< grupo ─< inscripcion >─ estudiante
inscripcion ─< calificacion (parcial1, parcial2, final)
```

**Reglas de integridad:**

- Claves foráneas activadas (`PRAGMA foreign_keys = ON`) con `ON DELETE RESTRICT` o `CASCADE` según el caso.
- Restricciones `CHECK`: calificaciones entre 0 y 10, créditos entre 1 y 12, formato de correo, longitud de textos, y que toda baja tenga fecha de baja (y solo las bajas).
- Restricciones `UNIQUE`: matrícula, correo, una calificación por tipo y por inscripción, y no inscribirse dos veces al mismo grupo.
- **Trigger `trg_requisito_semestre`:** un requisito debe pertenecer a un semestre anterior, lo que impide ciclos en la seriación.
- **Trigger `trg_inscripcion_validar`:** rechaza una inscripción si el estudiante no está activo, si el grupo no tiene cupo, si la materia ya fue aprobada o si faltan requisitos por aprobar.

## Vistas

| Vista | Qué muestra |
|---|---|
| `v_historial` | Una fila por materia cursada con su calificación final |
| `v_promedio_estudiante` | Materias cursadas, reprobadas y promedio por estudiante |
| `v_reprobacion_materia` | Porcentaje de reprobación y promedio por materia |
| `v_estudiantes_riesgo` | Estudiantes activos con reprobaciones o promedio bajo |

## Algunos resultados

- **Materia más difícil:** Cálculo diferencial, con 44.1% de reprobación (15 de 34 cursadas), seguida de Derecho mercantil (27.3%), Álgebra 1 (25.9%) y Cálculo integral (23.8%).
- **Primer semestre:** es el de mayor reprobación (22.0%), frente a 11.5% en el segundo.
- **Deserción:** los 5 estudiantes dados de baja reprobaron el 32.9% de sus materias, contra 9.8% de los activos, y su promedio fue 6.35 contra 7.35.
- **Recuperación:** de las calificaciones con primer parcial reprobado, el 53.1% terminó aprobando (51 de 96).
- **Distribución de finales:** 12.9% reprobado, 26.8% entre 6.0 y 6.9, 31.6% entre 7.0 y 7.9, 25.6% entre 8.0 y 8.9 y 3.1% de 9.0 a 10.
- **Cuellos de botella de seriación:** Programación 1 y Análisis financiero son requisito, directo o indirecto, de 5 materias cada una.
- **Índices:** las consultas por grupo y por periodo pasaron de recorrer la tabla completa (`SCAN`) a buscar por índice (`SEARCH`).

Son datos de ejemplo y con pocos estudiantes, por lo que estas cifras ilustran el análisis y no permiten generalizar.

## Pruebas de integridad

El script incluye pruebas que **fallan a propósito** para demostrar que las reglas funcionan. Al ejecutarlo se rechazan 5 sentencias:

| Prueba | Mensaje de rechazo |
|---|---|
| Requisito de semestre igual o posterior | El requisito debe ser de un semestre anterior a la materia |
| Inscripción sin requisitos aprobados | Faltan requisitos por aprobar |
| Inscripción de un estudiante dado de baja | El estudiante no esta activo |
| Inscripción repetida | UNIQUE constraint failed |
| Atomicidad: un `INSERT` válido seguido de uno inválido | Faltan requisitos por aprobar, y el `ROLLBACK` deja el conteo igual (6 antes y 6 después) |

También se verifica que hay 0 inscripciones a materias ya aprobadas y 0 grupos con sobrecupo.

## Estructura del repositorio

```
control-academico/
├── README.md
│   └── Trabajo_Final.sql      # esquema, datos, triggers, vistas, consultas, índices, transacciones
│   └── crear_base.py          # crea control_academico.db a partir del script SQL
│   └── Trabajo Final.pdf
└── control_academico.db       # se genera al ejecutar
```

## Requisitos

- Python 3.8 o superior (el módulo `sqlite3` ya viene incluido). No hay que instalar nada más.
- Opcional: [DB Browser for SQLite](https://sqlitebrowser.org/) para explorar la base de forma visual.
- Se probó con SQLite 3.45.

## Cómo ejecutarlo

1. Clona el repositorio:

   ```
   git clone https://github.com/AdairChavezServin/control-academico.git
   cd control-academico
   ```

2. Crea la base de datos desde la raíz del proyecto:

   ```
   py src/crear_base.py
   ```

   En macOS o Linux: `python3 src/crear_base.py`.

3. Se imprime el número de filas de cada tabla y la lista de las 5 sentencias rechazadas a propósito. Se genera el archivo `control_academico.db`.

4. Explora los resultados abriendo `control_academico.db` en DB Browser for SQLite, o con Python:

   ```
   py -c "import sqlite3; c = sqlite3.connect('control_academico.db'); print(c.execute('SELECT * FROM v_estudiantes_riesgo').fetchall())"
   ```

5. Para correr las consultas una por una, abre `sql/Trabajo_Final.sql` en tu editor y ejecuta la sección que quieras (están numeradas de C01 a C20) sobre `control_academico.db`.

> **Nota:** no uses `executescript()` ni ejecutes el archivo completo de un solo golpe en una herramienta que se detenga ante el primer error, porque las pruebas de integridad se rechazan a propósito. El script `crear_base.py` ya lo maneja.

## Limitaciones

- Los datos son ficticios y de una sola carrera con 30 estudiantes, por lo que no representan una institución real.
- El modelo no incluye horarios, salones, convocatorias extraordinarias ni cargas de créditos máximas por semestre.
- SQLite es adecuado para un proyecto académico, pero una operación con muchos usuarios simultáneos requeriría un servidor como PostgreSQL.

## Autor

Adair Chávez Servín, Universidad Michoacana de San Nicolás de Hidalgo

[Tu nombre] · [Tu universidad] · [Tu correo o LinkedIn]
