# Proyecto Final SOBUSA

Pronóstico espacio-temporal de la demanda de pasajeros de SOBUSA (rutas 2, 16 y 21 de Barranquilla y Soledad) y su uso en la operación: simulador, redespacho, cascada y dashboard.

| Archivo | Qué es |
|---|---|
| `jbook_sobusa_singlepage/ARQUITECTURA_Y_FLUJO.md` | Diagrama de flujo completo (Mermaid) y explicación de cada nodo: datos → ETL → EDA → modelo → Dash y callbacks |
| `jbook_sobusa_singlepage/ProyectoFinalSobusa.ipynb` | Documento maestro del Jupyter Book: contexto, arquitectura, dashboard y el notebook final completo con sus salidas |
| `jbook_sobusa_singlepage/_build/html/ProyectoFinalSobusa.html` | El Jupyter Book compilado: una sola página |
| `jbook_sobusa_singlepage/ProyectoFinalSobusa_FuenteUnica_NotebookLM.md` (y `.html`) | Todo en un solo archivo de texto (código, tablas en Markdown, salidas) para cargar en NotebookLM |

Para compilar de nuevo: `jupyter-book build jbook_sobusa_singlepage` (Jupyter Book 1.x + sphinxcontrib-mermaid).

Copia censurada: no contiene el servidor ni el usuario de la base de datos, nombres de usuario o de equipo, contraseñas, claves de API ni datos crudos.
