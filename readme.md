# Leyes del Perú

Corpus versionado de la legislación peruana. El piloto cubre los artículos
90, 90-A, 102-A y 102-B de la Constitución de 1993. El historial parte de la
edición oficial de diciembre de 2023 e incorpora los cambios de la Ley 31988
para esos artículos.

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
- [Atribuciones del Senado](normas/constitucion/1993/articulos/102-A.md)
  y de la [Cámara de Diputados](normas/constitucion/1993/articulos/102-B.md).
- [Ley 31988 y sus votaciones](reformas/ley-31988.json).
- [Registro nominal de la segunda votación](votaciones/31988-2024-03-06.csv).
- Historial de reformas y fuentes con `python -m leyes historial 90`.
- Publicación, artículos cubiertos y votaciones con `python -m leyes reforma ley-31988`.
- Búsqueda en el corpus con `python -m leyes buscar Senado`.
- [Expediente de una propuesta archivada](proyectos/06132-2020-cr.json).

Consulta el [manual](docs/readme.md).
