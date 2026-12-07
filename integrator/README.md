# HOI4 Companion — объединитель 1.2 Preview
Открой `HOI4_Integration_Tool.html`, выбери актуальный основной HTML или ранее объединённую копию, подтверди и скачай новый файл. Локальный Worker проверяет и создаёт файлы, отмена прекращает операцию; при смене входа прежняя задача прекращается. Поддерживаются точные старые вставки Save Audit 0.2 и планировщиков 0.15–0.23; обновление до 0.24. Неизвестные, повреждённые и вложенные вставки блокируются. Проверка хеша вставки не удостоверяет оригинальную энциклопедию. Оригинальный файл не перезаписывается. Актуальный исходник энциклопедии не тестировался.

## CLI (Node 22)
`node cli.cjs inspect INPUT.html`; `node cli.cjs merge INPUT.html OUTPUT.html`; `node cli.cjs upgrade OLD.html NEW.html`; `node cli.cjs restore MERGED.html ORIGINAL_COPY.html`.
Вывод JSON содержит SHA-256 входа и результата. CLI не запускает HTML, публикует полностью записанный файл через эксклюзивную жёсткую ссылку в том же каталоге; существующий выходной файл или ссылка не заменяются. Неподдерживаемая файловая система приводит к отказу. Проверено на Linux, не Windows. Сохрани проект до обновления. Если браузер блокирует Worker, используй CLI.

## Сборка и тесты
Из архива: `python build.py`; `node test.cjs`; `node --test *.test.cjs`; `python browser_test.py`; `python upgrade_browser.py`; `python worker_browser.py`. Последние требуют Playwright и Chromium. Фикстуры собственные, не игровые данные. Из репозитория: `python planner-ui/build.py`, затем `python integrator/build.py`; `node --test integrator/smoke.test.cjs`. Полные старые вставки и тесты обновления в комплекте исходников. Тесты браузера через set_content; file:// заблокирован средой.
