# Zipline QuietBlade — параметрическая модель винта

## Где что лежит

- `scripts/build_v5.py` — базовый генератор (PRM, лопасти, противовес, юбка корня `skirt`, `build_mount`).
- `scripts/build_v7.py` — последняя найденная версия: цельная Y-ступица (`knuckle`) вместо цилиндра.
  Путь к `build_v5.py` внутри scripts пропатчен на локальный, BOM убран.
- `scripts/proto.py`, `scripts/blade_profiles.py`, `scripts/analyze_prop.py`, `scripts/extract_blade.py`, `scripts/v7_preview.py` — вспомогательные.
- `Zipline_QuietBlade_v7_rebuild.ipt/.stl` — сборка «как есть» по `build_all_v7`.
- `Zipline_QuietBlade_v7_1.ipt/.stl` — исправленная версия (см. ниже), актуальная.
- `v7_1_check.png` — вид сверху + корневая зона; `v7_root_zoom.png`, `v7_rebuild_iso_solid.png` — проверка original v7.

## Что было не так в v7 как есть

1. `build_all_v7()` не вызывал `build_mount()` — не было посадочного отверстия Ø8, цековки Ø12,5 и 3×M3.
2. Из v5 оставался `skirt` с ступенькой в корне лопасти — корень выглядел «воткнутым в воздух».

## v7.1

Собрано заново: `build_knuckle` + 2 `build_blade` + `build_paddle` + `build_mount`, `PRM['skirt'] = None`.
Результат: Ø8 сквозное, цековка Ø12,5, 3 отверстия M3, корни лопастей плавно переходят в ступицу.
V ≈ 10 см³, эксцентриситет ЦМ ≈ 0,3 мм, одно тело.

## Как запускать

В Inventor через MCP `execute_python` (в пространстве уже есть `inv`, `app`, `tg`):

```python
src = open(path_to_scripts + "/build_v7.py", encoding="utf-8").read()
exec(compile(src, "build_v7.py", "exec"), globals())
# потом build_knuckle/build_blade/build_paddle/build_mount с PRM
```

Старых версий кроме v4/v5/v7 в папках не найдено. Если у вас есть более поздний файл — укажите путь.
