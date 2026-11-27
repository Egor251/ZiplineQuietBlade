# Источники

## Патент и посты Zipline
| Файл / ссылка | Что дал |
|---|---|
| `US10415581B1.pdf` (здесь) | «Ultra-quiet propeller system», приоритет 2018‑04‑25, inventor Brien Aven Seeley. VRTDS: тяга внутрь 0.75R (+до 20 %), на 0.93R…1.0R отрицательная; шум вихрей ∝ V⁶; Fibonacci‑ступени жёсткости между узлами мод 1–3; flow fence у корня под spinner'ом. https://patents.google.com/patent/US10415581B1/en |
| `WO2019210110A1` (ссылка) | PCT‑дубль патента: https://patents.google.com/patent/WO2019210110A1/en |
| Newsroom 2026‑03‑25 | https://www.zipline.com/newsroom/zipline-s-never-ending-quest-to-make-quiet-deliveries-even-quieter — медленные обороты, неравномерный азимут лопастей, размывание тональных пиков |
| Newsroom 2026‑10‑27 | https://www.zipline.com/newsroom/zipline-now-making-quieter-deliveries-with-acoustics-breakthrough — −68 % звуковой экспозиции, −24 % пика к флоту 2025 |
| DroneXL | https://dronexl.co/2023/05/04/how-do-zipline-silent-propellers-work/ — популярное объяснение Y‑формы |

## Научные статьи по низко‑Re винтам (скачаны сюда же)
| Файл | Что дал |
|---|---|
| `BrandtSelig-2011-AIAA-2011-1255-LRN-Propellers.pdf` | Low Reynolds Number Propeller Aerodynamics — обоснование выбора профиля для Re ~10⁴…10⁵ |
| `DetersAnandaSelig-2014-AIAA-2014-2151.pdf` | Экспериментальные данные по винтам малого диаметра на низких Re |

Ссылки на обе статьи взяты из списка литературы самого патента US10415581B1.
Профили: `models/airfoils/s1223.dat` и `s3021.dat` — координаты UIUC
(https://m-selig.ae.illinois.edu/ads/coord/). S1223 не строится в нашем лофте,
S3021 реализован в v31/v32.

## Что НЕ найдено
Прямых опубликованных чисел (геометрия + тяга + шум в дБ) конкретно для винта
Zipline P2 в открытом доступе нет. Есть патент strategies и маркетинговые посты.
Поэтому все сравнения делались нашими CFD/FEA прогонами.
