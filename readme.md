# Leyes del Perú

Corpus versionado de la legislación peruana. Incluye el texto completo de la
Constitución de 1993 según las ediciones oficiales de diciembre de 2023 y
mayo de 2026,
compilaciones de cuatro normas fundacionales y el registro de proyectos
2021–2026 del Congreso. Los historiales de vigencia y de votación tienen
cobertura parcial.

```sh
git clone https://github.com/risinghq/leyes-peru.git
cd leyes-peru
```

Con Python 3.12 puedes consultar cualquier artículo de esa edición.

```sh
python -m leyes ver 1 --edicion 2026-05
```

- [Constitución completa de diciembre de 2023](ediciones/2023-12-31.md).
- [Edición oficial del Congreso de mayo de 2026](ediciones/2026-05.md).
- Comparación entre ediciones con `python -m leyes comparar 102-A 2023-12-31 2026-05`.
- Búsqueda en una edición con `python -m leyes buscar sufragio --edicion 2023-12-31`.
- Texto fechado e historial de artículos con `python -m leyes ver 90 --fecha 2026-04-12`
  y `python -m leyes historial 90`.
- Artículos afectados, publicación y votaciones con `python -m leyes reforma ley-31988`.
- Registro de las 36 reformas del apéndice del Congreso con `python -m leyes reformas`.
- [Reconocimiento del Pueblo Afroperuano y sus votaciones](reformas/ley-32189.json).
- Compilaciones del Código Civil, Código Penal, Código Procesal Penal y el
  TUO de la Ley 27444 con `python -m leyes norma`.
- Proyectos archivados con `python -m leyes proyectos --estado "Al Archivo"`.
- [Expediente de una propuesta archivada](proyectos/06132-2020-cr.json).

Consulta el [manual](docs/readme.md).
