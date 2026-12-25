# Leyes del Perú

Corpus versionado de la legislación peruana. El piloto cubre los artículos 90 y 90-A de
la Constitución de 1993 a partir de la edición oficial de diciembre de 2023.

```sh
git clone https://github.com/risinghq/leyes-peru.git
cd leyes-peru
```

Con Python 3.12 puedes consultar el texto en una fecha determinada.

```sh
python -m leyes ver 90 --fecha 2024-03-20
```

- [Texto consolidado del artículo 90](normas/constitucion/1993/articulos/90.md).
- [Derogación del artículo 90-A](normas/constitucion/1993/articulos/90-A.md).
- [Ley 31988 y sus votaciones](reformas/ley-31988.json).
- [Registro nominal de la segunda votación](votaciones/31988-2024-03-06.csv).
- Historial de reformas y fuentes con `python -m leyes historial 90`.
- Búsqueda en el corpus con `python -m leyes buscar Senado`.
- [Expediente de una propuesta archivada](proyectos/06132-2020-cr.json).

Consulta el [manual](docs/readme.md).
