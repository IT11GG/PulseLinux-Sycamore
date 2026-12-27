> Історичний стан Phase 2D до отримання архіву. [Звірка з оригіналом](audit-reconciliation.md) замінює цю матрицю.

# Незалежний аудит та власні перевірки

Відоме лише число висновків. Назви, порядок, severity та відповідність патчам відсутні. Номери нижче означають місця для звірки, не ID аудитора. Доказ для кожного BLOCKED — у доступних вкладеннях є текст завдання, пошук PulseLinux-Phase2C-Independent-Audit.zip не дав збігів. AUDIT-UA.md, 01-validator-qemu.patch, 02-config-audit.patch та 03-display-containment-UNBUILT.patch недоступні. Для цих трьох файлів git apply --check та оцінювання регресій не проводилися. Після отримання потрібне окреме зіставлення на базі 56b9fb0.

| Місце | Статус | Відсутній доказ | SHA за висновком |
|---|---|---|---|
| 01 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 02 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 03 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 04 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 05 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 06 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 07 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 08 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 09 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 10 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 11 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 12 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 13 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |
| 14 | BLOCKED | Текст і приклад відтворення з AUDIT-UA.md | Невідомий |

## Локальні результати без прив’язки до нумерації аудитора

Статус FIXED обмежений перевіреним сценарієм. Шляхи журналів наведені відносно logs/clean у ZIP. У Git доступні відповідні тести. Жодна з цих змін не є доказом застосування стороннього патча.

| Сценарій | Статус | Доказ, залишкове обмеження | Коміти |
|---|---|---|---|
| PASS без кінцевої відповіді | FIXED | baseline-false-pass.log та tests/test_qemu.py, EOF і неповний рядок відхиляються | 44bcc12 |
| Інтерактивний QEMU та panic | FIXED | qemu-first.log, challenge, KUnit 6/6, fake guest і контроль зависань | 44bcc12 |
| Відсутні .ko у RADIO=0 | FIXED | baseline-inputs.log, test_artifacts.py видаляє по одному обов’язковому файлу для обох режимів | 2cb786f |
| Фізична адреса понад 48 біт і відсутні резервування | FIXED | baseline-inputs.log, memory.py, фізичне розміщення заборонено | 8c02aaa |
| Розмір payload і неповна карта | FIXED | Synthetic layout відхиляє нуль, завеликий образ, прогалини й перетини. Реальні адреси не відомі | 8c02aaa |
| Втрата hysteresis | FIXED | baseline-inputs.log, thermal.py, 85000 → 83000 → 82999, STOP зберігається | 5e11e96 |
| DEVMEM, налагодження та usercopy | FIXED | Три .config, перевірки audit.py, usercopy увімкнено також за замовчуванням | 174c68b 9103de3 2cb786f |
| Успадкований графічний тракт | FIXED | nodes.tsv, edges.tsv, dt-clean.log, dt_negative.py та попередні 114 доступних шляхів | 16f6161 cff11d5 |
| Сторонні файли в кеші й робочому дереві | FIXED | sources.log, replay.log, verify.log, test_snapshot.py. Захист від випадкових змін, власник каталогу залишається довіреним | 3672461 1ece441 |
| Донорські інструменти | FIXED | export.sh та sparse-checkout обмежують робочий каталог плати | 1ece441 |
| RX до перевірки довжини | PARTIALLY FIXED | radio.py, перевірено звичайний PDMA та parser, monitor scatter не кваліфіковано | b576356 d7ca2ab |
| DMA та код помилки TX | PARTIALLY FIXED | radio.py, межі CMD/FWDL, подій та звичайного RX. Немає hardware validation | b576356 d7ca2ab |
| Probe, потоки, firmware і release | DEFERRED | phase2d.md, gl_init.c та gl_kal.c. Немає гарантії останнього доступу. Код очікування не змінювався | Немає виправлення |
| Попередження CONNSYS | PARTIALLY FIXED | warnings.csv, fortify.log та relocations.log. Атрибуція без приховування попереджень | ed21f8e |
