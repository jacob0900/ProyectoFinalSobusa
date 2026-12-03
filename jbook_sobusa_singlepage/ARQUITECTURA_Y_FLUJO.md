# SOBUSA · Arquitectura y flujo del proyecto (de los datos al dashboard)

Proyecto: **pronóstico espacio-temporal de la demanda de pasajeros** de SOBUSA, en las rutas 2, 16 y 21 de Barranquilla y Soledad, y su uso en la operación: simulador, redespacho, cascada y dashboard.

- **Fuente de esta auditoría:** la carpeta del proyecto `sobusafinal/`, con 55 notebooks, 373 scripts `.py`, 1.440 CSV y 2.468 Parquet.
- **Cifras:** todas salen de las salidas guardadas del proyecto. Las de cada etapa están en sus notebooks `subfase_*.ipynb` y en `CLAUDE.md`.
- **Copia censurada:** no aparecen el servidor de la base, su usuario ni ningún dato personal.

---

## 1 · Diagrama de flujo completo

```mermaid
flowchart TD
  %% ============================== DATOS ==============================
  subgraph D["1 · Fuentes de datos"]
    direction TB
    D1[("PostgreSQL de SOBUSA (AWS RDS, solo lectura)<br/>progvehiculos: 564.837 viajes<br/>conteo_pasajeros_destino: 175,9 M lecturas, 41 GB<br/>rutas: 3 · vehiculos: 656")]
    D2[/"Calendarios<br/>festivos (Ley Emiliani), Carnaval,<br/>receso escolar (resoluciones SED 2023–2027)"/]
    D3[/"Externas<br/>Open-Meteo (lluvia horaria) · Google Routes (M11)<br/>OpenStreetMap (red vial) · eventos masivos (M10)"/]
    D4[/"Reportes de conductores por voz<br/>(M10: Whisper + extracción con LLM)"/]
  end

  %% ============================== ETL ==============================
  subgraph E["2 · Ingesta y ETL (Módulo 1 · e2c.1)"]
    direction TB
    E1["1.1 Inspección del esquema<br/>nulos, columnas constantes, integridad"]
    E2["1.2 Validez del viaje<br/>564.837 → 497.371 válidos (88,06 %)<br/>fuera: cancelados, fantasmas, tiempos y distancias incoherentes"]
    E3["1.3 Sensores<br/>flag_sensor_ok 92,65 %; carga a bordo<br/>carga_t = max(0, carga_t−1 + subidas − bajadas)"]
    E4["1.4 Imputación sin fuga<br/>1.069 viajes: mediana de los 28 días ANTERIORES<br/>ruta × hora × tipo de día"]
    E5[("Maestras<br/>tb_maestra_entrenamiento 497.371 × 47 (incluir_en_modelo 496.302)<br/>tb_despachos 561.427 salidas")]
    E6["e2c.1 Extracción por bloques<br/>WHERE idprogramacion = ANY(:ids)<br/>9 bloques (T1–T5 entrenamiento 2023–2024 · H1–H4 holdout 2025)"]
    E7["Ubicación de cada lectura en su segmento<br/>Viterbi del M10 (umbral 40 m)<br/>+ corrección de la salida de la terminal"]
    E8[("Panel Y ∈ ℝ^(386 × T)<br/>3.064.840 celdas = 386 segmentos × 397 días × 20 h<br/>ceros estructurales / observados / NaN separados")]
    E1 --> E2 --> E3 --> E4 --> E5
    E5 --> E6 --> E7 --> E8
  end

  %% ============================== EDA ==============================
  subgraph X["3 · EDA (Módulos 2–5 · e2c.2)"]
    direction TB
    X1["Target por viaje (M2)<br/>media 84,4 · mediana 82 · sobredispersión D = 14,8<br/>Tweedie p̂ = 1,40 (IC95 1,29–1,50)"]
    X2["Temporal (M3)<br/>serie ruta × 15 min · ADF/KPSS · ACF/PACF<br/>picos 6–7 h y 16–17 h"]
    X3["Espacial (M4)<br/>celdas de 250 m · KNN k = 6 · I de Moran 0,18"]
    X4["Multicolinealidad (M5)<br/>VIF, correlaciones Pearson/Spearman"]
    X5["e2c.2 a escala segmento × hora<br/>grafo KNN k = 8 (k = 2 da 41 componentes)<br/>I de Moran 0,193 (18/18 franjas) · ACF 24 h 0,53 / 168 h 0,56<br/>Tweedie p̂ = 1,12 · receso cambia la distribución matinal (p 0,001)"]
    X1 --> X2 --> X3 --> X4 --> X5
  end

  %% ============================== MODELO ==============================
  subgraph M["4 · Modelado"]
    direction TB
    subgraph M_E1["Entregable 1 · por viaje (M6–M8, e1c)"]
      M1["6.0 Decisiones: emisión 04:00<br/>L ≥ ⌈(lead + 15 + D_max)/15⌉, D_max = 353,4 min<br/>rezagos {96, 192, 672, 1344} × 15 min"]
      M2["6.1–6.3 Features por viaje + lag entre rutas<br/>auditoría de fuga A1–A7"]
      M3["7.1–7.3 LightGBM Tweedie<br/>walk-forward purgado · Optuna 90 trials · 311 rondas fijas<br/>holdout 2025: 2,503 vs línea base 2,929 (−14,5 %)"]
      M4["8.1–8.3 Residuos · TreeSHAP · Diebold-Mariano (p cal. 0,041)"]
      M5["e1c: sin tendencia_meses + receso escolar<br/>holdout 2025: 2,248"]
      M1 --> M2 --> M3 --> M4 --> M5
    end
    subgraph M_E2C["Entregable 2 corregido · e2c (segmento × hora)"]
      N1["e2c.0 Reglas congeladas con hash<br/>nodo = segmento 500 m · 1 h · subidas por hora real"]
      N2["e2c.3 Features (67)<br/>rezagos propios {24, 48, 168, 336} h · medias ancladas<br/>lag espacial A_norm·Y (k = 8) · calendario · exposición planeada<br/>capa 04:00 = 35 desplegables · auditoría A1–A7 PASS"]
      N3["e2c.4 Validación walk-forward (P1–P4 + salto de año)<br/>líneas base (i) ingenua (ii) perfil (iii) simulador<br/>Poisson > Tweedie · Optuna 60 trials · 2.920 rondas"]
      N4["e2c.5 Holdout 2025 (evaluación única)<br/>devianza 1,460 vs 3,627 de (iii): −59,7 % · DM p 0,0001<br/>punta 6–9 h: −80 % · SHAP lag espacial 11,3 %"]
      N1 --> N2 --> N3 --> N4
    end
    subgraph M_OP["Módulos operativos (9–15)"]
      O9["M9 Varadas: LightGBM + Platt, AUC 0,648<br/>scoring de conductor (Poisson-Gamma)"]
      O10["M10 Red vial 386 segmentos · eventos de voz → banco de 580"]
      O11["M11 Google Routes: índice de congestión (aporta −0,4 % RMSE)"]
      O12["M12 Reenrutamiento A* (corredor 1 km)"]
      O13["M13 Simulador SimPy + Monte Carlo<br/>validación 3 de 6 días (pedía 5)"]
      O14["M14 MILP de redespacho (PuLP/CBC) · 2.500 pares"]
      O15["M15 Cascada: γ̂ = observado / previsto<br/>recálculo cada 30–60 min · 16.500 días simulados"]
    end
  end

  %% ============================== SALIDAS / DASH ==============================
  subgraph S["5 · Despliegue y dashboards"]
    direction TB
    S0[/"Artefactos livianos<br/>despliegue_render/datos (0,40 MB, sha256)"/]
    S1["app.py · Dash(use_pages=True) + NavbarSimple<br/>server = app.server → gunicorn (Render)"]
    S2["/ Inicio: tarjetas de devianza del holdout"]
    S3["/pronostico: Dropdown pr-corte → callback graf → barras<br/>mapa de residuos por segmento"]
    S4["/simulador: tabla y barras de la validación (3 de 6)"]
    S5["/cascada: Slider cs-km + Slider cs-n → callback actualizar<br/>→ texto «recuperaría X de N» + barras"]
    S6["/varadas: Sliders va-edad, va-var, va-km → callback prob<br/>→ LightGBM (modelo M9) + Platt → probabilidad"]
    S7["Streamlit: gemelo digital (9 pestañas), redespacho M14, panel cascada M15"]
    S0 --> S1 --> S2 & S3 & S4 & S5 & S6
  end

  %% ============================== CONEXIONES ==============================
  D1 --> E1
  D1 --> E6
  D2 --> E4
  D2 --> X5
  D3 --> O11
  D3 --> O10
  D4 --> O10
  E5 --> X1
  E8 --> X5
  X4 --> M1
  X5 --> N1
  M5 -->|"pronóstico por viaje (línea base iii)"| N3
  O10 -->|"segmentos = nodos del panel"| E7
  O11 --> O12
  O10 --> O12
  N4 -->|"ŷ segmento × hora"| O13
  O9 -->|"p_varada"| O13
  O12 -->|"desvíos"| O13
  O13 --> O14
  N4 -->|"ŷ del día"| O14
  M5 -->|"pronóstico 04:00"| O15
  O13 --> O15
  O14 --> O15
  N4 --> S0
  O13 --> S0
  O15 --> S0
  O9 --> S0
  O13 --> S7
  O14 --> S7
  O15 --> S7
```

---

## 2 · Explicación paso a paso de cada nodo

### 2.1 Fuentes de datos (D1–D4)

| Nodo | Insumo | Qué se hace | Salida |
|---|---|---|---|
| **D1** · PostgreSQL de SOBUSA (RDS, solo lectura) | `progvehiculos` (1 fila por viaje), `conteo_pasajeros_destino` (1 lectura del sensor y del GPS cada ~6 s, 41 GB), `rutas`, `vehiculos` | Solo consultas por `idprogramacion` (índice); nunca se recorre la tabla completa. La contraseña se pide con `getpass`. De `vehiculos` se piden columnas explícitas (la tabla tiene credenciales de módem) | CSV y Parquet locales; después todo se trabaja offline |
| **D2** · Calendarios | Festivos de Colombia, Carnaval de Barranquilla, receso escolar oficial (resoluciones de la SED) | Se arman tablas por día que no rellenan nunca un día faltante (`CoberturaCalendarioError`) | `calendario_dias.csv`, calendario escolar 2023–2027, `calendario_features_2023_2026.csv` (0 nulos) |
| **D3** · Externas | Open-Meteo (lluvia), Google Routes (4.998 consultas, plan gratuito), OSM, calendario de eventos masivos | Se descargaron una sola vez; el simulador y el dashboard nunca llaman a una API | Tablas en `modulo10/`, `modulo11/` y `modulo12/` |
| **D4** · Reportes por voz | Notas de voz de conductores (set de prueba) | Whisper → texto → extracción con LLM → evento con segmento, severidad y duración | Banco de 580 eventos (M10) |

### 2.2 Ingesta y ETL (E1–E8)

- **E1 · Inspección (1.1).** Inventario de las 73 columnas de `progvehiculos`: 24 están 100 % nulas. `acumulada_*` son contadores de toda la vida del equipo y **no se usan**. No hay llaves foráneas, pero la integridad es correcta.
- **E2 · Validez (1.2).** Se descartan cancelados, viajes fantasma sin inicio, viajes no finalizados, tiempos incoherentes y distancias fuera de 0,5–1,5 × `distancia_global`. **564.837 → 497.371 viajes válidos (88,06 %).**
- **E3 · Sensores (1.3).** P1 es la entrada y P2 la salida. La carga a bordo se reconstruye como `carga_t = max(0, carga_{t−1} + subidas − bajadas)`. Hay `flag_sensor_ok` en el 92,65 % de los viajes. Un nulo nunca es baja demanda.
- **E4 · Imputación (1.4).** 1.069 viajes: 791 nulos, 155 ceros por falla y 123 picos imposibles. Cada uno toma la mediana de los **28 días anteriores**, por ruta × hora × tipo de día, sin mirar el futuro.
- **E5 · Maestras.**
  - `tb_maestra_entrenamiento` (497.371 × 47; `incluir_en_modelo` = 496.302 viajes).
  - `tb_despachos` (561.427 salidas, incluidas las «canceladas» que sí operaron).
  - La regla de outliers es física: límite = capacidad × 1,5 × 3,92 = 5,88 × capacidad. No se trunca.
- **E6 · Extracción por bloques (e2c.1).** El plan B tiene 9 bloques de días completos, cada uno con 14 días de calentamiento:
  - T1–T5 en 2023–2024 (entrenamiento) y H1–H4 en 2025 (holdout);
  - 776 lotes de 200 viajes, ~6,3 s cada uno, 64,06 M lecturas crudas.
- **E7 · Ubicación en el segmento.** Viterbi del M10 sobre los 386 segmentos de 500 m (umbral de 40 m, avance no regresivo). Se corrige la salida de la terminal, que el Viterbi ubicaba al final del circuito en el 31,9 % de los viajes.
- **E8 · Panel.** y_{i,t} = subidas del segmento *i* en la hora *t*, por hora real de la lectura: 386 × 397 días × 20 h = **3.064.840 celdas**. Se distinguen tres casos: cero estructural (no pasó ningún bus), cero observado (pasó un bus y nadie subió) y NaN (sin dato, nunca rellenado con 0). La suma de las lecturas se conserva exacta (1,002 × `numeropasajeros_raw`).

### 2.3 EDA (X1–X5)

- **X1 · Target por viaje (M2).**
  - Media 84,4, mediana 82, asimetría 0,42; 0,0042 % de ceros.
  - Sobredispersión D = 14,8.
  - Varianza ∝ media^p con **p̂ = 1,40** (IC95 1,29–1,50; R² 0,64), por eso se usa Tweedie. La métrica oficial del E1 es la devianza Tweedie con p = 1,3.
- **X2 · Temporal (M3).**
  - Serie ruta × 15 min de 3 × 105.216 intervalos.
  - ADF/KPSS y ACF/PACF en t−1, t−4, t−96 y t−672.
  - Por hora real de subida, los picos están a las 6–7 h y a las 16–17 h.
- **X3 · Espacial (M4).**
  - Celdas de 250 m (364 aptas).
  - KNN Haversine con k = 6, porque k = 2 parte el grafo; I de Moran 0,18 (p 0,001).
- **X4 · Multicolinealidad (M5).**
  - VIF y correlaciones.
  - `es_fin_semana` es exactamente sábado + domingo; `despachos` y `capacidad_ofrecida` tienen VIF ≈ 13.
- **X5 · EDA del reto (e2c.2)**, sobre los bloques de entrenamiento:
  - **grafo KNN k = 8**: el menor k conexo, con vecino 8.º mediano de 410 m; k = 2 da 41 componentes;
  - **I de Moran 0,193**, significativo en 18/18 franjas × tipo de día;
  - ACF por segmento de 0,53 (24 h) y 0,56 (168 h);
  - el lag espacial aporta señal propia (correlación parcial 0,15–0,18);
  - **p̂ de Tweedie = 1,12** a esta escala;
  - el receso escolar cambia la distribución matinal (p 0,001), pero el reparto fijo del simulador se aleja 2–3 veces más.

### 2.4 Modelado

**Entregable 1 (por viaje):**
- **M1 · Decisiones 6.0.** Un rezago L es admisible si L ≥ ⌈(lead + 15 + D_max)/15⌉, con D_max = 353,4 min. La emisión es a las 04:00 del día, con rezagos {96, 192, 672, 1344}. t−1 queda solo en el oráculo, porque el viaje cierra 4–6 h después.
- **M2 · Features y auditoría (6.1–6.3).** Features por viaje con los rezagos de la serie, el lag entre rutas (W de 3 × 3) y el headway. La auditoría independiente A1–A7 encontró y corrigió una fuga (A2).
- **M3 · Modelo (7.1–7.3).**
  - LightGBM Tweedie con `WalkForwardPurgado(meses_bloque = 2)` y Optuna (90 trials; fANOVA: `learning_rate` explica el 86,8 %).
  - Rondas fijas: 311.
  - **Holdout 2025, evaluado una sola vez:** 2,503 frente a 2,929 de la línea base (−14,5 %; 11/12 meses).
- **M4 · Diagnóstico (8.1–8.3).** Residuos (Ljung-Box, McLeod-Li, BDS), TreeSHAP y Diebold-Mariano con p calibrado: 0,041 frente a la línea base.
- **M5 · e1c.** Se quitó la tendencia monótona, que caía fuera de rango en 2025, y se agregó el receso escolar: 2025 queda en **2,248**.

**Entregable 2 corregido · e2c (segmento × hora):**
- **N1 · e2c.0.** Reglas de decisión congeladas con sha256 antes de extraer: nodo = segmento de 500 m, resolución de 1 h, target = subidas por hora real, emisión 04:00 (L_min = 21 h).
- **N2 · e2c.3, features.** 67 variables:
  - rezagos propios {24, 48, 168, 336} h;
  - medias de la misma hora en 1–2 semanas;
  - media y desviación del día anterior y de 7 días, ancladas en t − L_min;
  - **lag espacial A_norm·Y** (k = 8);
  - calendario sin tendencia;
  - atributos del segmento;
  - exposición planeada.

  La capa 04:00 tiene **35** variables desplegables. Nowcast (41) y oráculo (43) son solo referencias. La auditoría A1–A7 dio **7/7 PASS**.
- **N3 · e2c.4, validación.**
  - Walk-forward purgado: P1–P4 más un «salto de año» 2023 → 2024.
  - Líneas base: (i) ingenua y_{t−168}, (ii) perfil segmento × hora × tipo de día, (iii) la entrada anterior del simulador (pronóstico por viaje × reparto fijo).
  - Poisson le gana a Tweedie 4/4; la métrica sigue con p = 1,12.
  - Optuna con 60 trials; rondas fijas 2.920.
  - CV: **1,448** frente a 2,967 de (iii).
- **N4 · e2c.5, holdout 2025** (evaluación única):
  - devianza **1,460** frente a 3,627 de (iii) (**−59,7 %**, 4/4 bloques) y 2,388 del perfil (−38,9 %);
  - Diebold-Mariano con p calibrado 0,0001 (Holm 0,0002);
  - punta de la mañana laboral: −80 %;
  - TreeSHAP: rezagos propios 59 %, oferta 13 %, **lag espacial 11,3 %**;
  - residuos con Moran significativo en 14/18 franjas × tipo.

**Módulos operativos que consumen el pronóstico:**
- **O9 · Varadas y conductores (M9).** LightGBM + Platt para la probabilidad de varada en la jornada (AUC 0,648; DeLong frente a regresión logística y heurística). Score conductual con contracción Poisson-Gamma. La edad del bus aporta poco: ΔAUC +0,001 a +0,006.
- **O10 · Red vial y eventos (M10).** Los 386 segmentos que son los **nodos del panel**. Los reportes por voz se vuelven eventos con segmento y severidad.
- **O11 · Tráfico externo (M11).** Índice de congestión de Google por segmento × franja; su ablación concluye que aporta −0,4 % de RMSE sobre el GPS.
- **O12 · Reenrutamiento (M12).** A* sobre las calles de OSM en un corredor de 1 km. Una severidad ≥ 4 cierra el segmento. Cuesta ~10 ms por consulta.
- **O13 · Simulador (M13).** SimPy por eventos discretos, con Monte Carlo, imprevistos, varadas y desvíos. La demanda e2c entra como una opción del motor.
  - La validación de la 13.4 da **3 de 6 días** (el criterio pedía 5): la falla está en el motor (las bajadas), no en el pronóstico.
  - La corrección final no lo resolvió: ni la salida de la terminal (Fase 3) ni α de bajadas (Fase 7) llegan a 5 de 6.
- **O14 · Redespacho (M14).** MILP (PuLP/CBC) que decide los cambios de ruta en la terminal y en La Playa. 2.500 pares rígido frente a MILP.
- **O15 · Cascada (M15).** γ̂ = observado ÷ previsto; la frecuencia se recalcula cada 30 o 60 min. 16.500 días simulados (15.4). En el P&L anual hipotético (15.4b), la cascada de 60 min daría ≈ 6.301 M COP al año con 3.000 COP/km como supuesto.

### 2.5 Despliegue y dashboards (S0–S7)

- **S0 · Artefactos.** `preparar_datos_render.py` copia 11 archivos livianos (0,40 MB) con su sha256: métricas del holdout, desgloses, segmentos, residuos, validación del simulador, P&L de la cascada, bandas y modelo de varadas. El dashboard **no entrena, no simula y no consulta la base**.
- **S1 · `app.py`.** `Dash(__name__, use_pages=True)` con un `NavbarSimple` de Bootstrap generado a partir de `dash.page_registry`. Expone `server = app.server` para gunicorn (`Procfile`: 2 workers, 2 threads; `render.yaml`: Python 3.10, plan gratuito). En la prueba local ocupa 208 MB por proceso.
- **S2 · Inicio (`/`).** Sin callbacks. Tres tarjetas con la devianza del holdout: modelo, línea base (iii) y perfil.
- **S3 · Pronóstico (`/pronostico`).**
  - El usuario elige un corte en el `Dropdown` `pr-corte` (franja, ruta, tipo de día, mes o bloque).
  - El callback `graf(corte)` filtra `desgloses_resumen_e2c_5.csv` y devuelve un `px.bar` agrupado: modelo e2c, entrada anterior y perfil.
  - El mapa promedia el residuo por segmento (`residuo_nodo_hora_e2c_5.csv`) y lo pinta sobre los centroides.
- **S4 · Simulador (`/simulador`).** Tabla y barras del MAE de la carga a bordo en los 6 días nuevos, con el conteo de días que cumplen.
- **S5 · Cascada (`/cascada`).**
  - Dos `Slider`: `cs-km` (costo por km supuesto) y `cs-n` (pérdida hipotética N).
  - El callback `actualizar(costo_km, N)` calcula G_día = Δpasajeros × 3.700 − Δkm × costo_km por tipo de día y lo pasa a un año (240 laborales, 51 sábados y 74 domingos o festivos de 2026).
  - Devuelve el texto «recuperaría X de N M COP» y las barras por estrategia, con la línea de N.
- **S6 · Varadas (`/varadas`).**
  - Tres `Slider`: edad del bus, varadas en 90 días y km en 30 días.
  - El callback `prob()` arma una fila con las 25 variables del modelo y aplica el booster LightGBM del M9 (cargado una vez por worker) con Platt: p = 1/(1 + e^{−(a·s + b)}).
  - Muestra la probabilidad de varada de la jornada.
- **S7 · Apps de Streamlit (uso local).**
  - **Gemelo digital** (M13): 9 pestañas, entre ellas el mapa animado con deck.gl, el redespacho M14 y la cascada M15.
  - **Redespacho** (M14) y **panel de la cascada** (M15).

  Leen las salidas guardadas y pueden correr el simulador en vivo con varios procesos.

---

## 3 · Reglas que atraviesan todo el flujo

1. **Reglas congeladas antes de correr.** Cada decisión que depende de resultados (umbrales, variante, criterios, días de validación) se escribe en un `regla_*.json` con su sha256 de contenido **antes** de la corrida oficial.
2. **Evaluación única.** El holdout 2025 y los días de validación del simulador se evaluaron una sola vez. Lo que se mira después se rotula «no ciega» y no cambia ninguna cifra oficial.
3. **Anti-fuga verificable.** Las auditorías A1–A7 recalculan las features con los datos truncados en t₀ («viaje en el tiempo») y alteran el futuro para comprobar que nada anterior cambia.
4. **Código congelado.** Los archivos que entran en un hash (simulador del e2c.6, MILP del M14) no se editan; toda corrección va por envoltorio aparte.
5. **Sin credenciales ni datos personales** en el código, las salidas ni la copia publicada.
