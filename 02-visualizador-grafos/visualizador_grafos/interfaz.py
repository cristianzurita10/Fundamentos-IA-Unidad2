"""Editor y reproductor de búsquedas sobre un lienzo de Tkinter."""

import tkinter as tk
from dataclasses import replace
from math import hypot
from tkinter import filedialog, messagebox, ttk

from .busqueda import ALGORITMOS, explorar, resumen
from .modelo import Arista, Grafo, Nodo, demostracion

RADIO = 15
MARGEN = 32
FORMATOS = [("Grafos JSON", "*.json"), ("Todos", "*.*")]


class Interfaz:
    def __init__(self, ventana: tk.Tk, grafo: Grafo, inicio: str = "", meta: str = ""):
        self.ventana = ventana
        self.inicio = tk.StringVar(value=inicio)
        self.meta = tk.StringVar(value=meta)
        self.algoritmo = tk.StringVar(value=ALGORITMOS["astar"])
        self.peso = tk.StringVar(value="1")
        self.dirigido = tk.BooleanVar()
        self.estado = tk.StringVar()
        self.timer = None

        ventana.title("Visualizador de grafos · Unidad 2")
        ventana.geometry("900x620")
        ventana.minsize(715, 420)
        panel = ttk.Frame(ventana, padding=14)
        panel.pack(fill="both", expand=True)
        archivos = ttk.Frame(panel)
        archivos.pack(fill="x")
        for texto, accion in (
            ("Demostración", lambda: self.cargar(demostracion())), ("Nuevo", lambda: self.cargar(Grafo(()))),
            ("Abrir", self.abrir), ("Guardar", self.guardar),
        ):
            ttk.Button(archivos, text=texto, command=accion).pack(side="left", padx=(0, 6))
        ttk.Checkbutton(archivos, text="Dirigido", variable=self.dirigido, command=self.cambiar_direccion).pack(
            side="left", padx=4,
        )
        edicion = ttk.Frame(panel)
        edicion.pack(fill="x", pady=8)
        self.selectores = []
        for etiqueta, variable in (("Inicio / origen", self.inicio), ("Meta / destino", self.meta)):
            ttk.Label(edicion, text=etiqueta).pack(side="left")
            selector = ttk.Combobox(edicion, textvariable=variable, state="readonly", width=9)
            selector.pack(side="left", padx=(4, 10))
            selector.bind("<<ComboboxSelected>>", self.reiniciar)
            self.selectores.append(selector)
        ttk.Label(edicion, text="Peso").pack(side="left")
        ttk.Entry(edicion, textvariable=self.peso, width=6).pack(side="left", padx=4)
        ttk.Button(edicion, text="Conectar", command=self.conectar).pack(side="left")
        ttk.Button(edicion, text="Quitar arista", command=self.quitar_arista).pack(side="left", padx=6)

        controles = ttk.Frame(panel)
        controles.pack(fill="x")
        selector = ttk.Combobox(
            controles, textvariable=self.algoritmo, state="readonly", width=12, values=tuple(ALGORITMOS.values()),
        )
        selector.pack(side="left", padx=(0, 6))
        selector.bind("<<ComboboxSelected>>", self.reiniciar)
        self.reproduccion = ttk.Button(controles, text="Reproducir", command=self.alternar)
        self.reproduccion.pack(side="left")
        ttk.Button(controles, text="Un paso", command=self.paso).pack(side="left", padx=6)
        ttk.Button(controles, text="Reiniciar búsqueda", command=self.reiniciar).pack(side="left")
        ttk.Label(
            panel, text="Clic en un espacio libre para agregar un nodo. Clic derecho sobre un nodo para borrarlo.",
        ).pack(anchor="w", pady=(8, 4))
        self.lienzo = tk.Canvas(panel, background="#f8fafc", highlightthickness=1, highlightbackground="#d3deea")
        self.lienzo.pack(fill="both", expand=True)
        self.lienzo.bind("<Configure>", lambda evento: self.dibujar())
        self.lienzo.bind("<Button-1>", self.agregar_nodo)
        self.lienzo.bind("<Button-3>", self.quitar_nodo)
        ttk.Label(panel, textvariable=self.estado, wraplength=675).pack(anchor="w", pady=(6, 0))
        self.cargar(grafo)

    def cargar(self, grafo: Grafo):
        self.grafo = grafo
        self.dirigido.set(grafo.dirigido)
        nombres = tuple(nodo.nombre for nodo in grafo.nodos)
        for selector, variable, indice in zip(self.selectores, (self.inicio, self.meta), (0, -1)):
            selector.configure(values=nombres)
            if variable.get() not in nombres:
                variable.set(nombres[indice] if nombres else "")
        self.reiniciar()

    def abrir(self):
        ruta = filedialog.askopenfilename(parent=self.ventana, filetypes=FORMATOS)
        if ruta:
            try:
                self.cargar(Grafo.desde_archivo(ruta))
            except (OSError, ValueError) as error:
                messagebox.showerror("Error al abrir", str(error), parent=self.ventana)

    def guardar(self):
        ruta = filedialog.asksaveasfilename(parent=self.ventana, filetypes=FORMATOS, defaultextension=".json")
        if ruta:
            try:
                self.grafo.guardar(ruta)
            except OSError as error:
                messagebox.showerror("Error al guardar", str(error), parent=self.ventana)
            else:
                self.estado.set("Grafo guardado.")

    def cambiar_direccion(self):
        try:
            self.cargar(replace(self.grafo, dirigido=self.dirigido.get()))
        except ValueError as error:
            self.dirigido.set(self.grafo.dirigido)
            self.estado.set(str(error))

    def conectar(self):
        try:
            peso = float(self.peso.get())
            arista = Arista(self.inicio.get(), self.meta.get(), peso)
            self.cargar(replace(self.grafo, aristas=(*self.grafo.aristas, arista)))
        except ValueError as error:
            self.estado.set(str(error))

    def quitar_arista(self):
        a, b = self.inicio.get(), self.meta.get()
        pares = {(a, b)} if self.grafo.dirigido else {(a, b), (b, a)}
        nuevas = tuple(arista for arista in self.grafo.aristas if (arista.origen, arista.destino) not in pares)
        if len(nuevas) == len(self.grafo.aristas):
            self.estado.set("No hay una arista entre los extremos seleccionados.")
        else:
            self.cargar(replace(self.grafo, aristas=nuevas))

    def area(self):
        return max(1, self.lienzo.winfo_width() - 2 * MARGEN), max(1, self.lienzo.winfo_height() - 2 * MARGEN)

    def centro(self, nodo: Nodo):
        ancho, alto = self.area()
        return MARGEN + nodo.x * ancho, MARGEN + nodo.y * alto

    def nodo_en(self, x: int, y: int):
        for nodo in reversed(self.grafo.nodos):
            cx, cy = self.centro(nodo)
            if hypot(cx - x, cy - y) < RADIO + 3:
                return nodo
        return None

    def agregar_nodo(self, evento):
        if self.nodo_en(evento.x, evento.y):
            return
        nombres = {nodo.nombre for nodo in self.grafo.nodos}
        indice = 1
        while f"N{indice}" in nombres:
            indice += 1
        ancho, alto = self.area()
        x = min(1, max(0, (evento.x - MARGEN) / ancho))
        y = min(1, max(0, (evento.y - MARGEN) / alto))
        self.cargar(replace(self.grafo, nodos=(*self.grafo.nodos, Nodo(f"N{indice}", x, y))))

    def quitar_nodo(self, evento):
        nodo = self.nodo_en(evento.x, evento.y)
        if nodo:
            nodos = tuple(otro for otro in self.grafo.nodos if otro != nodo)
            aristas = tuple(a for a in self.grafo.aristas if nodo.nombre not in (a.origen, a.destino))
            self.cargar(replace(self.grafo, nodos=nodos, aristas=aristas))

    def dibujar(self):
        lienzo = self.lienzo
        lienzo.delete("all")
        ruta = self.resultado.ruta if self.resultado else ()
        camino = set(zip(ruta, ruta[1:]))
        if not self.grafo.dirigido:
            camino.update((b, a) for a, b in zip(ruta, ruta[1:]))
        pares = {(a.origen, a.destino) for a in self.grafo.aristas}
        centros = {nodo.nombre: self.centro(nodo) for nodo in self.grafo.nodos}
        for arista in self.grafo.aristas:
            a, b = arista.origen, arista.destino
            x1, y1 = centros[a]
            x2, y2 = centros[b]
            distancia = hypot(x2 - x1, y2 - y1)
            if distancia <= 2 * RADIO:
                continue
            ux, uy = (x2 - x1) / distancia, (y2 - y1) / distancia
            ambos = (b, a) in pares
            desvio = 7 if ambos else 0
            sx, sy = -uy * desvio, ux * desvio
            color = "#13704f" if (a, b) in camino else "#596e85"
            lienzo.create_line(
                x1 + ux * RADIO + sx, y1 + uy * RADIO + sy,
                x2 - ux * RADIO + sx, y2 - uy * RADIO + sy,
                width=4 if (a, b) in camino else 2, fill=color,
                arrow="last" if self.grafo.dirigido else "none",
            )
            desplazamiento = desvio + 11
            lienzo.create_text(
                (x1 + x2) / 2 - uy * desplazamiento, (y1 + y2) / 2 + ux * desplazamiento,
                text=f"{arista.peso:g}", fill="#263b50",
            )
        for nombre, (x, y) in centros.items():
            color = "#ffffff"
            if nombre in ruta:
                color = "#b1e8c9"
            elif nombre == self.actual:
                color = "#81bbf2"
            elif nombre in self.visitados:
                color = "#d4e8fa"
            borde = "#175d98" if nombre == self.inicio.get() else "#263b50"
            if nombre == self.meta.get():
                borde = "#13704f"
            lienzo.create_oval(x - RADIO, y - RADIO, x + RADIO, y + RADIO, fill=color, outline=borde, width=2)
            lienzo.create_text(x, y, text=nombre, fill="#1e3547")

    def pausar(self):
        if self.timer is not None:
            self.ventana.after_cancel(self.timer)
            self.timer = None
        self.reproduccion.configure(text="Reproducir")

    def reiniciar(self, evento=None):
        self.pausar()
        self.busqueda = None
        self.resultado = None
        self.visitados = set()
        self.actual = None
        self.estado.set("Selecciona los extremos y un algoritmo para comenzar.")
        self.dibujar()

    def avanzar(self):
        if self.resultado is not None:
            return False
        if self.busqueda is None:
            if not self.grafo.nodos:
                self.estado.set("Agrega nodos para iniciar una búsqueda.")
                return False
            algoritmo = next(clave for clave, nombre in ALGORITMOS.items() if nombre == self.algoritmo.get())
            self.busqueda = explorar(self.grafo, self.inicio.get(), self.meta.get(), algoritmo)
        try:
            expansion = next(self.busqueda)
        except StopIteration as fin:
            self.resultado = fin.value
            self.estado.set(resumen(self.resultado))
            self.dibujar()
            return False
        self.actual = expansion.nodo
        self.visitados.add(expansion.nodo)
        self.estado.set(
            f"Nodo {expansion.nodo} | costo acumulado {expansion.costo:g} | {len(self.visitados)} expandidos",
        )
        self.dibujar()
        return True

    def paso(self):
        self.pausar()
        self.avanzar()

    def alternar(self):
        if self.timer is not None:
            self.pausar()
        else:
            self.reproduccion.configure(text="Pausar")
            self.tick()

    def tick(self):
        self.timer = None
        if self.avanzar():
            self.timer = self.ventana.after(320, self.tick)
        else:
            self.pausar()


def iniciar(grafo: Grafo, inicio: str, meta: str):
    ventana = tk.Tk()
    Interfaz(ventana, grafo, inicio, meta)
    ventana.mainloop()
