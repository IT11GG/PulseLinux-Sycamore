# Virtual A/B — UNKNOWN

[Живий знімок](logs/live.txt) фіксує Android 16 ROW .321, B, locked, green, завершення Android boot, Virtual A/B зі стисненням. update_engine працює. Є com.lenovo.ota V9.2.1.260622. Обидва dumpsys UpdateEngine повернули FAILED_TRANSACTION. У фільтрах system_update, поточного logcat і служби Lenovo немає однозначного результату. ro.boot.snapshot_merge_status порожня. bootctl, snapshotctl та update_engine_client відсутні в PATH.

У LP 0 є назви COW слота A, у LP 1 — odm_dlkm_b-cow, product_b-cow, system_b-cow. Ті самі три назви B є в mapper. Три банки метаданих LP не означають три завантажувальні слоти. Записи COW не визначають поточний етап або завершення. sys.boot_completed і зелений AVB цього також не встановлюють.

[HIDL](logs/topology.txt) перелічує IBootControl до 1.2 включно. Діагностичний вивід не дав однозначного статусу. За [AOSP Virtual A/B](https://source.android.com/docs/core/ota/virtual_ab/implement) потрібен авторитетний getSnapshotMergeStatus. Потрібен доступний штатний звіт про NONE разом зі спокійним update_engine без очікуваного оновлення й поясненням залишків COW. MERGING, SNAPSHOTTED, помилка, суперечливі або застарілі дані блокують тест. Перед будь-яким майбутнім рішенням повторити перевірку. Жодних операцій зі слотами, OTA, COW або metadata.
