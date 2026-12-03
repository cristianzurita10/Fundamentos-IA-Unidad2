# Fundamentos de Inteligencia Artificial · Unidad 2

Prácticas de búsqueda ciega, búsqueda heurística y algoritmos evolutivos.

| Carpeta | Práctica |
| --- | --- |
| `01-problema-hormiga/` | Recolección de alimentos en una cuadrícula mediante BFS, Dijkstra y A*. |
| `02-visualizador-grafos/` | Edición y exploración de grafos ponderados con BFS, DFS, Dijkstra y A*. |
| `03-laboratorio-evolutivo/` | Optimización binaria y real, y N-Reinas con permutaciones. |
| `04-arboles-expresion/` | Integración pendiente del proyecto original `arboles-expresiones`. |

## Preparar el entorno

Desde la raíz del repositorio, con Python 3.10 o posterior.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

En macOS o Linux, el intérprete del entorno está en `.venv/bin/python`. Los ejemplos usan `python` con el entorno ya activado o con las dependencias instaladas en ese intérprete. El comando `python -m tkinter` comprueba que Tkinter está disponible para las interfaces de la hormiga y del visualizador de grafos.

## 01 · Problema de la hormiga

```text
cd 01-problema-hormiga
python -m hormiga --comparar
python -m hormiga --algoritmo astar --traza
python -m hormiga --gui
```

Para usar un mapa propio, guarda una cuadrícula rectangular en un archivo UTF-8 y pásala como argumento, por ejemplo `python -m hormiga mi_mapa.txt --gui`. El botón **Abrir mapa** permite cargar otro archivo desde la aplicación.

| Símbolo | Significado | Costo de entrada |
| --- | --- | --- |
| `S` | Inicio único | 1 al volver al inicio |
| `G` | Meta única | 1 |
| `F` | Alimento | 1 |
| `.` | Terreno normal | 1 |
| `1` a `9` | Terreno de costo numérico | El valor indicado |
| `~`, `^` | Terrenos de costo fijo | 3 y 5 |
| `#` | Pared | Impasable |

La hormiga se mueve en las cuatro direcciones ortogonales. Comienza con costo cero y paga al entrar en cada celda. El estado conserva la posición y una máscara de alimentos recogidos. Una posición se puede visitar de nuevo con otra máscara. La búsqueda concluye al llegar a la meta con todos los alimentos.

- **BFS** usa una cola FIFO y encuentra una ruta con el menor número de movimientos. Con costos uniformes también minimiza el costo.
- **Dijkstra** ordena la frontera por costo acumulado y encuentra una ruta de costo mínimo con los terrenos ponderados.
- **A\*** ordena la frontera por costo acumulado más una cota inferior. Suma la distancia Manhattan al alimento pendiente más cercano y el peso del árbol de expansión mínima que conecta los alimentos pendientes con la meta. Si ya se recogieron todos, usa la distancia Manhattan a la meta. La estimación multiplica la distancia por el menor costo unitario e ignora paredes y sobrecostos, por lo que es admisible.

En Tkinter, **Un paso** avanza una extracción de la frontera, **Reproducir** las anima y **Comparar** muestra pasos, costo y extracciones de cada algoritmo. El conteo de estados expandidos incluye la extracción final que alcanza la meta. La demostración incluida da 13 pasos para las tres búsquedas, con costo 29 para BFS y 13 para Dijkstra y A*. El número de estados posibles crece exponencialmente con la cantidad de alimentos.

## 02 · Visualizador de grafos

```text
cd 02-visualizador-grafos
python -m visualizador_grafos --gui
python -m visualizador_grafos --comparar
python -m visualizador_grafos --algoritmo astar --inicio A --meta F --traza
```

Con **Nuevo**, haz clic en el lienzo para agregar nodos. Elige origen y destino, indica el peso y pulsa **Conectar**. Activa **Dirigido** para respetar el sentido de cada arista. Usa **Un paso** o **Reproducir** para seguir los nodos expandidos en azul y la ruta final en verde. **Guardar** y **Abrir** conservan los grafos en JSON.

El JSON admite un campo opcional `dirigido`, una lista `nodos` con `nombre`, `x` e `y`, y una lista `aristas` con `origen`, `destino` y `peso`. Las coordenadas van de 0 a 1 y los pesos son finitos y no negativos. Puedes usar un archivo guardado en la CLI, por ejemplo `python -m visualizador_grafos mi_grafo.json --comparar --inicio N1 --meta N2`.

En la demostración, BFS encuentra dos aristas de costo 14. Dijkstra y A* encuentran cuatro aristas de costo 4. DFS prioriza la profundidad y devuelve la primera ruta que encuentra. La heurística de A* multiplica la distancia euclidiana por el menor cociente peso/longitud del grafo. Por la desigualdad triangular, esa distancia escalada es una cota inferior del costo de llegar a la meta.

## 03 · Laboratorio evolutivo

```text
cd 03-laboratorio-evolutivo
python -m evolutivo --funcion sphere --representacion binaria --semilla 42 --grafica convergencia-binaria.png
python -m evolutivo --funcion rastrigin --representacion real --cruce blx --semilla 42 --grafica convergencia-blx.png
python -m evolutivo --funcion ackley --representacion real --cruce aritmetico --semilla 42 --grafica convergencia-aritmetica.png
```

Las funciones que se incluyen son Sphere, Rastrigin y Ackley. Rastrigin y Ackley son multimodales. Está pendiente recuperar la función del script original `algoritmosgeneticos.py`.

- **Binaria** usa bloques de bits para representar cada variable, cruce de un punto y mutación por inversión de bit. `--bits` controla la resolución.
- **Real** opera sobre las variables directamente, con cruce BLX-α o aritmético y mutación gaussiana. `--alfa` regula el rango de exploración del BLX. `--sigma` es la desviación de la mutación relativa al rango de cada variable.
- Ambas representaciones minimizan el fitness con selección por torneo y elitismo. Se registran el mejor fitness, su promedio poblacional y la diversidad desde la generación cero. La diversidad binaria es la distancia de Hamming normalizada media entre individuos distintos. La diversidad real es el promedio de las desviaciones estándar por variable, normalizadas con la mitad de su rango.

`python -m evolutivo --help` lista las opciones. Usa `--sin-grafica` para ejecutar solo el cálculo y ver el resumen en terminal.

### N-Reinas

```text
python -m n_reinas_ga --n 8 --cruce ox --semilla 42 --grafica tablero-8.png
python -m n_reinas_ga --n 12 --cruce pmx --semilla 42 --grafica tablero-12.png
```

Cada posición de la permutación es una fila y su valor es la columna de la reina. Así se evita repetir filas o columnas. OX y PMX preservan permutaciones válidas, al igual que la mutación por intercambio. El objetivo es minimizar el número de pares de reinas que comparten diagonal. El programa dibuja el tablero en terminal y, con `--grafica`, lo exporta como imagen. Si termina el presupuesto de generaciones con ataques, muestra el mejor tablero hallado y devuelve código de salida 1.

## 04 · Árboles de expresión

Pendiente de incorporar la carpeta original `arboles-expresiones` y verificar sus pruebas.

## Pruebas

Desde la raíz del repositorio.

```text
python -m pytest
python -m pytest 01-problema-hormiga/tests -q
python -m pytest 02-visualizador-grafos/tests -q
python -m pytest 03-laboratorio-evolutivo/tests -q
```

Las pruebas cubren la validez de las rutas, los objetivos de optimalidad, las heurísticas, los grafos dirigidos, el formato JSON, la evolución reproducible, los operadores de permutación y la exportación de las gráficas.
# Fundamentos-IA-Unidad2
